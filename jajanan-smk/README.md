# Jajanan SMK TI Pembangunan

Website marketplace jajanan sekolah. Pengunjung bisa lihat katalog jajanan dari
berbagai siswa (seller), lalu klik **Pesan via WhatsApp** untuk langsung chat
ke nomor WA penjualnya (nama produk otomatis kepasang di pesan). Ada halaman
**admin** buat nambah/edit/hapus seller & produk, datanya kesimpan di database
SQLite (`jajanan.db`) — jadi bukan hardcode di kode, bisa diubah kapan aja
lewat dashboard.

## Struktur folder

```
jajanan-smk/
├── app.py                 # server Flask + routing + database
├── requirements.txt
├── jajanan.db              # dibuat otomatis saat pertama kali run
├── static/
│   ├── style.css
│   └── uploads/            # foto produk yang diupload lewat admin
└── templates/
    ├── base.html
    ├── index.html           # katalog utama
    ├── seller.html           # halaman per-seller
    ├── admin_login.html
    └── admin_dashboard.html
```

## 1. Jalanin di komputer sendiri (untuk testing)

Butuh Python 3.9+ sudah terinstall.

```bash
cd jajanan-smk

# buat virtual environment (sekali aja)
python -m venv venv

# aktifkan
source venv/bin/activate        # Windows: venv\Scripts\activate

# install dependensi
pip install -r requirements.txt

# jalankan
python app.py
```

Buka browser ke `http://127.0.0.1:5000`.

**Login admin default:**
- Username: `admin`
- Password: `admin123`

⚠️ **Ganti password ini sebelum online-in ke publik.** Cara ganti ada di
bagian bawah README ini.

## 2. Supaya bisa diakses dari HP/laptop lain (hosting online)

Kalau cuma dijalanin di laptop sendiri (`python app.py`), yang bisa akses
cuma perangkat yang satu WiFi persis dengan laptop itu, dan servernya mati
kalau laptopnya dimatiin. Supaya bisa diakses dari **mana aja, kapan aja,
dari perangkat manapun** (sesuai yang diminta), website ini perlu di-**deploy**
ke layanan hosting. Beberapa opsi gratis yang cocok buat project kecil kayak
ini:

### Opsi A — Render.com (rekomendasi, gratis, gampang)
1. Push folder ini ke repository GitHub.
2. Daftar di [render.com](https://render.com), pilih **New > Web Service**,
   connect ke repo GitHub kamu.
3. Isi konfigurasi:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Tambahkan Environment Variables (di dashboard Render) biar aman:
   - `ADMIN_USERNAME` = username admin pilihanmu
   - `ADMIN_PASSWORD` = password admin pilihanmu
   - `SECRET_KEY` = string acak panjang (bebas, buat keamanan session)
5. Deploy. Render kasih URL publik (misal `https://jajanan-smk.onrender.com`)
   yang bisa dibuka dari perangkat manapun.

> Catatan: database SQLite di hosting gratis biasanya **tidak permanen**
> (bisa kereset tiap deploy ulang). Kalau butuh data yang beneran permanen
> di hosting gratis, opsi paling gampang adalah pindah ke PostgreSQL gratis
> (Render & Railway sama-sama nyediain) — bilang aja kalau mau dibantu
> migrasi ke sana.

### Opsi B — PythonAnywhere (gratis, khusus Python/Flask, cocok untuk pemula)
1. Daftar akun gratis di [pythonanywhere.com](https://www.pythonanywhere.com).
2. Upload folder project (lewat menu Files, atau `git clone` lewat Bash console).
3. Di menu **Web**, buat web app baru, pilih Flask, arahkan ke `app.py`.
4. Set environment variable `ADMIN_USERNAME` / `ADMIN_PASSWORD` di tab **Web**
   bagian "Environment variables".
5. Reload web app — langsung dapat URL publik gratis (`namamu.pythonanywhere.com`).

## 3. Cara pakai (untuk kamu / admin)

1. Buka `/admin`, login.
2. **Tambah Seller dulu** (nama siswa penjual, kelas, nomor WA aktif).
3. Baru **Tambah Produk**, pilih seller-nya, isi nama/harga/deskripsi, upload
   foto kalau ada.
4. Produk otomatis muncul di halaman utama. Kalau lagi habis, klik
   **Sembunyikan** di dashboard (gak perlu dihapus, bisa diaktifkan lagi nanti).

## 4. Ganti username/password admin

Cara paling aman: set lewat environment variable saat menjalankan/deploy:

```bash
export ADMIN_USERNAME="username_baru"
export ADMIN_PASSWORD="password_baru_yang_kuat"
export SECRET_KEY="string_acak_panjang_bebas"
python app.py
```

Di Render/PythonAnywhere, environment variable ini diisi lewat dashboard
hosting-nya (lihat bagian 2), jangan ditulis langsung di `app.py` kalau
project-nya di-push ke GitHub publik.

## 5. Pengembangan lanjutan yang bisa ditambah

- Kategori produk (makanan/minuman/snack)
- Rating / ulasan dari pembeli
- Multi-admin (tiap seller punya login sendiri buat kelola produknya)
- Notifikasi otomatis ke grup WA sekolah tiap ada produk baru
