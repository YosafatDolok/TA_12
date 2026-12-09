# Salin foto ke folder per motif berdasarkan nama file.
# Foto yang namanya tidak ada motifnya masuk ke belum_diketahui.
# Jalankan sort_by_class.py dulu. Pakai: python sort_by_motif.py
import csv
import re
import shutil

from common import CLASS_NAMES, ROOT, save_csv

SRC = ROOT / "dataset_per_kelas"
OUT = ROOT / "dataset_per_motif"
# nama awal berkas -> nama folder motif (hanya yang namanya jelas tertulis)
NAMES = {"ragihotang": "Ragi Hotang", "ragi-hotang": "Ragi Hotang", "sadum": "Sadum",
         "sadum-angkola": "Sadum Angkola", "mangiring": "Mangiring", "sibolang": "Sibolang"}


def motif_folder(name):
    if re.match(r"^\d{8}_\d{6}", name):
        return f"belum_diketahui/foto_sendiri/{name[:4]}-{name[4:6]}-{name[6:8]}"
    m = re.match(r"^(ulos\d+)_img", name, flags=re.I)
    if m:
        return f"belum_diketahui/ulosNNN/{m.group(1).lower()}"
    prefix = re.sub(r"[-_ ]*\d+[-_ ]*.*$", "", name).strip("-")
    return NAMES.get(prefix.lower(), prefix)


if __name__ == "__main__":
    if not (SRC / "daftar_foto.csv").exists():
        raise SystemExit(f"{SRC} belum ada. Jalankan dulu: python sort_by_class.py")
    if OUT.exists():
        raise SystemExit(f"{OUT} sudah ada. Hapus folder itu dulu jika ingin menyusun ulang.")
    with open(SRC / "daftar_foto.csv", encoding="utf-8") as f:
        photos = list(csv.DictReader(f))

    rows, count = [], {}
    for r in photos:
        name = r["foto"]
        src = next((SRC / d / f"{name}.jpg" for d in r["folder"].split("; ")
                    if (SRC / d / f"{name}.jpg").exists()), None)
        if src is None:
            print("Tidak ditemukan:", name)
            continue
        folder = motif_folder(name)
        dst = OUT / folder / f"{name}.jpg"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
        top = "belum_diketahui" if folder.startswith("belum_diketahui") else folder
        count[top] = count.get(top, 0) + 1
        rows.append({"foto": name, "split": r["split"], "motif_folder": folder, "cacat": r["folder"],
                     **{f"anotasi_{n}": r[f"anotasi_{n}"] for n in CLASS_NAMES}})

    print("Disimpan di", OUT)
    for k, v in sorted(count.items(), key=lambda kv: (kv[0] == "belum_diketahui", -kv[1])):
        print(f"  {k:22s}: {v:4d} foto")
    n_kain = len({r['motif_folder'] for r in rows if r['motif_folder'].startswith('belum_diketahui/ulosNNN')})
    print(f"  (belum_diketahui\\ulosNNN berisi {n_kain} kain; cukup tentukan motif per folder kain)")
    print("Disimpan:", save_csv(OUT / "daftar_motif.csv", rows))
