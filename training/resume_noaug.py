# Continue experiment 3 (1280 px, no augmentation) from the last saved epoch instead of starting over.
# Run:  python resume_noaug.py        (same settings as before, 2 data-loading workers)
#       python resume_noaug.py 0      (0 workers: uses less RAM, slightly slower; use this if it crashes again)
import sys
import torch
from ultralytics import YOLO

LAST = r"D:\TA_12\training\runs\ulos1280_noaug\weights\last.pt"

if __name__ == "__main__":  # required on Windows
    if len(sys.argv) > 1:
        ckpt = torch.load(LAST, map_location="cpu", weights_only=False)
        ckpt["train_args"]["workers"] = int(sys.argv[1])
        torch.save(ckpt, LAST)
        print("Workers set to", sys.argv[1])
    YOLO(LAST).train(resume=True)
