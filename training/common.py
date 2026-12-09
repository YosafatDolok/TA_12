# Pengaturan dan fungsi yang dipakai bersama oleh skrip training/evaluasi.
import csv
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\TA_12\training")  # ganti kalau folder dipindah
RESULTS = ROOT / "results"           
IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
SPLITS = ("train", "valid", "test")
NEAR_SECONDS = 10  # foto beruntun <= 10 detik dianggap kain yang sama

# eksperimen -> (folder dataset, folder run, imgsz)
EXP = {
    "640": ("ulos", "ulos", 640),  # Eksperimen 1
    "1280": ("ulos1280", "ulos1280", 1280),  # Eksperimen 2 (model final)
    "1280noaug": ("ulos1280_noaug", "ulos1280_noaug", 1280),  # Eksperimen 3
}
# folder dataset untuk dataset_stats.py (raw = ekspor tanpa preprocessing)
DATASETS = {"640": "ulos", "1280": "ulos1280", "1280noaug": "ulos1280_noaug", "raw": "ulos_noaug"}
CLASS_NAMES = ["lidi lepas", "motif tidak simetris", "warna tidak konsisten"]


def base(name):  # "20261106_150556_jpg.rf.xxx" -> "20261106_150556"
    return re.split(r"_(jpg|jpeg|png|webp)\.rf\.", name, flags=re.I)[0]


def stamp(b):  # "20261106_150556" -> waktu unix, None kalau bukan nama tanggal
    try:
        return datetime.strptime(b, "%Y%m%d_%H%M%S").timestamp()
    except ValueError:
        return None


def cloth_id(b):  # "ulos149_img02" -> "ulos149"
    m = re.match(r"(ulos\d+)_img\d+$", b, flags=re.I)
    return m.group(1).lower() if m else None


def train_index(data_dir):
    """Waktu dan id kain semua foto latih, untuk cek foto kembar."""
    bases = {base(p.stem) for p in (Path(data_dir) / "train" / "labels").glob("*.txt")}
    return [s for s in map(stamp, bases) if s is not None], {c for c in map(cloth_id, bases) if c}


def has_twin_in_train(b, train_stamps, train_ids):
    s, c = stamp(b), cloth_id(b)
    if s is not None and any(abs(s - t) <= NEAR_SECONDS for t in train_stamps):
        return True
    return c is not None and c in train_ids


def images(folder):
    folder = Path(folder)
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMG_EXTS) if folder.exists() else []


def read_labels(lbl_path):
    """Baca file label YOLO -> [(kelas, xc, yc, w, h)], kosong kalau tidak ada label."""
    p = Path(lbl_path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text().split("\n"):
        v = line.split()
        if len(v) >= 5:
            out.append((int(v[0]), *map(float, v[1:5])))
    return out


def save_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return path
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return path
