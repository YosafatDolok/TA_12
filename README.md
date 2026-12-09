# Ulos QC: Quality Control Otomatis Deteksi Cacat Tenun Ulos

Sistem pemeriksaan kualitas foto kain ulos sebelum dipasarkan. Model **YOLO26s** mendeteksi tiga jenis cacat visual, yaitu **lidi lepas**, **motif tidak simetris**, dan **warna tidak konsisten**, lalu sistem memberikan keputusan **"Lolos QC"** atau **"Tidak Lolos QC"** untuk setiap foto.

Proyek Tugas Akhir D3 Teknologi Informasi, Institut Teknologi Del.

## Arsitektur

```
Aplikasi Flutter (ponsel)  ->  Backend Laravel (port 8001)  ->  Layanan model FastAPI + YOLO26s (port 8000)
                           <-  hasil + riwayat (SQLite)     <-  status QC + daftar deteksi (JSON)
```

| Folder | Isi |
| --- | --- |
| `app/` | Aplikasi mobile Flutter: ambil/pilih foto, kirim, tampilkan hasil dan riwayat |
| `backend/` | Laravel: validasi berkas, simpan foto, teruskan ke layanan model, simpan riwayat di tabel `checks` |
| `model_service/` | FastAPI: memuat `best.pt` dan menyediakan `POST /predict` |
| `training/` | Skrip pelatihan, evaluasi, dan pengujian |

## Model

| Item | Nilai |
| --- | --- |
| Arsitektur | YOLO26s (Ultralytics), transfer learning dari `yolo26s.pt` |
| Model final | Eksperimen 2: citra 1280 piksel, epoch 89 (`model_service/best.pt`, versi `yolo26s-1280-e89`) |
| Ambang confidence | 0,01 (indeks Youden terbesar pada subset bersih data validasi) |
| Dataset | 531 citra asli, 3 kelas cacat, split 70/20/10, augmentasi 3x pada data latih (Roboflow) |

Hasil pada subset uji bersih (13 foto cacat, 20 foto normal): 10/13 foto cacat tertangkap (recall QC 76,9%), 4/20 foto normal salah ditolak, akurasi 78,8%. mAP@0.5 terbaik pada data validasi 0,133. Rincian ada di dokumen TA.

## Menjalankan sistem

Ketiga bagian dijalankan di laptop yang sama; ponsel harus berada di jaringan Wi-Fi yang sama.

### 1. Layanan model (FastAPI)

```bash
cd model_service
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 2. Backend (Laravel)

```bash
cd backend
composer install
copy .env.example .env
php artisan key:generate
php artisan migrate
php artisan storage:link
php artisan serve --host 0.0.0.0 --port 8001
```

Alamat layanan model diatur lewat `MODEL_SERVICE_URL` di `.env` (bawaan `http://127.0.0.1:8000`).

### 3. Aplikasi (Flutter)

1. Ubah `baseUrl` di `app/lib/services/api_service.dart` menjadi alamat IP laptop, misalnya `http://192.168.1.10:8001`.
2. Jalankan:

```bash
cd app
flutter pub get
flutter run
```

## Pelatihan dan evaluasi

Dataset tidak disertakan di repository karena ukurannya besar. Ekspor dataset dari Roboflow dalam format YOLO, lalu ekstrak ke `training/ulos` (640 piksel) dan `training/ulos1280` (1280 piksel). Lokasi folder pada skrip masih memakai `D:\TA_12\training`; sesuaikan jika berbeda.

| Skrip | Fungsi |
| --- | --- |
| `common.py` | Pengaturan bersama: lokasi folder, daftar eksperimen, aturan foto kembar |
| `dataset_stats.py` | Statistik dataset per *split*: jumlah citra, foto cacat/normal, anotasi per kelas, ukuran kotak, foto kembar |
| `train.py` | Eksperimen 1 (640 piksel) |
| `train1280.py` | Eksperimen 2 (1280 piksel) |
| `make_noaug1280.py` lalu `train1280_noaug.py` | Eksperimen 3 (1280 piksel tanpa augmentasi) |
| `resume1280.py`, `resume_noaug.py` | Melanjutkan pelatihan dari `last.pt` |
| `compare_runs.py` | Grafik dan tabel perbandingan pelatihan antar eksperimen |
| `eval_exp.py` | Metrik deteksi + keputusan QC per foto + indeks Youden, contoh `python eval_exp.py valid 1280` |
| `predict_samples.py` | Contoh foto dengan kotak *ground truth* dan prediksi |
| `api_test.py` | Pengujian konsistensi dan waktu respons layanan model, juga untuk folder foto uji lapangan |
| `backend_test.py` | Pengujian black-box backend |

Semua keluaran tersimpan di `training/results/`. Urutan dan contoh perintah lengkap ada di `training/README.md`.

Pasang dependensi dengan `pip install -r training/requirements.txt` setelah memasang PyTorch versi CUDA (lihat komentar di berkas tersebut).
