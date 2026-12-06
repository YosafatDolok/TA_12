# Black-box test of the Laravel backend (no phone needed).
# Run from D:\TA_12\training with the training .venv:
#   python backend_test.py
# The script starts the Laravel backend (port 8001) and the model service (port 8000) in their own
# windows if they are not running yet. For scenario 5 it stops and restarts the model service itself.
# No manual steps needed. Paste the printed SUMMARY back.
import csv
import io
import subprocess
import time
from pathlib import Path

import numpy as np
import requests
from PIL import Image

BACKEND = "http://127.0.0.1:8001"
MODEL_SERVICE = "http://127.0.0.1:8000"
ROOT = Path(r"D:\TA_12\training")
DEFECT_PHOTO = "20261106_150555"   # test photo with defects
NORMAL_PHOTO = "BM-Mesin-156"      # test photo without defects


START_BACKEND = 'start "BACKEND Laravel - port 8001" cmd /k "cd /d D:\\TA_12\\backend && php artisan serve --host 0.0.0.0 --port 8001"'
START_MODEL = ('start "MODEL SERVICE FastAPI - port 8000" cmd /k "cd /d D:\\TA_12\\model_service && '
               '.venv\\Scripts\\activate && uvicorn main:app --host 0.0.0.0 --port 8000"')


def is_up(url):
    try:
        requests.get(url, timeout=5)
        return True
    except requests.exceptions.RequestException:
        return False


def ensure_up(name, url, start_cmd, wait=120):
    if is_up(url):
        print(f"{name}: already running")
        return
    print(f"{name}: not running, starting it in a new window...")
    subprocess.Popen(start_cmd, shell=True)
    for _ in range(wait):
        time.sleep(1)
        if is_up(url):
            print(f"{name}: running")
            return
    raise SystemExit(f"{name} did not start. Look at its window for the error and paste it back.")


def stop_port(port):
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
    pids = {line.split()[-1] for line in out.splitlines()
            if f":{port} " in line and "LISTENING" in line}
    for pid in pids:
        subprocess.run(["taskkill", "/PID", pid, "/F", "/T"], capture_output=True)
    time.sleep(2)
    return pids


def find_photo(name):
    # ulos1280 photos are already upright (Roboflow Auto-Orient); ulos_noaug originals can be stored sideways
    for folder in [ROOT / "ulos1280" / "test" / "images"]:
        hits = sorted(folder.glob(name + "*")) if folder.exists() else []
        if hits:
            return hits[0]
    raise SystemExit(f"Photo {name} not found")


def like_app(path):
    """Prepare the photo the way the app does: max width 2000 px, JPEG quality 90."""
    img = Image.open(path).convert("RGB")
    if img.width > 2000:
        img = img.resize((2000, round(img.height * 2000 / img.width)))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def post_check(name, data, mime):
    t0 = time.perf_counter()
    r = requests.post(f"{BACKEND}/api/check", files={"image": (name, data, mime)},
                      headers={"Accept": "application/json"}, timeout=90)
    return r, (time.perf_counter() - t0) * 1000


def body(r):
    try:
        return r.json()
    except ValueError:
        return {"raw": r.text[:120]}


rows = []


def record(no, scenario, expected, code, ok, detail, ms=None):
    rows.append({"no": no, "skenario": scenario, "diharapkan": expected, "kode_http": code,
                 "sesuai": "Ya" if ok else "Tidak", "keterangan": detail,
                 "waktu_ms": "" if ms is None else round(ms, 1)})
    print(f"[{no}] {scenario}: HTTP {code} -> {'SESUAI' if ok else 'TIDAK SESUAI'} | {detail}"
          + ("" if ms is None else f" | {ms:.0f} ms"))


if __name__ == "__main__":
    ensure_up("Laravel backend", f"{BACKEND}/api/checks", START_BACKEND)
    ensure_up("Model service", f"{MODEL_SERVICE}/docs", START_MODEL)

    # 1. defect photo
    d = like_app(find_photo(DEFECT_PHOTO))
    r, ms = post_check(DEFECT_PHOTO + ".jpg", d, "image/jpeg")
    b = body(r)
    id_defect = b.get("id")
    record(1, "Foto ulos cacat", "201, Tidak Lolos QC", r.status_code,
           r.status_code == 201 and b.get("status") == "Tidak Lolos QC",
           f"status={b.get('status')}, deteksi={len(b.get('detections') or [])}, "
           f"model={b.get('model_version')}, ukuran={len(d)/1e6:.2f} MB", ms)

    # 2. normal photo
    d = like_app(find_photo(NORMAL_PHOTO))
    r, ms = post_check(NORMAL_PHOTO + ".jpg", d, "image/jpeg")
    b = body(r)
    id_normal = b.get("id")
    record(2, "Foto ulos normal", "201, Lolos QC", r.status_code,
           r.status_code == 201 and b.get("status") == "Lolos QC",
           f"status={b.get('status')}, deteksi={len(b.get('detections') or [])}, ukuran={len(d)/1e6:.2f} MB", ms)

    # 3. not an image (PDF)
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
    r, ms = post_check("dokumen.pdf", pdf, "application/pdf")
    record(3, "Berkas bukan gambar (PDF)", "422", r.status_code, r.status_code == 422,
           str(body(r).get("message", body(r)))[:100], ms)

    # 4. image larger than 10 MB (random-noise PNG, about 12 MB)
    noise = np.random.default_rng(0).integers(0, 256, (2000, 2000, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(noise).save(buf, "PNG")
    big = buf.getvalue()
    r, ms = post_check("besar.png", big, "image/png")
    record(4, f"Gambar melebihi 10 MB ({len(big)/1e6:.1f} MB)", "422", r.status_code, r.status_code == 422,
           str(body(r).get("message", body(r)))[:100], ms)

    # 5. model service off
    print("\nStopping the model service for scenario 5...")
    stop_port(8000)
    if is_up(f"{MODEL_SERVICE}/docs"):
        raise SystemExit("Could not stop the model service on port 8000.")
    d = like_app(find_photo(NORMAL_PHOTO))
    r, ms = post_check(NORMAL_PHOTO + ".jpg", d, "image/jpeg")
    record(5, "Layanan model tidak aktif", "503", r.status_code, r.status_code == 503,
           str(body(r).get("message", body(r)))[:100], ms)
    print("Starting the model service again...")
    ensure_up("Model service", f"{MODEL_SERVICE}/docs", START_MODEL)

    # 6. history list
    r = requests.get(f"{BACKEND}/api/checks", headers={"Accept": "application/json"}, timeout=30)
    lst = body(r) if r.ok else []
    ids = [x.get("id") for x in lst] if isinstance(lst, list) else []
    newest_first = ids == sorted(ids, reverse=True)
    record(6, "Riwayat pemeriksaan", "200, terurut terbaru", r.status_code,
           r.status_code == 200 and id_normal in ids and id_defect in ids and newest_first,
           f"jumlah riwayat={len(ids)}, terurut terbaru={newest_first}")

    # 7. history detail + photo URL
    r = requests.get(f"{BACKEND}/api/checks/{id_defect}", headers={"Accept": "application/json"}, timeout=30)
    b = body(r)
    img_code = requests.get(b.get("image_url", ""), timeout=30).status_code if b.get("image_url") else None
    record(7, "Detail pemeriksaan", "200, data sama, foto dapat dibuka", r.status_code,
           r.status_code == 200 and b.get("status") == "Tidak Lolos QC" and img_code == 200,
           f"id={b.get('id')}, status={b.get('status')}, foto HTTP {img_code}")

    with open("backend_test_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print("\n===== SUMMARY =====")
    for x in rows:
        print(f"{x['no']}. {x['skenario']} | harapan: {x['diharapkan']} | HTTP {x['kode_http']} | "
              f"{x['sesuai']} | {x['keterangan']}" + (f" | {x['waktu_ms']} ms" if x['waktu_ms'] != '' else ""))
    print(f"Sesuai: {sum(x['sesuai'] == 'Ya' for x in rows)}/{len(rows)}")
