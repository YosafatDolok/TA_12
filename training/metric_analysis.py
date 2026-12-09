# Analisis tambahan metrik deteksi model terpilih: P/R pada conf 0,01,
# AP pada IoU 0,5 dan 0,3, serta evaluasi tanpa membedakan kelas.
# Pakai: python metric_analysis.py [valid]
import sys

from ultralytics import YOLO

from common import CLASS_NAMES, RESULTS, ROOT, images, read_labels, save_csv

CONF_SYSTEM = 0.01
IOUS = [0.5, 0.3]


def xyxy(xc, yc, w, h):
    return (xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2)


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def evaluate(gts, preds, thr_iou, cls=None):
    """gts: {img: [(c, box)]}, preds: [(img, c, conf, box)]. cls=None -> tanpa membedakan kelas."""
    g = {k: [b for c, b in v if cls is None or c == cls] for k, v in gts.items()}
    p = sorted([x for x in preds if cls is None or x[1] == cls], key=lambda x: -x[2])
    n_gt = sum(len(v) for v in g.values())
    used = {k: [False] * len(v) for k, v in g.items()}
    tps, confs = [], []
    for img, _, conf, box in p:
        best, bi = 0.0, -1
        for j, gb in enumerate(g.get(img, [])):
            if not used[img][j]:
                o = iou(box, gb)
                if o > best:
                    best, bi = o, j
        ok = best >= thr_iou
        if ok:
            used[img][bi] = True
        tps.append(ok)
        confs.append(conf)
    # AP (interpolasi semua titik)
    tp_cum = fp_cum = 0
    prec, rec = [], []
    for ok in tps:
        tp_cum += ok
        fp_cum += not ok
        prec.append(tp_cum / (tp_cum + fp_cum))
        rec.append(tp_cum / n_gt if n_gt else 0.0)
    ap, prev_r = 0.0, 0.0
    for i in range(len(prec)):
        p_interp = max(prec[i:])
        ap += (rec[i] - prev_r) * p_interp
        prev_r = rec[i]
    # precision & recall pada ambang sistem
    sel = [ok for ok, c in zip(tps, confs) if c >= CONF_SYSTEM]
    tp = sum(sel)
    p_sys = tp / len(sel) if sel else 0.0
    r_sys = tp / n_gt if n_gt else 0.0
    r_max = (sum(tps) / n_gt) if n_gt else 0.0
    return {"n_anotasi": n_gt, "AP": ap, "P_conf001": p_sys, "R_conf001": r_sys, "R_maks": r_max}


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    data = ROOT / "ulos1280"
    model = YOLO(str(ROOT / "runs" / "ulos1280" / "weights" / "best.pt"))
    gts, preds = {}, []
    for p in images(data / split / "images"):
        gts[p.stem] = [(c, xyxy(xc, yc, w, h)) for c, xc, yc, w, h in read_labels(data / split / "labels" / (p.stem + ".txt"))]
        r = model.predict(str(p), imgsz=1280, conf=0.001, verbose=False)[0]
        for b in r.boxes:
            preds.append((p.stem, int(b.cls), float(b.conf), tuple(b.xyxyn[0].tolist())))

    rows = []
    groups = [(name, i) for i, name in enumerate(CLASS_NAMES)] + [("semua cacat (tanpa kelas)", None)]
    for name, c in groups:
        for t in IOUS:
            m = evaluate(gts, preds, t, c)
            rows.append({"kelas": name, "IoU": t, "anotasi": m["n_anotasi"], "AP": round(m["AP"], 4),
                         "precision_conf0.01": round(m["P_conf001"], 4), "recall_conf0.01": round(m["R_conf001"], 4),
                         "recall_maks_conf0.001": round(m["R_maks"], 4)})
    # mAP per IoU (rata-rata 3 kelas)
    for t in IOUS:
        aps = [r["AP"] for r in rows if r["IoU"] == t and r["kelas"] in CLASS_NAMES]
        rows.append({"kelas": "mAP (rata-rata 3 kelas)", "IoU": t, "anotasi": "", "AP": round(sum(aps) / 3, 4),
                     "precision_conf0.01": "", "recall_conf0.01": "", "recall_maks_conf0.001": ""})

    print(f"=== Analisis metrik, data {split}, model terpilih (Eksperimen 2)")
    print(f"{'kelas':28s} {'IoU':>4s} {'anot':>5s} {'AP':>7s} {'P@0,01':>7s} {'R@0,01':>7s} {'R maks':>7s}")
    for r in rows:
        f = lambda v: f"{v:7.3f}" if isinstance(v, float) else f"{str(v):>7s}"
        print(f"{r['kelas']:28s} {r['IoU']:4.1f} {str(r['anotasi']):>5s} {f(r['AP'])} {f(r['precision_conf0.01'])} "
              f"{f(r['recall_conf0.01'])} {f(r['recall_maks_conf0.001'])}")
    print("(AP@0,5 di sini bisa sedikit berbeda dari Ultralytics karena cara interpolasinya; yang resmi tetap angka Ultralytics.)")
    print("Disimpan:", save_csv(RESULTS / f"metric_analysis_{split}.csv", rows))
