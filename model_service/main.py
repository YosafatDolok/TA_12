import io
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from PIL import Image, ImageOps
from ultralytics import YOLO

app = FastAPI()
model = YOLO("best.pt")  # eksperimen 2, epoch 89
MODEL_VERSION = "yolo26s-1280-e89"
IMGSZ = 1280
CONF = 0.01  # ambang terpilih

# cek ulos atau bukan (dilewati kalau ulos_cls.pt tidak ada)
cls_model = YOLO("ulos_cls.pt") if Path("ulos_cls.pt").exists() else None
NO_ULOS_CONF = 0.50  # dari eval_cls.py


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    img = Image.open(io.BytesIO(await file.read()))
    img = ImageOps.exif_transpose(img).convert("RGB")
    # stretch ke 1280x1280 seperti preprocessing Roboflow
    img = img.resize((IMGSZ, IMGSZ), Image.BILINEAR)

    if cls_model is not None:
        c = cls_model.predict(img, imgsz=224, verbose=False)[0]
        kosong_id = [k for k, v in cls_model.names.items() if v == "kosong"][0]
        p_kosong = float(c.probs.data[kosong_id])
        if p_kosong >= NO_ULOS_CONF:
            return {
                "status": "Tidak Ada Ulos",
                "detections": [],
                "model_version": MODEL_VERSION,
                "no_ulos_confidence": round(p_kosong, 3),
            }

    r = model.predict(img, imgsz=IMGSZ, conf=CONF, verbose=False)[0]

    detections = []
    for b in r.boxes:
        x1, y1, x2, y2 = b.xyxyn[0].tolist()  # koordinat 0-1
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
