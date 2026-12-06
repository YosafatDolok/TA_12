# Training script for the ulos defect model (YOLO26s), run with the GPU environment in D:\TA_12\training\.venv
# Dataset: unzip the Roboflow zip into D:\TA_12\training\ulos  (train, valid, test, data.yaml)
import yaml
import torch
from ultralytics import YOLO

DATA_DIR = r"D:\TA_12\training\ulos"

if __name__ == "__main__":  # required on Windows
    if not torch.cuda.is_available():
        raise SystemExit("GPU not detected: install the CUDA build of PyTorch first (see setup steps).")
    print("Training on:", torch.cuda.get_device_name(0))

    # Fix Roboflow's relative paths in data.yaml
    p = DATA_DIR + r"\data.yaml"
    d = yaml.safe_load(open(p))
    d.update(path=DATA_DIR, train="train/images", val="valid/images", test="test/images")
    yaml.safe_dump(d, open(p, "w"), sort_keys=False)
    print("Classes:", d["names"])

    model = YOLO("yolo26s.pt")  # start fresh, not from the old best.pt
    model.train(
        data=p, imgsz=640, epochs=150, patience=30,
        batch=-1, workers=2, device=0,          # batch=-1 picks a size that fits your GPU memory
        project=r"D:\TA_12\training\runs", name="ulos",
        # Roboflow already augmented the training set, so YOLO's own augmentation is off
        hsv_h=0, hsv_s=0, hsv_v=0, degrees=0, scale=0, translate=0,
        fliplr=0, flipud=0, mosaic=0, mixup=0, erasing=0,
    )
