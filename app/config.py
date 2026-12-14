"""Konfigurasi aplikasi. Nilai bisa diubah lewat variabel lingkungan (lihat .env.example)."""
import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    # Lokasi database dan foto
    DB_PATH = os.environ.get("LAUNDRY_DB", os.path.join(BASE_DIR, "instance", "laundry.db"))
    UPLOAD_DIR = os.environ.get("LAUNDRY_UPLOAD_DIR", os.path.join(APP_DIR, "static", "uploads"))
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024  # foto maksimal 12 MB

    # Nama outlet yang tampil di header aplikasi
    OUTLET_NAME = os.environ.get("OUTLET_NAME", "LaundryKlin KOE - Kupang")

    # Cucian di rak dianggap "lama" jika sudah disimpan sekian hari atau lebih
    BATAS_LAMA_SIMPAN_HARI = int(os.environ.get("BATAS_LAMA_SIMPAN_HARI", "3"))
