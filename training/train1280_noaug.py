# Training eksperimen 3: YOLO26s 1280 px tanpa augmentasi.
# Dataset: folder ulos1280_noaug (dari make_noaug1280.py)
import yaml
import torch
from ultralytics import YOLO

DATA_DIR = r"D:\TA_12\training\ulos1280_noaug"
BATCH = 2  # GPU 4 GB, kalau out of memory ganti 1

if __name__ == "__main__":  # perlu di Windows
    if not torch.cuda.is_available():
        raise SystemExit("GPU not detected: run this from the training .venv (CUDA build of PyTorch).")
    print("Training on:", torch.cuda.get_device_name(0))

    # perbaiki path di data.yaml dari Roboflow
    p = DATA_DIR + r"\data.yaml"
    d = yaml.safe_load(open(p))
    d.update(path=DATA_DIR, train="train/images", val="valid/images", test="test/images")
    yaml.safe_dump(d, open(p, "w"), sort_keys=False)
    print("Classes:", d["names"])

    model = YOLO("yolo26s.pt")  # mulai dari bobot awal yolo26s.pt
    model.train(
        data=p, imgsz=1280, epochs=150, patience=30,  # pengaturan sama dengan eksperimen 2
        batch=BATCH, workers=2, device=0,
        project=r"D:\TA_12\training\runs", name="ulos1280_noaug",
        # augmentasi YOLO juga dimatikan, sama dengan eksperimen 2
        hsv_h=0, hsv_s=0, hsv_v=0, degrees=0, scale=0, translate=0,
        fliplr=0, flipud=0, mosaic=0, mixup=0, erasing=0,
    )
