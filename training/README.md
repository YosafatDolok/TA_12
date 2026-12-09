# Folder `training`

Skrip pelatihan, evaluasi, dan pengujian model YOLO26s untuk deteksi cacat tenun ulos.
Semua skrip dijalankan dari folder ini dengan lingkungan `.venv` aktif:

```
cd D:\TA_12\training
.venv\Scripts\activate
```

Lokasi proyek, daftar eksperimen, dan aturan foto kembar (*near-duplicate*) diatur di satu tempat, yaitu `common.py`.
Semua keluaran berupa tabel (CSV) dan grafik (PNG) disimpan di folder `results\`, sehingga setiap angka pada dokumen TA dapat ditelusuri ke berkas sumbernya.

## Struktur data

| Folder | Isi |
| --- | --- |
| `ulos\` | Ekspor Roboflow 640 × 640 (Eksperimen 1) |
| `ulos1280\` | Ekspor Roboflow 1280 × 1280 (Eksperimen 2, model final) |
| `ulos1280_noaug\` | Dibuat oleh `make_noaug1280.py` (Eksperimen 3) |
| `ulos_noaug\` | Ekspor Roboflow tanpa *preprocessing* dan augmentasi (foto mentah) |
| `runs\<eksperimen>\` | Hasil pelatihan Ultralytics: `results.csv`, grafik, `weights\best.pt` |
| `results\` | Keluaran skrip evaluasi dan analisis |
| `latar_kosong\` | Foto latar tanpa ulos milik sendiri (meja, lantai, dinding, kasur) |
| `minc_raw\`, `ulos_cls\` | Dibuat oleh `make_cls_dataset.py` |

Folder dataset dan `runs\` tidak disimpan di GitHub karena ukurannya besar.

## Urutan menjalankan

| No | Skrip | Fungsi | Keluaran |
| --- | --- | --- | --- |
| 1 | `dataset_stats.py` | Menghitung jumlah citra, foto cacat/normal, foto asli unik, anotasi per kelas, ukuran kotak, dan foto kembar di valid/test untuk setiap *split* | `results\dataset_stats_<data>.csv`, `results\dataset_boxes_<data>.csv` |
| 2 | `train.py` | Eksperimen 1 (640 piksel) | `runs\ulos\` |
| 3 | `train1280.py` | Eksperimen 2 (1280 piksel) | `runs\ulos1280\` |
| 4 | `make_noaug1280.py` lalu `train1280_noaug.py` | Eksperimen 3 (1280 piksel tanpa augmentasi) | `ulos1280_noaug\`, `runs\ulos1280_noaug\` |
| – | `resume1280.py`, `resume_noaug.py` | Melanjutkan pelatihan yang terhenti dari `last.pt` | – |
| 5 | `compare_runs.py` | Membandingkan kurva dan ringkasan pelatihan semua eksperimen | `results\compare_runs.csv`, `results\compare_*.png` |
| 6 | `eval_exp.py <split> <eksperimen>` | Metrik deteksi (keseluruhan dan per kelas), keputusan QC per foto, subset bersih, dan indeks Youden | `results\eval_<eksperimen>_<split>_{detection,qc,photos}.csv` |
| 7 | `predict_samples.py` | Contoh foto dengan kotak *ground truth* (hijau) dan prediksi (merah) untuk gambar laporan | `results\samples\...` |
| 8 | `api_test.py [folder]` | Konsistensi keputusan API dengan model, dan waktu respons. Bisa juga untuk foto uji lapangan/pencahayaan | `api_test_results.csv` atau `results\api_test_<folder>.csv` |
| 9 | `backend_test.py` | Pengujian *black-box* *backend* Laravel | `backend_test_results.csv` |
| 10 | `metric_analysis.py`, `improve_test.py`, `resolution_test.py` | Analisis metrik pendukung, upaya peningkatan keputusan QC, dan pengujian resolusi foto | `results\metric_analysis_test.csv`, `results\improve_test*.csv`, `results\resolution_test*.csv` |
| 11 | `make_cls_dataset.py` | Dataset klasifikasi "ulos" vs "kosong" (foto ulos + MINC-2500 + foto latar kosong sendiri di `latar_kosong\`) | `ulos_cls\` |
| 12 | `train_cls.py` | Melatih model klasifikasi YOLO26n-cls untuk fitur "Tidak ada ulos di foto ini" | `runs\ulos_cls\` |
| 13 | `eval_cls.py` | Evaluasi model klasifikasi dan pemilihan ambang (tidak boleh menolak foto ulos pada data validasi) | `results\eval_cls*.csv` |
| – | `sort_by_class.py [--augmentasi] [--kotak]` | Menyalin foto ke folder per jenis cacat (dan `normal`): foto asli, atau dengan `--augmentasi` data latih model final beserta salinan augmentasinya; opsional dengan kotak anotasi | `dataset_per_kelas\`, `dataset_per_kelas_augmentasi\` |
| – | `sort_by_motif.py` | Menyalin foto asli ke folder per motif ulos berdasarkan nama berkas; foto tanpa nama motif masuk `belum_diketahui\` (per nomor kain / per hari) | `dataset_per_motif\` |

Contoh perintah:

```
python dataset_stats.py                 # semua dataset
python dataset_stats.py 1280            # satu dataset: 640, 1280, 1280noaug, raw
python compare_runs.py 1280 1280noaug   # dengan vs tanpa augmentasi
python eval_exp.py valid 1280           # memilih ambang pada data validasi
python eval_exp.py test 1280            # melaporkan hasil akhir pada data uji
python predict_samples.py 1280 test --n 9
python predict_samples.py 1280 test --photos 20261106_150555 BM-Mesin-156
python predict_samples.py 1280 --folder D:\foto_lapangan
python api_test.py D:\foto_lapangan     # layanan model harus aktif di port 8000
```

`eval_exp.py`, `predict_samples.py`, dan `api_test.py` membutuhkan bobot di `runs\...\weights\best.pt`. `compare_runs.py` dan `dataset_stats.py` tidak membutuhkan GPU.
