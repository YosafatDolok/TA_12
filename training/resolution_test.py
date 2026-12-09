# Uji resolusi: foto uji diperkecil (100/75/50/25%), lalu diperiksa seperti di layanan model.
# Foto mentah di ulos_noaug ada yang miring, jadi diputar dulu mengikuti ulos1280.
# Pakai: python resolution_test.py
import shutil
import time

import numpy as np

from PIL import Image, ImageOps
from ultralytics import YOLO

from common import RESULTS, ROOT, base, has_twin_in_train, images, read_labels, save_csv, train_index


def thumb(img):  # foto kecil 64 x 64 abu-abu untuk membandingkan arah foto
    return np.asarray(img.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float32)


def upright(im, ref):
    """Putar im (0/90/180/270 derajat) sampai paling mirip dengan foto acuan ref."""
    r = thumb(ref)
    k = min(range(4), key=lambda k: float(np.abs(thumb(im.rotate(90 * k, expand=True)) - r).mean()))
    return im.rotate(90 * k, expand=True) if k else im

SCALES = [1.0, 0.75, 0.5, 0.25]  # sisi panjang foto dikalikan skala ini
IMGSZ, CONF = 1280, 0.01
SRC = ROOT / "ulos_noaug" / "test"
TMP = ROOT / "_resolution_tmp"

if __name__ == "__main__":
    model = YOLO(str(ROOT / "runs" / "ulos1280" / "weights" / "best.pt"))
    train_stamps, train_ids = train_index(ROOT / "ulos1280")
    photos = images(SRC / "images")
    if not photos:
        raise SystemExit(f"Tidak ada foto di {SRC / 'images'}")
    refs = {base(p.stem): p for p in images(ROOT / "ulos1280" / "test" / "images")}

    summary, rows = [], []
    for s in SCALES:
        # 1) siapkan foto pada skala ini, lalu Stretch ke 1280 seperti layanan model
        img_dir, lbl_dir = TMP / f"s{int(s * 100)}" / "images", TMP / f"s{int(s * 100)}" / "labels"
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)
        sizes = []
        for p in photos:
            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                if base(p.stem) in refs:
                    with Image.open(refs[base(p.stem)]) as ref:
                        im = upright(im, ref)
                w, h = im.size
                small = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)
                sizes.append(max(small.size))
                small.resize((IMGSZ, IMGSZ), Image.BILINEAR).save(img_dir / (p.stem + ".jpg"), quality=95)
            lbl = SRC / "labels" / (p.stem + ".txt")
            if lbl.exists():
                shutil.copy(lbl, lbl_dir / lbl.name)

        # 2) metrik deteksi (label tetap sama karena koordinatnya ternormalisasi)
        yaml = TMP / f"s{int(s * 100)}.yaml"
        yaml.write_text(f"path: {TMP / f's{int(s * 100)}'}\ntrain: images\nval: images\n"
                        "names:\n  0: lidi lepas\n  1: motif tidak simetris\n  2: warna tidak konsisten\n")
        m = model.val(data=str(yaml), imgsz=IMGSZ, batch=2, workers=0, plots=False, verbose=False)

        # 3) keputusan QC per foto dan waktu inferensi
        truth, best, clean, times = [], [], [], []
        for p in photos:
            q = img_dir / (p.stem + ".jpg")
            t0 = time.perf_counter()
            r = model.predict(str(q), imgsz=IMGSZ, conf=CONF, verbose=False)[0]
            times.append((time.perf_counter() - t0) * 1000)
            t = bool(read_labels(SRC / "labels" / (p.stem + ".txt")))
            bc = float(r.boxes.conf.max()) if len(r.boxes) else 0.0
            cl = not has_twin_in_train(base(p.stem), train_stamps, train_ids)
            truth.append(t)
            best.append(bc)
            clean.append(cl)
            rows.append({"skala": s, "foto": base(p.stem), "label": "cacat" if t else "normal",
                         "conf_tertinggi": round(bc, 4), "keputusan": "Tidak Lolos QC" if bc >= CONF else "Lolos QC",
                         "subset_bersih": cl})

        def qc(idx):
            d = sum(truth[i] for i in idx)
            n = len(idx) - d
            tp = sum(truth[i] and best[i] >= CONF for i in idx)
            fp = sum((not truth[i]) and best[i] >= CONF for i in idx)
            return d, n, tp, fp

        out = {"skala": s, "sisi_panjang_median_px": sorted(sizes)[len(sizes) // 2],
               "precision": round(float(m.box.mp), 4), "recall": round(float(m.box.mr), 4),
               "mAP50": round(float(m.box.map50), 4), "mAP50_95": round(float(m.box.map), 4)}
        for name, idx in (("semua", list(range(len(truth)))), ("bersih", [i for i, c in enumerate(clean) if c])):
            d, n, tp, fp = qc(idx)
            out[f"{name}_cacat_tertangkap"] = f"{tp}/{d}"
            out[f"{name}_normal_ditolak"] = f"{fp}/{n}"
            out[f"{name}_akurasi"] = round((tp + n - fp) / max(len(idx), 1), 4)
            out[f"{name}_J"] = round(tp / max(d, 1) - fp / max(n, 1), 4)
        out["inferensi_rata2_ms"] = round(sum(times[1:]) / max(len(times) - 1, 1), 1)
        summary.append(out)
        print(f"skala {s:4.2f} (sisi panjang ~{out['sisi_panjang_median_px']} px): mAP50 {out['mAP50']:.3f} | "
              f"semua: cacat {out['semua_cacat_tertangkap']}, normal ditolak {out['semua_normal_ditolak']}, "
              f"akurasi {out['semua_akurasi']:.1%} | bersih: cacat {out['bersih_cacat_tertangkap']}, "
              f"normal ditolak {out['bersih_normal_ditolak']}, J {out['bersih_J']:.3f}")

    shutil.rmtree(TMP, ignore_errors=True)
    print("Disimpan:", save_csv(RESULTS / "resolution_test.csv", summary))
    print("Disimpan:", save_csv(RESULTS / "resolution_test_photos.csv", rows))
