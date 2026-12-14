# Sistem Informasi Laundry Klin

Sistem informasi berbasis web untuk **LaundryKlin KOE - Kupang**: pencatatan pesanan per pakaian,
pemeriksaan kualitas, penyimpanan di rak, dan notifikasi pengambilan. Dikembangkan sebagai proyek
mata kuliah Sistem Informasi (Kelompok 1, Universitas Nusa Cendana).

Dibangun dengan **Flask** dan **SQLite**. Tampilan dioptimalkan untuk tablet.

## Fitur

| Modul | Fungsi |
|---|---|
| Pemesanan | Cari pelanggan lewat nomor HP, daftarkan pelanggan baru, buat pesanan (ID otomatis `ORD-YYYYMMDD-NNN`), catat item pakaian dengan foto dan kondisi awal, cetak label barcode 60 x 70 mm |
| Pemeriksaan | Petugas mencocokkan jumlah dan kondisi tiap item dengan data awal setelah diproses |
| Rak | Penempatan order yang lolos pemeriksaan ke rak berkode lokasi, dengan pengecekan kapasitas |
| Notifikasi | Order ditandai siap diambil, pesan untuk pelanggan dibuat otomatis dan dikirim lewat tautan WhatsApp |
| Serah Terima | Verifikasi jumlah item saat cucian diambil pelanggan |
| Laporan | Item bermasalah, riwayat pemeriksaan, lama penyimpanan, kapasitas rak, riwayat pengambilan |

Sistem ini tidak mencakup pembayaran.

## Alur status pesanan

```
Diterima -> Diproses -> Menunggu Pemeriksaan -> Lolos Pemeriksaan
         -> Disimpan di Rak -> Siap Diambil -> Sudah Diambil
```

Jika pemeriksaan tidak lolos, pesanan kembali ke **Diproses** untuk diperbaiki. Penjelasan lengkap
ada di [docs/alur-kerja.md](docs/alur-kerja.md).

## Menjalankan

Butuh Python 3.9 atau lebih baru.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Buka http://127.0.0.1:5000. Database dibuat otomatis di `instance/laundry.db` saat pertama dijalankan.

Agar bisa dibuka dari tablet di jaringan yang sama:

```bash
APP_HOST=0.0.0.0 python run.py   # PowerShell: $env:APP_HOST="0.0.0.0"; python run.py
```

## Konfigurasi

Lewat variabel lingkungan, contohnya ada di [.env.example](.env.example).

| Variabel | Bawaan | Keterangan |
|---|---|---|
| `APP_HOST`, `APP_PORT` | `127.0.0.1`, `5000` | Alamat server |
| `FLASK_DEBUG` | `0` | Isi `1` hanya saat pengembangan |
| `OUTLET_NAME` | `LaundryKlin KOE - Kupang` | Nama outlet di header |
| `BATAS_LAMA_SIMPAN_HARI` | `3` | Batas hari cucian di rak ditandai "lama" |
| `LAUNDRY_DB` | `instance/laundry.db` | Lokasi database |
| `LAUNDRY_UPLOAD_DIR` | `app/static/uploads` | Lokasi foto item |

## Struktur proyek

```
.
├── app/
│   ├── __init__.py          # create_app(): blueprint, filter, konteks template
│   ├── config.py            # konfigurasi dan variabel lingkungan
│   ├── constants.py         # status order, layanan, daftar pilihan, menu
│   ├── messages.py          # teks pesan setelah aksi
│   ├── db.py                # koneksi, skema, migrasi, ID otomatis
│   ├── utils.py             # nomor HP, tautan WhatsApp, foto, pengalihan
│   ├── routes/              # satu blueprint per modul
│   │   ├── beranda.py
│   │   ├── pelanggan.py
│   │   ├── pemesanan.py     # pesanan, item pakaian, label
│   │   ├── pemeriksaan.py
│   │   ├── rak.py
│   │   ├── notifikasi.py
│   │   ├── serah_terima.py
│   │   └── laporan.py
│   ├── services/            # logika yang dipakai lebih dari satu halaman
│   │   ├── barcode128.py    # pembuat barcode Code 128 (SVG, tanpa dependensi)
│   │   ├── laporan.py
│   │   ├── pelanggan.py
│   │   └── rak.py
│   ├── templates/
│   └── static/              # style.css, label.css, uploads/
├── docs/
├── instance/                # database lokal (tidak di-commit)
├── run.py                   # titik masuk
├── requirements.txt
└── .env.example
```

## Catatan

- **Notifikasi WhatsApp**: pesan dibuat otomatis, lalu petugas menekan tombol *Kirim via WhatsApp* yang
  membuka WhatsApp dengan pesan terisi. Pengiriman otomatis penuh membutuhkan WhatsApp Business API.
- **Database versi lama**: jika `laundry.db` dari versi sebelumnya ada di folder proyek, file itu
  dipindahkan ke `instance/` secara otomatis. Database dengan skema yang jauh lebih lama dicadangkan
  menjadi `laundry_lama_*.db`, bukan ditimpa.
- **Label**: cetak dari tombol *Label* di daftar pesanan. Pilih printer label dan matikan
  header/footer peramban.
- **Data pelanggan**: `instance/` dan `app/static/uploads/` berisi data pelanggan dan tidak ikut Git.
