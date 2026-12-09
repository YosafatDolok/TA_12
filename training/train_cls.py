# Training model klasifikasi ulos vs kosong (YOLO26n-cls, 224 px).
# Pakai: python train_cls.py
from ultralytics import YOLO

from common import ROOT

if __name__ == "__main__":
    try:
        model = YOLO("yolo26n-cls.pt")
    except Exception as e:  # kalau yolo26n-cls tidak ada
        print("yolo26n-cls.pt tidak dapat dimuat:", e, "\nMemakai yolo11n-cls.pt sebagai gantinya.")
        model = YOLO("yolo11n-cls.pt")
    model.train(
        data=str(ROOT / "ulos_cls"),
        epochs=30,
        patience=10,
        imgsz=224,
        batch=32,
        workers=0,
        seed=0,
        project=str(ROOT / "runs"),
        name="ulos_cls",
        exist_ok=True,
    )
