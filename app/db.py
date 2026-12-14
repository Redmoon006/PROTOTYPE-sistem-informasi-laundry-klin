"""Koneksi SQLite, pembuatan skema, migrasi, dan pembuat ID otomatis."""
import os
import sqlite3
from datetime import datetime

from flask import current_app

from .constants import S_DI_RAK, S_DIPROSES


def get_db():
    conn = sqlite3.connect(current_app.config["DB_PATH"])
    conn.row_factory = sqlite3.Row
    return conn


def buat_id(conn, tabel, kolom, prefix, lebar=3):
    """ID otomatis: <prefix>-001, <prefix>-002, ... (nomor terbesar yang ada + 1)."""
    terbesar = 0
    for (nilai,) in conn.execute(
        f"SELECT {kolom} FROM {tabel} WHERE {kolom} LIKE ?", (prefix + "-%",)
    ):
        akhir = nilai.rsplit("-", 1)[-1]
        if akhir.isdigit():
            terbesar = max(terbesar, int(akhir))
    return f"{prefix}-{terbesar + 1:0{lebar}d}"



def init_db():
    db_path = current_app.config["DB_PATH"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    os.makedirs(current_app.config["UPLOAD_DIR"], exist_ok=True)

    # Database versi lama (pencatatan per kg + pembayaran) dicadangkan, bukan ditimpa.
    if os.path.exists(db_path):
        conn = get_db()
        kolom = [r[1] for r in conn.execute("PRAGMA table_info(item_pakaian)")]
        conn.close()
        if kolom and "kondisi_awal" not in kolom:
            cadangan = os.path.join(
                os.path.dirname(db_path), "laundry_lama_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".db"
            )
            os.rename(db_path, cadangan)
            print("Database versi lama dicadangkan ke:", cadangan)

    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS pelanggan (
            id_pelanggan TEXT PRIMARY KEY,
            nama TEXT NOT NULL,
            no_hp TEXT NOT NULL,
            alamat TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS pesanan (
            id_order TEXT PRIMARY KEY,
            id_pelanggan TEXT NOT NULL,
            tanggal_masuk TEXT NOT NULL,
            tanggal_selesai TEXT NOT NULL,
            status_order TEXT NOT NULL,
            layanan TEXT,
            FOREIGN KEY (id_pelanggan) REFERENCES pelanggan(id_pelanggan)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS item_pakaian (
            id_item TEXT PRIMARY KEY,
            id_order TEXT NOT NULL,
            jenis TEXT NOT NULL,
            warna TEXT,
            kondisi_awal TEXT NOT NULL,
            catatan TEXT,
            foto TEXT,
            FOREIGN KEY (id_order) REFERENCES pesanan(id_order)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS rak (
            id_rak TEXT PRIMARY KEY,
            kode_rak TEXT NOT NULL,
            kapasitas_rak INTEGER NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS penempatan_rak (
            id_penempatan INTEGER PRIMARY KEY AUTOINCREMENT,
            id_order TEXT NOT NULL,
            id_rak TEXT NOT NULL,
            tanggal_penempatan TEXT NOT NULL,
            tanggal_pengambilan TEXT,
            FOREIGN KEY (id_order) REFERENCES pesanan(id_order),
            FOREIGN KEY (id_rak) REFERENCES rak(id_rak)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS serah_terima (
            id_serah TEXT PRIMARY KEY,
            id_order TEXT NOT NULL,
            tanggal_serah TEXT NOT NULL,
            jumlah_tercatat INTEGER NOT NULL,
            jumlah_diverifikasi INTEGER NOT NULL,
            nama_penerima TEXT NOT NULL,
            catatan TEXT,
            FOREIGN KEY (id_order) REFERENCES pesanan(id_order)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS pemeriksaan (
            id_qc TEXT PRIMARY KEY,
            id_order TEXT NOT NULL,
            waktu TEXT NOT NULL,
            jumlah_tercatat INTEGER NOT NULL,
            jumlah_ditemukan INTEGER NOT NULL,
            hasil TEXT NOT NULL,
            petugas TEXT NOT NULL,
            catatan TEXT,
            FOREIGN KEY (id_order) REFERENCES pesanan(id_order)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS pemeriksaan_item (
            id_qc TEXT NOT NULL,
            id_item TEXT NOT NULL,
            hasil TEXT NOT NULL,
            PRIMARY KEY (id_qc, id_item)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS notifikasi (
            id_notifikasi TEXT PRIMARY KEY,
            id_order TEXT NOT NULL,
            jenis TEXT NOT NULL,
            pesan TEXT NOT NULL,
            status_kirim TEXT NOT NULL,
            waktu_dibuat TEXT NOT NULL,
            waktu_kirim TEXT,
            FOREIGN KEY (id_order) REFERENCES pesanan(id_order)
        )
    """)

    # Migrasi dari versi sebelumnya (data tidak hilang)
    if "layanan" not in [r[1] for r in c.execute("PRAGMA table_info(pesanan)")]:
        c.execute("ALTER TABLE pesanan ADD COLUMN layanan TEXT")
    c.execute(
        "UPDATE pesanan SET status_order = ? WHERE status_order IN ('Proses Cuci', 'Setrika & Packing')",
        (S_DIPROSES,),
    )
    c.execute(
        "UPDATE pesanan SET status_order = ? WHERE status_order = 'Siap Diambil (Di Rak)'",
        (S_DI_RAK,),
    )

    if c.execute("SELECT COUNT(*) FROM rak").fetchone()[0] == 0:
        c.executemany(
            "INSERT INTO rak VALUES (?, ?, ?)",
            [("RAK-01", "A-01", 10), ("RAK-02", "A-02", 10), ("RAK-03", "B-01", 15)],
        )
    conn.commit()
    conn.close()
