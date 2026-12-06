# Langkah 1: buat dataset ulos1280_noaug (eksperimen tanpa augmentasi).
# Isinya: pembagian data dan preprocessing SAMA PERSIS dengan ulos1280 (Auto-Orient + Stretch 1280),
# tetapi data latih hanya berisi foto ASLI. Roboflow membuat 3 salinan per foto latih
# (1 asli + 2 hasil augmentasi); skrip ini memilih salinan yang paling mirip dengan foto mentah
# di ulos_noaug. Data validasi dan uji disalin apa adanya.
# Jalankan dari D:\TA_12\training dengan .venv aktif:   python make_noaug1280.py
import re
import shutil
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(r"D:\TA_12\training")
SRC, RAW, OUT = ROOT / "ulos1280", ROOT / "ulos_noaug", ROOT / "ulos1280_noaug"
EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def base(stem):  # "20261106_150556_jpg.rf.abc" -> "20261106_150556"
    return re.split(r"_(jpg|jpeg|png|webp)\.rf\.", stem, flags=re.I)[0]


def small(img):  # stretch to 64x64 grayscale, same idea as Roboflow's Stretch resize
    return np.asarray(img.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float32)


def images(folder):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in EXTS)


if __name__ == "__main__":
    if OUT.exists():
        raise SystemExit(f"{OUT} sudah ada. Hapus atau ganti nama folder itu dulu jika ingin membuat ulang.")

    # Raw photos (no auto-orient in that export, so we try the 4 rotations)
    raw = {}
    for split in ("train", "valid", "test"):
        for p in images(RAW / split / "images"):
            raw[base(p.stem)] = p
    print("Foto mentah ditemukan:", len(raw))

    # Group the training copies by original photo
    groups = {}
    for p in images(SRC / "train" / "images"):
        groups.setdefault(base(p.stem), []).append(p)
    sizes = {}
    for g in groups.values():
        sizes[len(g)] = sizes.get(len(g), 0) + 1
    print("Foto latih asli:", len(groups), "| jumlah salinan per foto:", sizes)

    (OUT / "train" / "images").mkdir(parents=True)
    (OUT / "train" / "labels").mkdir(parents=True)
    missing, unsure, ratios = [], [], []
    for b, cands in sorted(groups.items()):
        if b not in raw:
            missing.append(b)
            continue
        r = Image.open(raw[b])
        refs = [small(r.rotate(90 * k, expand=True)) for k in range(4)]
        dist = []
        for c in cands:
            s = small(Image.open(c))
            dist.append(min(float(((s - ref) ** 2).mean()) for ref in refs))
        order = sorted(range(len(cands)), key=lambda i: dist[i])
        best = cands[order[0]]
        if len(cands) > 1:
            ratio = dist[order[1]] / max(dist[order[0]], 1e-6)
            ratios.append(ratio)
            if ratio < 2:
                unsure.append((b, round(dist[order[0]], 1), round(dist[order[1]], 1)))
        shutil.copy2(best, OUT / "train" / "images" / best.name)
        lbl = SRC / "train" / "labels" / (best.stem + ".txt")
        if lbl.exists():
            shutil.copy2(lbl, OUT / "train" / "labels" / lbl.name)

    if missing:
        shutil.rmtree(OUT)
        raise SystemExit(f"Berhenti: {len(missing)} foto tidak ditemukan di ulos_noaug, contoh: {missing[:5]}")

    for split in ("valid", "test"):
        shutil.copytree(SRC / split, OUT / split)
    data = (SRC / "data.yaml").read_text(encoding="utf-8")
    data = re.sub(r"(?m)^path:.*$", "", data).rstrip() + f"\npath: {OUT}\n"
    (OUT / "data.yaml").write_text(data, encoding="utf-8")

    n_img = len(images(OUT / "train" / "images"))
    n_ann = sum(1 for f in (OUT / "train" / "labels").glob("*.txt") for ln in f.read_text().splitlines() if ln.strip())
    print("\nSELESAI")
    print("Data latih tanpa augmentasi:", n_img, "citra (harus 372)")
    print("Validasi:", len(images(OUT / "valid" / "images")), "| Uji:", len(images(OUT / "test" / "images")))
    print("Anotasi data latih:", n_ann)
    print("Kemiripan: rasio terkecil salinan terbaik vs kedua =", round(min(ratios), 1) if ratios else "-",
          "| median =", round(float(np.median(ratios)), 1) if ratios else "-")
    print("Pilihan yang kurang yakin (rasio < 2):", len(unsure), unsure[:10])
