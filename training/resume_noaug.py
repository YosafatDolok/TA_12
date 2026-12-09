# Lanjutkan training eksperimen 3 dari last.pt.
# Pakai: python resume_noaug.py [workers]
import sys
import torch
from ultralytics import YOLO

LAST = r"D:\TA_12\training\runs\ulos1280_noaug\weights\last.pt"

if __name__ == "__main__":  # perlu di Windows
    if len(sys.argv) > 1:
        ckpt = torch.load(LAST, map_location="cpu", weights_only=False)
        ckpt["train_args"]["workers"] = int(sys.argv[1])
        torch.save(ckpt, LAST)
        print("Workers set to", sys.argv[1])
    YOLO(LAST).train(resume=True)
