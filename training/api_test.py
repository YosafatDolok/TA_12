# Uji API layanan model: kirim foto uji ke /predict, bandingkan dengan label
# dan dengan model yang dijalankan langsung, lalu catat waktu respons.
# Pakai: python api_test.py [folder_foto]
import csv
import statistics
import sys
import time
from pathlib import Path

import requests
from PIL import Image, ImageOps
from ultralytics import YOLO

from common import RESULTS, base, images, read_labels

API = "http://127.0.0.1:8000/predict"
TEST_DIR = Path(r"D:\TA_12\training\ulos1280\test")
MODEL = r"D:\TA_12\training\runs\ulos1280\weights\best.pt"
IMGSZ, CONF = 1280, 0.01  # harus sama dengan model_service

if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else TEST_DIR
    if (folder / "images").is_dir():
        img_dir, lbl_dir = folder / "images", folder / "labels"
    else:
        img_dir, lbl_dir = folder, None
    out_csv = Path("api_test_results.csv") if len(sys.argv) == 1 else RESULTS / f"api_test_{folder.name}.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    model = YOLO(MODEL)
    imgs = images(img_dir)
    if not imgs:
        raise SystemExit(f"Tidak ada foto di {img_dir}")
    rows, times = [], []
    for p in imgs:
        if lbl_dir is None:
            truth = "tanpa label"
        else:
            truth = "cacat" if read_labels(lbl_dir / (p.stem + ".txt")) else "normal"

        t0 = time.perf_counter()
        with open(p, "rb") as f:
            r = requests.post(API, files={"file": (p.name, f, "image/jpeg")}, timeout=60)
        ms = (time.perf_counter() - t0) * 1000
        r.raise_for_status()
        js = r.json()
        times.append(ms)

        # preprocessing sama dengan model_service
        img = ImageOps.exif_transpose(Image.open(p)).convert("RGB").resize((IMGSZ, IMGSZ), Image.BILINEAR)
        local = model.predict(img, imgsz=IMGSZ, conf=CONF, verbose=False)[0]
        local_status = "Tidak Lolos QC" if len(local.boxes) else "Lolos QC"

        rows.append({"foto": base(p.stem), "label": truth,
                     "status_api": js["status"], "jumlah_deteksi": len(js["detections"]),
                     "deteksi": "; ".join(f"{d['defect']} {d['confidence']}" for d in js["detections"]),
                     "status_model_langsung": local_status,
                     "sama": js["status"] == local_status, "waktu_ms": round(ms, 1),
                     "versi_model": js.get("model_version", "")})
        print(f"{rows[-1]['foto'][:28]:28s} {truth:11s} {js['status']:15s} det={len(js['detections']):2d} "
              f"sama={rows[-1]['sama']!s:5s} {ms:7.1f} ms")

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    rejected = sum(r["status_api"] == "Tidak Lolos QC" for r in rows)
    same = sum(r["sama"] for r in rows)
    print("\n===== SUMMARY =====")
    print(f"Folder: {img_dir}")
    print(f"Photos sent: {len(rows)}, model_version: {rows[0]['versi_model']}")
    if lbl_dir is not None:
        n_def = sum(r["label"] == "cacat" for r in rows)
        n_ok = len(rows) - n_def
        caught = sum(r["label"] == "cacat" and r["status_api"] == "Tidak Lolos QC" for r in rows)
        wrong_rej = sum(r["label"] == "normal" and r["status_api"] == "Tidak Lolos QC" for r in rows)
        print(f"  ({n_def} defect, {n_ok} normal)")
        print(f"Defect photos caught (Tidak Lolos QC): {caught}/{n_def}")
        print(f"Normal photos wrongly rejected:        {wrong_rej}/{n_ok}")
    else:
        print(f"Photos judged Tidak Lolos QC: {rejected}/{len(rows)}  (no labels: check each photo by eye)")
    print(f"API decision same as direct model run: {same}/{len(rows)}")
    print(f"Response time ms: mean {statistics.mean(times):.1f}, median {statistics.median(times):.1f}, "
          f"min {min(times):.1f}, max {max(times):.1f}")
    print("(first request includes model warm-up)")
    print("Saved:", out_csv)
