# API test: send every test photo to the running model service and check
#   (1) the API decision vs the real label,
#   (2) the API decision vs the same model run directly (consistency),
#   (3) response time per photo.
# Run (model service must be running on port 8000), from D:\TA_12\training with the training .venv:
#   python api_test.py
# Results are also saved to api_test_results.csv. Paste the printed SUMMARY back.
import csv
import statistics
import time
from pathlib import Path

import requests
from PIL import Image
from ultralytics import YOLO

API = "http://127.0.0.1:8000/predict"
TEST_DIR = Path(r"D:\TA_12\training\ulos1280\test")
MODEL = r"D:\TA_12\training\runs\ulos1280\weights\best.pt"
IMGSZ, CONF = 1280, 0.01

if __name__ == "__main__":
    model = YOLO(MODEL)
    imgs = sorted(p for p in (TEST_DIR / "images").iterdir()
                  if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    rows, times = [], []
    for p in imgs:
        lbl = TEST_DIR / "labels" / (p.stem + ".txt")
        truth = "cacat" if lbl.exists() and lbl.read_text().strip() else "normal"

        t0 = time.perf_counter()
        with open(p, "rb") as f:
            r = requests.post(API, files={"file": (p.name, f, "image/jpeg")}, timeout=60)
        ms = (time.perf_counter() - t0) * 1000
        r.raise_for_status()
        js = r.json()
        times.append(ms)

        img = Image.open(p).convert("RGB").resize((IMGSZ, IMGSZ), Image.BILINEAR)
        local = model.predict(img, imgsz=IMGSZ, conf=CONF, verbose=False)[0]
        local_status = "Tidak Lolos QC" if len(local.boxes) else "Lolos QC"

        rows.append({"foto": p.name.split("_jpg")[0].split("_png")[0], "label": truth,
                     "status_api": js["status"], "jumlah_deteksi": len(js["detections"]),
                     "status_model_langsung": local_status,
                     "sama": js["status"] == local_status, "waktu_ms": round(ms, 1),
                     "versi_model": js.get("model_version", "")})
        print(f"{rows[-1]['foto'][:28]:28s} {truth:6s} {js['status']:15s} det={len(js['detections']):2d} "
              f"sama={rows[-1]['sama']!s:5s} {ms:7.1f} ms")

    with open("api_test_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    n_def = sum(r["label"] == "cacat" for r in rows)
    n_ok = len(rows) - n_def
    caught = sum(r["label"] == "cacat" and r["status_api"] == "Tidak Lolos QC" for r in rows)
    wrong_rej = sum(r["label"] == "normal" and r["status_api"] == "Tidak Lolos QC" for r in rows)
    same = sum(r["sama"] for r in rows)
    print("\n===== SUMMARY =====")
    print(f"Photos sent: {len(rows)} ({n_def} defect, {n_ok} normal), model_version: {rows[0]['versi_model']}")
    print(f"Defect photos caught (Tidak Lolos QC): {caught}/{n_def}")
    print(f"Normal photos wrongly rejected:        {wrong_rej}/{n_ok}")
    print(f"API decision same as direct model run: {same}/{len(rows)}")
    print(f"Response time ms: mean {statistics.mean(times):.1f}, median {statistics.median(times):.1f}, "
          f"min {min(times):.1f}, max {max(times):.1f}")
    print("(first request includes model warm-up)")
