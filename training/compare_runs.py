# Bandingkan kurva training semua eksperimen dari runs\<run>\results.csv.
# Pakai: python compare_runs.py [640 1280 1280noaug]
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import EXP, RESULTS, ROOT

LABEL = {"640": "Eksp. 1 (640)", "1280": "Eksp. 2 (1280)", "1280noaug": "Eksp. 3 (1280, tanpa augmentasi)"}
PLOTS = [  # (kolom, nama file, label sumbu y)
    ("metrics/mAP50(B)", "map50", "mAP@0.5 (validasi)"),
    ("metrics/mAP50-95(B)", "map50_95", "mAP@0.5:0.95 (validasi)"),
    ("metrics/precision(B)", "precision", "Precision (validasi)"),
    ("metrics/recall(B)", "recall", "Recall (validasi)"),
    ("train/box_loss", "train_box_loss", "Box loss (latih)"),
    ("val/box_loss", "val_box_loss", "Box loss (validasi)"),
    ("train/cls_loss", "train_cls_loss", "Class loss (latih)"),
    ("val/cls_loss", "val_cls_loss", "Class loss (validasi)"),
]


def load(run):
    path = ROOT / "runs" / run / "results.csv"
    if not path.exists():
        return None
    with open(path, newline="") as f:
        rows = [{k.strip(): v.strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    return [{k: float(v) for k, v in r.items() if v not in ("", None)} for r in rows]


if __name__ == "__main__":
    keys = sys.argv[1:] or list(EXP)
    data, summary = {}, []
    for k in keys:
        if k not in EXP:
            raise SystemExit(f"Eksperimen tidak dikenal: {k}. Pilihan: {', '.join(EXP)}")
        rows = load(EXP[k][1])
        if not rows:
            print(f"[{k}] runs\\{EXP[k][1]}\\results.csv tidak ditemukan, dilewati.")
            continue
        data[k] = rows
        # best.pt dipilih dari fitness = mAP@0.5:0.95
        best = max(rows, key=lambda r: r.get("metrics/mAP50-95(B)", 0))
        last = rows[-1]
        summary.append({
            "eksperimen": LABEL.get(k, k), "imgsz": EXP[k][2], "epoch_dijalankan": int(last["epoch"]),
            "epoch_terbaik": int(best["epoch"]),
            "precision_terbaik": round(best.get("metrics/precision(B)", 0), 4),
            "recall_terbaik": round(best.get("metrics/recall(B)", 0), 4),
            "mAP50_terbaik": round(best.get("metrics/mAP50(B)", 0), 4),
            "mAP50_95_terbaik": round(best.get("metrics/mAP50-95(B)", 0), 4),
            "mAP50_maks_sepanjang_pelatihan": round(max(r.get("metrics/mAP50(B)", 0) for r in rows), 4),
            "val_box_loss_akhir": round(last.get("val/box_loss", 0), 4),
            "waktu_total_jam": round(last.get("time", 0) / 3600, 2),
        })

    if not data:
        raise SystemExit("Tidak ada results.csv yang bisa dibaca.")

    print(f"\n{'eksperimen':34s} {'epoch':>5s} {'best':>5s} {'P':>6s} {'R':>6s} {'mAP50':>6s} {'mAP50-95':>8s} {'jam':>5s}")
    for s in summary:
        print(f"{s['eksperimen']:34s} {s['epoch_dijalankan']:5d} {s['epoch_terbaik']:5d} {s['precision_terbaik']:6.3f} "
              f"{s['recall_terbaik']:6.3f} {s['mAP50_terbaik']:6.3f} {s['mAP50_95_terbaik']:8.4f} {s['waktu_total_jam']:5.2f}")
    print("(nilai 'terbaik' = epoch yang dipilih Ultralytics sebagai best.pt, yaitu mAP@0.5:0.95 tertinggi; data validasi)")

    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "compare_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=summary[0].keys())
        w.writeheader()
        w.writerows(summary)
    print("Disimpan:", RESULTS / "compare_runs.csv")

    for col, name, ylabel in PLOTS:
        fig, ax = plt.subplots(figsize=(7, 4))
        drawn = False
        for k, rows in data.items():
            pts = [(r["epoch"], r[col]) for r in rows if col in r]
            if pts:
                ax.plot(*zip(*pts), label=LABEL.get(k, k), linewidth=1.5)
                drawn = True
        if not drawn:
            plt.close(fig)
            continue
        ax.set_xlabel("Epoch")
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        out = RESULTS / f"compare_{name}.png"
        fig.savefig(out, dpi=200)
        plt.close(fig)
        print("Disimpan:", out)
