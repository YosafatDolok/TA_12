import io
from fastapi import FastAPI, File, UploadFile
from PIL import Image, ImageOps
from ultralytics import YOLO

app = FastAPI()
model = YOLO("best.pt")          # Eksperimen 2: runs\ulos1280\weights\best.pt (epoch 89)
MODEL_VERSION = "yolo26s-1280-e89"
IMGSZ = 1280                      # ukuran citra saat pelatihan
CONF = 0.01                       # ambang terpilih (Youden J terbesar pada subset bersih data validasi)


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    img = Image.open(io.BytesIO(await file.read()))
    img = ImageOps.exif_transpose(img).convert("RGB")
    # Samakan dengan preprocessing Roboflow saat pelatihan: Stretch ke IMGSZ x IMGSZ
    img = img.resize((IMGSZ, IMGSZ), Image.BILINEAR)
    r = model.predict(img, imgsz=IMGSZ, conf=CONF, verbose=False)[0]

    detections = []
    for b in r.boxes:
        x1, y1, x2, y2 = b.xyxyn[0].tolist()   # ternormalisasi 0-1, berlaku juga untuk foto asli
        detections.append({
            "defect": model.names[int(b.cls)],
            "confidence": round(float(b.conf), 3),
            "box": [x1, y1, x2, y2],
        })

    return {
        "status": "Tidak Lolos QC" if detections else "Lolos QC",
        "detections": detections,
        "model_version": MODEL_VERSION,
    }
