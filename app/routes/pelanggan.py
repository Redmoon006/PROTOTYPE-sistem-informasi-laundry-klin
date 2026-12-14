"""Tambah dan hapus pelanggan (pencarian pelanggan ada di halaman Pemesanan)."""
from flask import Blueprint, request

from ..db import buat_id, get_db
from ..services.pelanggan import cari_pelanggan
from ..utils import ke_pelanggan, kembali, normalisasi_hp

bp = Blueprint("pelanggan", __name__)


@bp.route("/tambah_pelanggan", methods=["POST"])
def tambah_pelanggan():
    nama = request.form.get("nama", "").strip()
    no_hp = request.form.get("no_hp", "").strip()
    alamat = request.form.get("alamat", "").strip()
    if not nama or not alamat or len(normalisasi_hp(no_hp)) < 9:
        return kembali("pemesanan.halaman_pemesanan", "hp_tidak_valid", hp=no_hp)

    conn = get_db()
    ada = cari_pelanggan(conn, no_hp)
    if ada:  # nomor sudah terdaftar: jangan buat pelanggan ganda
        conn.close()
        return kembali(
            "pemesanan.halaman_pemesanan", "pelanggan_sudah_ada",
            pelanggan=ada["id_pelanggan"], x=ada["nama"],
        )
    id_pelanggan = buat_id(conn, "pelanggan", "id_pelanggan", "PLG")
    conn.execute(
        "INSERT INTO pelanggan VALUES (?, ?, ?, ?)", (id_pelanggan, nama, no_hp, alamat)
    )
    conn.commit()
    conn.close()
    return kembali("pemesanan.halaman_pemesanan", "pelanggan_ok", pelanggan=id_pelanggan, x=nama)


@bp.route("/hapus_pelanggan/<id_pelanggan>", methods=["POST"])
def hapus_pelanggan(id_pelanggan):
    conn = get_db()
    punya_order = conn.execute(
        "SELECT COUNT(*) FROM pesanan WHERE id_pelanggan = ?", (id_pelanggan,)
    ).fetchone()[0]
    if punya_order:
        conn.close()
        return ke_pelanggan("pelanggan_punya_order")
    conn.execute("DELETE FROM pelanggan WHERE id_pelanggan = ?", (id_pelanggan,))
    conn.commit()
    conn.close()
    return ke_pelanggan()


@bp.route("/hapus_semua_pelanggan", methods=["POST"])
def hapus_semua_pelanggan():
    # Hanya pelanggan tanpa order yang dihapus; yang punya order dipertahankan.
    conn = get_db()
    dilewati = conn.execute(
        "SELECT COUNT(*) FROM pelanggan WHERE id_pelanggan IN (SELECT id_pelanggan FROM pesanan)"
    ).fetchone()[0]
    conn.execute(
        "DELETE FROM pelanggan WHERE id_pelanggan NOT IN (SELECT id_pelanggan FROM pesanan)"
    )
    conn.commit()
    conn.close()
    return ke_pelanggan("pelanggan_sebagian" if dilewati else None)
