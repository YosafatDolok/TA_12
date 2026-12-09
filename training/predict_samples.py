# Simpan contoh foto dengan kotak (hijau = label, merah = prediksi).
# Pakai: python predict_samples.py [exp] [split] [--n N] [--photos ...] [--folder ...] [--conf C]
import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from ultralytics import YOLO

from common import EXP, RESULTS, ROOT, base, images, read_labels, save_csv

FINAL_CONF = {"640": 0.10, "1280": 0.01}  # ambang terpilih (J Youden)


def font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def draw(img, gt, preds, title):
    W, H = img.size
    d = ImageDraw.Draw(img)
    lw = max(2, W // 400)
    f = font(max(14, W // 60))
    for c, xc, yc, w, h in gt:
        d.rectangle([(xc - w / 2) * W, (yc - h / 2) * H, (xc + w / 2) * W, (yc + h / 2) * H],
                    outline=(0, 200, 0), width=lw)
    for name, conf, (x1, y1, x2, y2) in preds:
        d.rectangle([x1 * W, y1 * H, x2 * W, y2 * H], outline=(230, 0, 0), width=lw)
        txt = f"{name} {conf:.2f}"
        tw = d.textlength(txt, font=f)
        ty = max(0, y1 * H - f.size - 4)
        d.rectangle([x1 * W, ty, x1 * W + tw + 6, ty + f.size + 4], fill=(230, 0, 0))
        d.text((x1 * W + 3, ty + 2), txt, fill="white", font=f)
    tw = d.textlength(title, font=f)
    d.rectangle([0, H - f.size - 10, tw + 12, H], fill=(0, 0, 0))
    d.text((6, H - f.size - 6), title, fill="white", font=f)
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", nargs="?", default="1280", choices=list(EXP))
    ap.add_argument("split", nargs="?", default="test", choices=["train", "valid", "test"])
    ap.add_argument("--n", type=int, default=9, help="jumlah foto (sekitar 2/3 cacat, 1/3 normal)")
    ap.add_argument("--photos", nargs="*", help="nama foto (awal nama file)")
    ap.add_argument("--folder", help="folder foto baru tanpa label")
    ap.add_argument("--conf", type=float, help="ambang conf (default: ambang terpilih)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    data_name, run_name, imgsz = EXP[a.exp]
    conf = a.conf if a.conf is not None else FINAL_CONF.get(a.exp)
    if conf is None:
        raise SystemExit(f"Belum ada ambang terpilih untuk {a.exp}; berikan --conf, misalnya --conf 0.25")
    model = YOLO(str(ROOT / "runs" / run_name / "weights" / "best.pt"))

    if a.folder:
        imgs, lbl_dir = images(a.folder), None
        out_dir = RESULTS / "samples" / f"{a.exp}_{Path(a.folder).name}"
    else:
        data_dir = ROOT / data_name
        imgs, lbl_dir = images(data_dir / a.split / "images"), data_dir / a.split / "labels"
        out_dir = RESULTS / "samples" / f"{a.exp}_{a.split}"
        if a.photos:
            imgs = [p for p in imgs if any(base(p.stem).startswith(x) for x in a.photos)]
        else:
            rnd = random.Random(a.seed)
            defect = [p for p in imgs if read_labels(lbl_dir / (p.stem + ".txt"))]
            normal = [p for p in imgs if p not in defect]
            n_def = min(len(defect), round(a.n * 2 / 3))
            imgs = rnd.sample(defect, n_def) + rnd.sample(normal, min(len(normal), a.n - n_def))
    if not imgs:
        raise SystemExit("Tidak ada foto yang cocok.")

    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in imgs:
        img = Image.open(p)
        if a.folder:  # preprocessing sama dengan model_service
            img = ImageOps.exif_transpose(img).convert("RGB").resize((imgsz, imgsz), Image.BILINEAR)
        else:
            img = img.convert("RGB")
        gt = read_labels(lbl_dir / (p.stem + ".txt")) if lbl_dir else []
        r = model.predict(img, imgsz=imgsz, conf=conf, verbose=False)[0]
        preds = [(model.names[int(b.cls)], float(b.conf), b.xyxyn[0].tolist()) for b in r.boxes]
        status = "Tidak Lolos QC" if preds else "Lolos QC"
        label = "tanpa label" if lbl_dir is None else ("cacat" if gt else "normal")
        title = f"{base(p.stem)} | label: {label} | model: {status} (conf >= {conf})"
        name = base(p.stem)
        draw(img, gt, preds, title).save(out_dir / f"{name}.jpg", quality=92)
        rows.append({"foto": name, "label": label, "status_model": status, "jumlah_deteksi": len(preds),
                     "jumlah_anotasi": len(gt),
                     "deteksi": "; ".join(f"{n} {c:.2f}" for n, c, _ in preds)})
        print(f"{name[:30]:30s} {label:11s} {status:15s} det={len(preds)}")
    print("Disimpan di:", out_dir)
    save_csv(out_dir / "predictions.csv", rows)
