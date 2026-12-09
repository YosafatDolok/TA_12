# Evaluasi satu eksperimen: metrik deteksi + keputusan QC per foto (J Youden).
# Pakai: python eval_exp.py <valid|test> <640|1280|1280noaug>
# Hasil disimpan di folder results.
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ultralytics import YOLO

from common import EXP, RESULTS, ROOT, base, has_twin_in_train, images, read_labels, save_csv, train_index

THRESHOLDS = [0.01, 0.02, 0.03, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
FINAL_CONF = {"640": 0.10, "1280": 0.01, "1280noaug": 0.01}  # ambang keputusan QC yang dipakai


def qc_confusion_png(truth, best_conf, conf, title, path):
    """Confusion matrix keputusan per foto: baris = label sebenarnya, kolom = keputusan model."""
    pred = [b >= conf for b in best_conf]
    cm = [[sum(t and q for t, q in zip(truth, pred)), sum(t and not q for t, q in zip(truth, pred))],
          [sum((not t) and q for t, q in zip(truth, pred)), sum((not t) and (not q) for t, q in zip(truth, pred))]]
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    ax.imshow(cm, cmap="Blues")
    top = max(map(max, cm))
    for i in range(2):
        for j in range(2):
            ax.text(j, i, cm[i][j], ha="center", va="center", fontsize=15,
                    color="white" if cm[i][j] > top / 2 else "black")
    ax.set_xticks([0, 1], ["Tidak Lolos QC", "Lolos QC"])
    ax.set_yticks([0, 1], ["Cacat", "Normal"])
    ax.set_xlabel(f"Keputusan model (conf {conf})")
    ax.set_ylabel("Label sebenarnya")
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return cm


def table(title, subset, truth, best_conf, rows):
    n_def, n_ok = sum(truth), len(truth) - sum(truth)
    print(f"\n{title}: {len(truth)} photos ({n_def} defect, {n_ok} normal)")
    print(" conf | accuracy | defect caught    | normal wrongly rejected | Youden J")
    for c in THRESHOLDS:
        pred = [b >= c for b in best_conf]
        tp = sum(t and q for t, q in zip(truth, pred))
        tn = sum((not t) and (not q) for t, q in zip(truth, pred))
        fp, fn = n_ok - tn, n_def - tp
        rec, fpr = tp / max(n_def, 1), fp / max(n_ok, 1)
        acc = (tp + tn) / max(len(truth), 1)
        print(f" {c:.2f} |  {acc:6.1%}  |  {tp:3d}/{n_def} ({rec:5.1%})  |"
              f"   {fp:3d}/{n_ok} ({fpr:5.1%})        | {rec - fpr:6.3f}")
        rows.append({"subset": subset, "conf": c, "foto": len(truth), "foto_cacat": n_def, "foto_normal": n_ok,
                     "TP": tp, "TN": tn, "FP": fp, "FN": fn, "akurasi": round(acc, 4),
                     "recall_qc": round(rec, 4), "precision_qc": round(tp / max(tp + fp, 1), 4),
                     "penolakan_normal": round(fpr, 4), "youden_j": round(rec - fpr, 4)})


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    key = sys.argv[2] if len(sys.argv) > 2 else "640"
    if key not in EXP:
        raise SystemExit(f"Eksperimen tidak dikenal: {key}. Pilihan: {', '.join(EXP)}")
    data_name, run_name, imgsz = EXP[key]
    data_dir = ROOT / data_name
    model = YOLO(str(ROOT / "runs" / run_name / "weights" / "best.pt"))
    print(f"=== Experiment imgsz={imgsz}, split={split}, model=runs\\{run_name}\\weights\\best.pt")
    tag = f"eval_{key}_{split}"

    # 1) metrik deteksi
    m = model.val(data=str(data_dir / "data.yaml"), split="val" if split == "valid" else split,
                  imgsz=imgsz, batch=2, workers=0, plots=True, verbose=True,
                  project=str(RESULTS), name=f"{tag}_ultralytics", exist_ok=True)
    print(f"\nDETECTION {split}: P={m.box.mp:.3f} R={m.box.mr:.3f} mAP50={m.box.map50:.4f} mAP50-95={m.box.map:.4f}")
    det = [{"kelas": "semua", "precision": round(float(m.box.mp), 4), "recall": round(float(m.box.mr), 4),
            "mAP50": round(float(m.box.map50), 4), "mAP50_95": round(float(m.box.map), 4)}]
    for i, c in enumerate(m.box.ap_class_index):
        p, r = float(m.box.p[i]), float(m.box.r[i])
        det.append({"kelas": m.names[int(c)], "precision": round(p, 4), "recall": round(r, 4),
                    "mAP50": round(float(m.box.ap50[i]), 4), "mAP50_95": round(float(m.box.ap[i]), 4)})
    for d in det:
        p, r = d["precision"], d["recall"]
        d["f1"] = round(2 * p * r / (p + r), 4) if p + r else 0.0
    print("Disimpan:", save_csv(RESULTS / f"{tag}_detection.csv", det))

    # 2) keputusan QC per foto
    train_stamps, train_ids = train_index(data_dir)
    imgs = images(data_dir / split / "images")
    truth, best_conf, clean, photos = [], [], [], []
    for p in imgs:
        t = bool(read_labels(data_dir / split / "labels" / (p.stem + ".txt")))
        r = model.predict(str(p), imgsz=imgsz, conf=0.001, verbose=False)[0]
        bc = float(r.boxes.conf.max()) if len(r.boxes) else 0.0
        cl = not has_twin_in_train(base(p.stem), train_stamps, train_ids)
        truth.append(t)
        best_conf.append(bc)
        clean.append(cl)
        photos.append({"foto": base(p.stem), "label": "cacat" if t else "normal",
                       "conf_tertinggi": round(bc, 4), "subset_bersih": cl})

    qc = []
    table(f"QC {split} - ALL", "semua", truth, best_conf, qc)
    keep = [i for i, ok in enumerate(clean) if ok]
    table(f"QC {split} - CLEAN ({len(imgs) - len(keep)} near-duplicates removed)", "bersih",
          [truth[i] for i in keep], [best_conf[i] for i in keep], qc)
    print("\nDisimpan:", save_csv(RESULTS / f"{tag}_qc.csv", qc))
    conf = FINAL_CONF[key]
    for name, idx in (("semua", list(range(len(truth)))), ("bersih", keep)):
        path = RESULTS / f"{tag}_qc_confusion_{name}.png"
        cm = qc_confusion_png([truth[i] for i in idx], [best_conf[i] for i in idx], conf,
                              f"Keputusan QC, data {split} ({name}), eksperimen {key}", path)
        print(f"QC confusion ({name}, conf {conf}): cacat->TidakLolos {cm[0][0]}, cacat->Lolos {cm[0][1]}, "
              f"normal->TidakLolos {cm[1][0]}, normal->Lolos {cm[1][1]}")
        print("Disimpan:", path)
    print("Confusion matrix per kelas (Ultralytics) disimpan di:", RESULTS / f"{tag}_ultralytics")
    print("Disimpan:", save_csv(RESULTS / f"{tag}_photos.csv", photos))
