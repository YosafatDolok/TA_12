# Experiment 2: YOLO26s at 1280 px. Run with the GPU environment in D:\TA_12\training\.venv
# Dataset: unzip the Roboflow 1280x1280 export into D:\TA_12\training\ulos1280  (train, valid, test, data.yaml)
import yaml
import torch
from ultralytics import YOLO

DATA_DIR = r"D:\TA_12\training\ulos1280"
BATCH = 2  # 4 GB GPU: if you get "CUDA out of memory", change this to 1 and run again

if __name__ == "__main__":  # required on Windows
    if not torch.cuda.is_available():
        raise SystemExit("GPU not detected: run this from the training .venv (CUDA build of PyTorch).")
    print("Training on:", torch.cuda.get_device_name(0))

    # Fix Roboflow's relative paths in data.yaml
    p = DATA_DIR + r"\data.yaml"
    d = yaml.safe_load(open(p))
    d.update(path=DATA_DIR, train="train/images", val="valid/images", test="test/images")
    yaml.safe_dump(d, open(p, "w"), sort_keys=False)
    print("Classes:", d["names"])

    model = YOLO("yolo26s.pt")  # start fresh from COCO weights, same as experiment 1
    model.train(
        data=p, imgsz=1280, epochs=150, patience=30,   # only imgsz changes vs experiment 1
        batch=BATCH, workers=2, device=0,
        project=r"D:\TA_12\training\runs", name="ulos1280",
        # Roboflow already augmented the training set, so YOLO's own augmentation is off
        hsv_h=0, hsv_s=0, hsv_v=0, degrees=0, scale=0, translate=0,
        fliplr=0, flipud=0, mosaic=0, mixup=0, erasing=0,
    )
