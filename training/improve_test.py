# Coba beberapa cara menaikkan hasil QC tanpa training ulang:
# A model terpilih, B + TTA, C imgsz 1600, E gabungan eksperimen 1 dan 2.
# Ambang dipilih di subset bersih data validasi, hasil dilaporkan di data uji.
# Pakai: python improve_test.py
from ultralytics import YOLO

from common import RESULTS, ROOT, base, has_twin_in_train, images, read_labels, save_csv, train_index

T_GRID = [0.001, 0.002, 0.003, 0.005, 0.0075, 0.01, 0.02, 0.05]
T1_GRID = [0.05, 0.10, 0.15, 0.20]  # ambang Eksperimen 1 untuk cara E


def best_conf(model, paths, imgsz, augment=False):
    out = []
    for p in paths:
        r = model.predict(str(p), imgsz=imgsz, conf=0.0005, augment=augment, verbose=False)[0]
        out.append(float(r.boxes.conf.max()) if len(r.boxes) else 0.0)
    return out


def score(truth, pred, idx):
    d = sum(truth[i] for i in idx)
    n = len(idx) - d
    tp = sum(truth[i] and pred[i] for i in idx)
    fp = sum((not truth[i]) and pred[i] for i in idx)
    return {"cacat": f"{tp}/{d}", "normal_ditolak": f"{fp}/{n}",
            "akurasi": (tp + n - fp) / max(len(idx), 1), "J": tp / max(d, 1) - fp / max(n, 1)}


if __name__ == "__main__":
    data = ROOT / "ulos1280"
    m2 = YOLO(str(ROOT / "runs" / "ulos1280" / "weights" / "best.pt"))
    m1 = YOLO(str(ROOT / "runs" / "ulos" / "weights" / "best.pt"))
    train_stamps, train_ids = train_index(data)

    sets = {}
    for split in ("valid", "test"):
        paths = images(data / split / "images")
        truth = [bool(read_labels(data / split / "labels" / (p.stem + ".txt"))) for p in paths]
        clean = [i for i, p in enumerate(paths) if not has_twin_in_train(base(p.stem), train_stamps, train_ids)]
        print(f"[{split}] memprediksi {len(paths)} foto ...")
        conf = {
            "A": best_conf(m2, paths, 1280),
            "B": best_conf(m2, paths, 1280, augment=True),
            "C": best_conf(m2, paths, 1600),
            "exp1": best_conf(m1, paths, 640),
        }
        sets[split] = (paths, truth, clean, conf)

    names = {"A": "Acuan: Eksp. 2, imgsz 1280", "B": "Eksp. 2 + TTA", "C": "Eksp. 2, imgsz 1600",
             "E": "Gabungan Eksp. 1 dan 2"}
    rows, photo_rows = [], []
    for key in ("A", "B", "C", "E"):
        # pilih ambang pada subset bersih data validasi
        _, vt, vc, vconf = sets["valid"]
        cands = []
        if key == "E":
            for t2 in T_GRID:
                for t1 in T1_GRID:
                    pred = [a >= t2 or b >= t1 for a, b in zip(vconf["A"], vconf["exp1"])]
                    cands.append((score(vt, pred, vc)["J"], t2, t1))
        else:
            for t in T_GRID:
                pred = [c >= t for c in vconf[key]]
                cands.append((score(vt, pred, vc)["J"], t, None))
        jv, t2, t1 = max(cands, key=lambda c: (round(c[0], 6), c[1]))

        # laporkan pada data uji
        paths, tt, tc, tconf = sets["test"]
        if key == "E":
            pred = [a >= t2 or b >= t1 for a, b in zip(tconf["A"], tconf["exp1"])]
        else:
            pred = [c >= t2 for c in tconf[key]]
        s_all, s_clean = score(tt, pred, list(range(len(tt)))), score(tt, pred, tc)
        ambang = f"{t2}" + (f" / Eksp.1 {t1}" if t1 is not None else "")
        rows.append({"cara": names[key], "ambang": ambang, "J_validasi_bersih": round(jv, 3),
                     "uji_semua_cacat": s_all["cacat"], "uji_semua_normal_ditolak": s_all["normal_ditolak"],
                     "uji_semua_akurasi": round(s_all["akurasi"], 4), "uji_semua_J": round(s_all["J"], 3),
                     "uji_bersih_cacat": s_clean["cacat"], "uji_bersih_normal_ditolak": s_clean["normal_ditolak"],
                     "uji_bersih_akurasi": round(s_clean["akurasi"], 4), "uji_bersih_J": round(s_clean["J"], 3)})
        for i, p in enumerate(paths):
            photo_rows.append({"cara": key, "foto": base(p.stem), "label": "cacat" if tt[i] else "normal",
                               "keputusan": "Tidak Lolos QC" if pred[i] else "Lolos QC", "subset_bersih": i in tc})

    print(f"\n{'cara':30s} {'ambang':20s} {'J val':>6s} | {'uji semua: cacat':>16s} {'normal':>7s} {'akurasi':>8s} |"
          f" {'uji bersih: cacat':>17s} {'normal':>7s} {'akurasi':>8s} {'J':>6s}")
    for r in rows:
        print(f"{r['cara']:30s} {r['ambang']:20s} {r['J_validasi_bersih']:6.3f} | {r['uji_semua_cacat']:>16s} "
              f"{r['uji_semua_normal_ditolak']:>7s} {r['uji_semua_akurasi']:8.1%} | {r['uji_bersih_cacat']:>17s} "
              f"{r['uji_bersih_normal_ditolak']:>7s} {r['uji_bersih_akurasi']:8.1%} {r['uji_bersih_J']:6.3f}")
    print("\nCatatan: ambang dipilih pada data validasi; angka data uji tidak dipakai untuk memilih.")
    print("Disimpan:", save_csv(RESULTS / "improve_test.csv", rows))
    print("Disimpan:", save_csv(RESULTS / "improve_test_photos.csv", photo_rows))
