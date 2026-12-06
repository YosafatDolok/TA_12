# Image-level QC evaluation: does the model give the right "Lolos QC" / "Tidak Lolos QC" decision per photo?
# Run:  python eval_qc.py            (test split)
#       python eval_qc.py valid      (validation split)
# Prints two tables: ALL photos, and CLEAN photos only (photos with a near-duplicate in train removed:
# same-cloth burst shots taken within 10 seconds, or the same ulosNNN cloth id).
import re
import sys
from datetime import datetime
from pathlib import Path
from ultralytics import YOLO

DATA_DIR = Path(r"D:\TA_12\training\ulos")
MODEL = r"D:\TA_12\training\runs\ulos\weights\best.pt"
NEAR_SECONDS = 10
split = sys.argv[1] if len(sys.argv) > 1 else "test"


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
    print(" conf | accuracy | defect caught | defect wrongly passed | normal wrongly rejected")
    for c in [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]:
        pred = [b >= c for b in best_conf]
        tp = sum(t and q for t, q in zip(truth, pred))
        tn = sum((not t) and (not q) for t, q in zip(truth, pred))
        fn, fp = n_def - tp, n_ok - tn
        print(f" {c:.2f} |  {(tp + tn) / max(len(truth), 1):6.1%}  |  {tp:3d}/{n_def} ({tp / max(n_def, 1):5.1%}) |"
              f"   {fn:3d}/{n_def} ({fn / max(n_def, 1):5.1%})      |   {fp:3d}/{n_ok} ({fp / max(n_ok, 1):5.1%})")


if __name__ == "__main__":
    train_bases = {base(p.stem) for p in (DATA_DIR / "train" / "labels").glob("*.txt")}
    train_stamps = [s for s in map(stamp, train_bases) if s is not None]
    train_ids = {c for c in map(cloth_id, train_bases) if c}

    model = YOLO(MODEL)
    imgs = sorted(p for p in (DATA_DIR / split / "images").iterdir()
                  if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    truth, best_conf, clean = [], [], []
    for p in imgs:
        lbl = DATA_DIR / split / "labels" / (p.stem + ".txt")
        truth.append(lbl.exists() and lbl.read_text().strip() != "")      # True = photo has a defect
        r = model.predict(str(p), conf=0.01, verbose=False)[0]
        best_conf.append(float(r.boxes.conf.max()) if len(r.boxes) else 0.0)
        clean.append(not has_twin_in_train(base(p.stem), train_stamps, train_ids))

    table(f"{split} - ALL", truth, best_conf)
    keep = [i for i, ok in enumerate(clean) if ok]
    table(f"{split} - CLEAN (no near-duplicate in train, {len(imgs) - len(keep)} removed)",
          [truth[i] for i in keep], [best_conf[i] for i in keep])
