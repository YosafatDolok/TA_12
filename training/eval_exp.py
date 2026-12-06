# Evaluate one experiment on one split: detection metrics + per-photo QC decision (with Youden J).
# Run from D:\TA_12\training with the training .venv active:
#   python eval_exp.py valid 640      python eval_exp.py test 640
#   python eval_exp.py valid 1280     python eval_exp.py test 1280
#   python eval_exp.py valid 1280noaug python eval_exp.py test 1280noaug   (eksperimen tanpa augmentasi)
# Copy everything printed and paste it back.
import re
import sys
from datetime import datetime
from pathlib import Path
from ultralytics import YOLO

ROOT = Path(r"D:\TA_12\training")
EXP = {"640": ("ulos", "ulos", 640), "1280": ("ulos1280", "ulos1280", 1280),
       "1280noaug": ("ulos1280_noaug", "ulos1280_noaug", 1280)}  # key -> (dataset folder, run folder, imgsz)
NEAR_SECONDS = 10
THRESHOLDS = [0.01, 0.02, 0.03, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]


def base(name):  # "20261106_150556_jpg.rf.xxx" -> "20261106_150556"
    return re.split(r"_(jpg|jpeg|png|webp)\.rf\.", name, flags=re.I)[0]


def stamp(b):
    try:
        return datetime.strptime(b, "%Y%m%d_%H%M%S").timestamp()
    except ValueError:
        return None


def cloth_id(b):  # "ulos149_img02" -> "ulos149"
    m = re.match(r"(ulos\d+)_img\d+$", b, flags=re.I)
    return m.group(1).lower() if m else None


def has_twin_in_train(b, train_stamps, train_ids):
    s, c = stamp(b), cloth_id(b)
    if s is not None and any(abs(s - t) <= NEAR_SECONDS for t in train_stamps):
        return True
    return c is not None and c in train_ids


def table(title, truth, best_conf):
    n_def, n_ok = sum(truth), len(truth) - sum(truth)
    print(f"\n{title}: {len(truth)} photos ({n_def} defect, {n_ok} normal)")
    print(" conf | accuracy | defect caught    | normal wrongly rejected | Youden J")
    for c in THRESHOLDS:
        pred = [b >= c for b in best_conf]
        tp = sum(t and q for t, q in zip(truth, pred))
        tn = sum((not t) and (not q) for t, q in zip(truth, pred))
        fp = n_ok - tn
        rec, fpr = tp / max(n_def, 1), fp / max(n_ok, 1)
        print(f" {c:.2f} |  {(tp + tn) / max(len(truth), 1):6.1%}  |  {tp:3d}/{n_def} ({rec:5.1%})  |"
              f"   {fp:3d}/{n_ok} ({fpr:5.1%})        | {rec - fpr:6.3f}")


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    key = sys.argv[2] if len(sys.argv) > 2 else "640"
    data_name, run_name, imgsz = EXP[key]
    data_dir = ROOT / data_name
    model = YOLO(str(ROOT / "runs" / run_name / "weights" / "best.pt"))
    print(f"=== Experiment imgsz={imgsz}, split={split}, model=runs\\{run_name}\\weights\\best.pt")

    # 1) Detection-level metrics (precision, recall, mAP) on this split
    m = model.val(data=str(data_dir / "data.yaml"), split="val" if split == "valid" else split,
                  imgsz=imgsz, batch=2, workers=0, plots=False, verbose=True)
    print(f"\nDETECTION {split}: P={m.box.mp:.3f} R={m.box.mr:.3f} mAP50={m.box.map50:.4f} mAP50-95={m.box.map:.4f}")

    # 2) Per-photo QC decision
    train_bases = {base(p.stem) for p in (data_dir / "train" / "labels").glob("*.txt")}
    train_stamps = [s for s in map(stamp, train_bases) if s is not None]
    train_ids = {c for c in map(cloth_id, train_bases) if c}
    imgs = sorted(p for p in (data_dir / split / "images").iterdir()
                  if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    truth, best_conf, clean = [], [], []
    for p in imgs:
        lbl = data_dir / split / "labels" / (p.stem + ".txt")
        truth.append(lbl.exists() and lbl.read_text().strip() != "")
        r = model.predict(str(p), imgsz=imgsz, conf=0.001, verbose=False)[0]
        best_conf.append(float(r.boxes.conf.max()) if len(r.boxes) else 0.0)
        clean.append(not has_twin_in_train(base(p.stem), train_stamps, train_ids))

    table(f"QC {split} - ALL", truth, best_conf)
    keep = [i for i, ok in enumerate(clean) if ok]
    table(f"QC {split} - CLEAN ({len(imgs) - len(keep)} near-duplicates removed)",
          [truth[i] for i in keep], [best_conf[i] for i in keep])
