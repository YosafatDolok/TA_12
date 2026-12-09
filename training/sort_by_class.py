# Salin foto ke folder per jenis cacat (+ folder normal).
# Pakai: python sort_by_class.py [--augmentasi] [--kotak]
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from common import CLASS_NAMES, ROOT, SPLITS, base, images, read_labels, save_csv

REF = ROOT / "ulos1280_noaug"  # acuan arah foto
COLORS = {0: (255, 140, 0), 1: (139, 30, 45), 2: (30, 100, 220)}  # sama dengan warna kotak di aplikasi


def thumb(img):
    return np.asarray(img.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float32)


def upright(im, ref):
    r = thumb(ref)
    k = min(range(4), key=lambda k: float(np.abs(thumb(im.rotate(90 * k, expand=True)) - r).mean()))
    return im.rotate(90 * k, expand=True) if k else im


if __name__ == "__main__":
    draw_boxes = "--kotak" in sys.argv
    aug = "--augmentasi" in sys.argv
    SRC = ROOT / ("ulos1280" if aug else "ulos_noaug")
    OUT = ROOT / ("dataset_per_kelas_augmentasi" if aug else "dataset_per_kelas")
    if OUT.exists():
        raise SystemExit(f"{OUT} sudah ada. Hapus folder itu dulu jika ingin menyusun ulang.")
    refs, originals = {}, set()
    for split in SPLITS:
        for p in images(REF / split / "images"):
            refs[base(p.stem)] = p
            originals.add(p.name)
    n_aug = {}

    folders = list(CLASS_NAMES) + ["normal"]
    rows, count = [], {f: 0 for f in folders}
    for split in SPLITS:
        for p in images(SRC / split / "images"):
            b = base(p.stem)
            labels = read_labels(SRC / split / "labels" / (p.stem + ".txt"))
            classes = sorted({c for c, *_ in labels})
            targets = [CLASS_NAMES[c] for c in classes] or ["normal"]

            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                if aug:
                    # ulos1280 sudah tegak
                    if split == "train" and p.name not in originals:
                        n_aug[b] = n_aug.get(b, 0) + 1
                        jenis, name = "augmentasi", f"{b}_aug{n_aug[b]}.jpg"
                    else:
                        jenis, name = "asli", f"{b}_asli.jpg"
                else:
                    if b in refs:
                        with Image.open(refs[b]) as ref:
                            im = upright(im, ref)
                    jenis, name = "asli", f"{b}.jpg"
                for t in targets:
                    (OUT / t).mkdir(parents=True, exist_ok=True)
                    im.save(OUT / t / name, quality=95)
                    count[t] += 1
                if draw_boxes and labels:
                    w, h = im.size
                    boxed = im.copy()
                    d = ImageDraw.Draw(boxed)
                    lw = max(3, round(max(w, h) / 300))
                    for c, xc, yc, bw, bh in labels:
                        d.rectangle([(xc - bw / 2) * w, (yc - bh / 2) * h, (xc + bw / 2) * w, (yc + bh / 2) * h],
                                    outline=COLORS.get(c, (255, 0, 0)), width=lw)
                    for t in targets:
                        (OUT / t / "dengan_kotak").mkdir(parents=True, exist_ok=True)
                        boxed.save(OUT / t / "dengan_kotak" / name, quality=90)

            per_class = {n: sum(1 for c, *_ in labels if c == i) for i, n in enumerate(CLASS_NAMES)}
            rows.append({"foto": name, "split": split, "jenis": jenis, "folder": "; ".join(targets),
                         **{f"anotasi_{n}": per_class[n] for n in CLASS_NAMES}})

    print("Disimpan di", OUT)
    for f in folders:
        print(f"  {f:22s}: {count[f]:4d} foto")
    multi = sum(1 for r in rows if ";" in r["folder"])
    n_asli = sum(1 for r in rows if r["jenis"] == "asli")
    print(f"  ({len(rows)} foto: {n_asli} asli, {len(rows) - n_asli} hasil augmentasi; "
          f"{multi} foto memiliki lebih dari satu jenis cacat sehingga muncul di beberapa folder)")
    print("Disimpan:", save_csv(OUT / "daftar_foto.csv", rows))
