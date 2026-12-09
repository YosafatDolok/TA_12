# Statistik dataset dari file label: jumlah foto, anotasi per kelas, ukuran kotak, foto kembar.
# Pakai: python dataset_stats.py [640|1280|1280noaug|raw]
import statistics
import sys

from PIL import Image

from common import (CLASS_NAMES, DATASETS, RESULTS, ROOT, SPLITS, base, has_twin_in_train, images,
                    read_labels, save_csv, train_index)


def pct(values, q):
    if not values:
        return 0
    values = sorted(values)
    return values[min(len(values) - 1, int(q * len(values)))]


def stats_for(key):
    data_dir = ROOT / DATASETS[key]
    if not data_dir.exists():
        print(f"[{key}] {data_dir} tidak ditemukan, dilewati.")
        return
    train_stamps, train_ids = train_index(data_dir)
    rows, boxes = [], []
    for split in SPLITS:
        imgs = images(data_dir / split / "images")
        if not imgs:
            continue
        per_class = [0] * len(CLASS_NAMES)
        photos_with_class = [0] * len(CLASS_NAMES)
        n_defect = n_normal = n_twin = 0
        originals = set()
        for p in imgs:
            originals.add(base(p.stem))
            labels = read_labels(data_dir / split / "labels" / (p.stem + ".txt"))
            if labels:
                n_defect += 1
            else:
                n_normal += 1
            if split != "train" and has_twin_in_train(base(p.stem), train_stamps, train_ids):
                n_twin += 1
            seen = set()
            if labels:
                with Image.open(p) as im:
                    W, H = im.size
            for c, xc, yc, w, h in labels:
                if c < len(per_class):
                    per_class[c] += 1
                    seen.add(c)
                boxes.append({"split": split, "foto": base(p.stem), "kelas": CLASS_NAMES[c] if c < len(CLASS_NAMES) else c,
                              "lebar_px": round(w * W), "tinggi_px": round(h * H),
                              "luas_relatif_%": round(w * h * 100, 3)})
            for c in seen:
                photos_with_class[c] += 1
        row = {"dataset": key, "split": split, "jumlah_citra": len(imgs), "foto_asli_unik": len(originals),
               "citra_cacat": n_defect, "citra_normal": n_normal,
               "near_duplicate_dgn_train": n_twin if split != "train" else "-",
               "subset_bersih": len(imgs) - n_twin if split != "train" else "-",
               "total_anotasi": sum(per_class)}
        for i, name in enumerate(CLASS_NAMES):
            row[f"anotasi_{name}"] = per_class[i]
            row[f"citra_berisi_{name}"] = photos_with_class[i]
        rows.append(row)

    # total
    tot = {"dataset": key, "split": "TOTAL"}
    for k in rows[0]:
        if k not in ("dataset", "split"):
            vals = [r[k] for r in rows if isinstance(r[k], int)]
            tot[k] = sum(vals) if vals else "-"
    rows.append(tot)

    print(f"\n=== Dataset {key}  ({data_dir})")
    print(f"{'split':6s} {'citra':>6s} {'asli':>5s} {'cacat':>6s} {'normal':>7s} {'twin':>5s} {'bersih':>7s} "
          + " ".join(f"{n[:12]:>12s}" for n in CLASS_NAMES) + f" {'total':>6s}")
    for r in rows:
        print(f"{r['split']:6s} {r['jumlah_citra']:6d} {r['foto_asli_unik']:5d} {r['citra_cacat']:6d} "
              f"{r['citra_normal']:7d} {str(r['near_duplicate_dgn_train']):>5s} {str(r['subset_bersih']):>7s} "
              + " ".join(f"{r['anotasi_' + n]:12d}" for n in CLASS_NAMES) + f" {r['total_anotasi']:6d}")
    print("(asli = foto asli unik sebelum augmentasi; twin = foto valid/test yang punya foto kembar/beruntun di train)")

    print("\nUkuran kotak (piksel, pada resolusi dataset ini):")
    for name in CLASS_NAMES:
        b = [x for x in boxes if x["kelas"] == name]
        if b:
            area = [x["luas_relatif_%"] for x in b]
            print(f"  {name:22s} n={len(b):4d}  lebar median {statistics.median(x['lebar_px'] for x in b):6.0f}  "
                  f"tinggi median {statistics.median(x['tinggi_px'] for x in b):6.0f}  "
                  f"luas relatif median {statistics.median(area):.2f}% (p10 {pct(area, .1):.2f}%, p90 {pct(area, .9):.2f}%)")

    print("Disimpan:", save_csv(RESULTS / f"dataset_stats_{key}.csv", rows))
    print("Disimpan:", save_csv(RESULTS / f"dataset_boxes_{key}.csv", boxes))


if __name__ == "__main__":
    keys = sys.argv[1:] or list(DATASETS)
    for k in keys:
        if k not in DATASETS:
            raise SystemExit(f"Kunci tidak dikenal: {k}. Pilihan: {', '.join(DATASETS)}")
        stats_for(k)
