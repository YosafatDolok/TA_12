# Evaluasi model klasifikasi ulos vs kosong dan cari ambangnya.
# Ambang = yang terkecil yang tidak menolak foto ulos di data validasi.
# Pakai: python eval_cls.py
from ultralytics import YOLO

from common import RESULTS, ROOT, images, save_csv

DATA = ROOT / "ulos_cls"
THRESHOLDS = [0.50, 0.70, 0.80, 0.90, 0.95, 0.99]


def score(model, split):
    kosong_id = [k for k, v in model.names.items() if v == "kosong"][0]
    rows = []
    for label in ("ulos", "kosong"):
        for p in images(DATA / split / label):
            r = model.predict(str(p), imgsz=224, verbose=False)[0]
            rows.append({"split": split, "foto": p.name, "label": label,
                         "p_kosong": round(float(r.probs.data[kosong_id]), 4)})
    return rows


def table(rows, t):
    u = [r for r in rows if r["label"] == "ulos"]
    k = [r for r in rows if r["label"] == "kosong"]
    ulos_ditolak = sum(r["p_kosong"] >= t for r in u)
    kosong_tertangkap = sum(r["p_kosong"] >= t for r in k)
    akurasi = (len(u) - ulos_ditolak + kosong_tertangkap) / max(len(rows), 1)
    return ulos_ditolak, len(u), kosong_tertangkap, len(k), akurasi


if __name__ == "__main__":
    model = YOLO(str(ROOT / "runs" / "ulos_cls" / "weights" / "best.pt"))
    summary, photos = [], []
    chosen = None
    for split in ("val", "test"):
        rows = score(model, split)
        photos += rows
        print(f"\n{split.upper()}  | ambang | ulos ditolak | kosong tertangkap | akurasi")
        for t in THRESHOLDS:
            ud, nu, kt, nk, acc = table(rows, t)
            print(f"        |  {t:.2f}  |   {ud:3d}/{nu:<3d}    |     {kt:3d}/{nk:<3d}      | {acc:6.1%}")
            summary.append({"split": split, "ambang": t, "ulos_ditolak": f"{ud}/{nu}",
                            "kosong_tertangkap": f"{kt}/{nk}", "akurasi": round(acc, 4)})
            if split == "val" and chosen is None and ud == 0:
                chosen = t
        if split == "val":
            worst = sorted((r for r in rows if r["label"] == "ulos"), key=lambda r: -r["p_kosong"])[:3]
            print("  3 foto ulos dengan p_kosong tertinggi:", [(r["foto"][:30], r["p_kosong"]) for r in worst])

    print("\nAmbang terpilih (validasi, tidak ada foto ulos yang ditolak):",
          chosen if chosen is not None else "tidak ada; pakai 0.99 dan periksa foto ulos yang ditolak")
    for split in ("test",):
        rows = [r for r in photos if r["split"] == split]
        t = chosen or 0.99
        ud, nu, kt, nk, acc = table(rows, t)
        print(f"Hasil data uji pada ambang {t}: ulos ditolak {ud}/{nu}, kosong tertangkap {kt}/{nk}, akurasi {acc:.1%}")
        for r in rows:
            if (r["label"] == "ulos") == (r["p_kosong"] >= t):
                print(f"  salah: {r['label']:6s} {r['foto']}  p_kosong={r['p_kosong']}")
    print("Disimpan:", save_csv(RESULTS / "eval_cls.csv", summary))
    print("Disimpan:", save_csv(RESULTS / "eval_cls_photos.csv", photos))
