# Susun dataset klasifikasi ulos vs kosong.
# Kosong = foto latar tanpa ulos dari MINC-2500 + folder latar_kosong (kalau ada).
# Perlu: pip install datasets
# Pakai: python make_cls_dataset.py
import random
import shutil

from PIL import Image, ImageOps

from common import ROOT, images

OUT = ROOT / "ulos_cls"
MINC_CACHE = ROOT / "minc_raw"  # cache MINC biar tidak download ulang
OWN = ROOT / "latar_kosong"  # foto latar kosong milik sendiri
MINC_ID = "mcimpoi/minc-2500_split_1"
# kategori MINC yang dipakai (fabric dan carpet tidak dipakai karena termasuk kain)
KEEP = ["brick", "ceramic", "glass", "leather", "metal", "mirror", "painted", "paper",
        "plastic", "polishedstone", "stone", "tile", "wallpaper", "wood"]
N_PER_CAT = {"train": 40, "val": 8, "test": 8}
MINC_NAMES = ["brick", "carpet", "ceramic", "fabric", "foliage", "food", "glass", "hair", "leather",
              "metal", "mirror", "other", "painted", "paper", "plastic", "polishedstone", "skin", "sky",
              "stone", "tile", "wallpaper", "water", "wood"]


def save_jpg(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    ImageOps.exif_transpose(img).convert("RGB").save(path, quality=95)


def get_minc():
    """Unduh foto MINC yang dibutuhkan ke minc_raw\\<kategori>\\ (hanya jika belum ada)."""
    need = sum(N_PER_CAT.values())
    have = {c: len(images(MINC_CACHE / c)) for c in KEEP}
    if all(n >= need for n in have.values()):
        print("MINC-2500 sudah ada di", MINC_CACHE)
        return
    from datasets import load_dataset
    print("Mengunduh MINC-2500 dari Hugging Face (streaming, berhenti setelah semua kategori cukup)...")
    ds = load_dataset(MINC_ID, split="train", streaming=True)
    names = MINC_NAMES
    try:
        names = ds.features["label"].names
    except Exception:
        pass
    for i, ex in enumerate(ds):
        cat = names[ex["label"]]
        if cat in KEEP and have[cat] < need:
            save_jpg(ex["image"], MINC_CACHE / cat / f"{cat}_{have[cat]:03d}.jpg")
            have[cat] += 1
        if all(n >= need for n in have.values()):
            break
        if i % 2000 == 0:
            print(f"  {i} foto dibaca, terkumpul {sum(min(n, need) for n in have.values())}/{need * len(KEEP)}")
    short = {c: n for c, n in have.items() if n < need}
    if short:
        print("PERINGATAN: kategori berikut kurang dari", need, "foto:", short)


if __name__ == "__main__":
    if OUT.exists():
        raise SystemExit(f"{OUT} sudah ada. Hapus folder itu dulu jika ingin menyusun ulang.")
    rng = random.Random(0)
    count = {}

    # 1) ulos, split sama dengan dataset deteksi
    src = ROOT / "ulos1280_noaug"
    for split, out_split in (("train", "train"), ("valid", "val"), ("test", "test")):
        for p in images(src / split / "images"):
            dst = OUT / out_split / "ulos" / (p.stem + ".jpg")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(p, dst)
            count[(out_split, "ulos")] = count.get((out_split, "ulos"), 0) + 1

    # 2a) kosong dari MINC-2500
    get_minc()
    for cat in KEEP:
        files = images(MINC_CACHE / cat)
        rng.shuffle(files)
        start = 0
        for split in ("train", "val", "test"):
            (OUT / split / "kosong").mkdir(parents=True, exist_ok=True)
            for p in files[start:start + N_PER_CAT[split]]:
                shutil.copy(p, OUT / split / "kosong" / p.name)
                count[(split, "kosong")] = count.get((split, "kosong"), 0) + 1
            start += N_PER_CAT[split]

    # 2b) kosong dari foto sendiri (70% latih, 15% validasi, 15% uji)
    own = images(OWN)
    if not own:
        print(f"PERINGATAN: folder {OWN} kosong. Disarankan menambahkan 100-150 foto latar kosong sendiri.")
    rng.shuffle(own)
    n_tr, n_va = round(len(own) * 0.70), round(len(own) * 0.15)
    for i, p in enumerate(own):
        split = "train" if i < n_tr else "val" if i < n_tr + n_va else "test"
        with Image.open(p) as im:
            save_jpg(im, OUT / split / "kosong" / f"sendiri_{p.stem}.jpg")
        count[(split, "kosong")] = count.get((split, "kosong"), 0) + 1

    print("\nDataset klasifikasi disimpan di", OUT)
    for split in ("train", "val", "test"):
        print(f"  {split:5s}: ulos {count.get((split, 'ulos'), 0):4d} | kosong {count.get((split, 'kosong'), 0):4d}")
    print(f"  (foto latar kosong sendiri: {len(own)})")
