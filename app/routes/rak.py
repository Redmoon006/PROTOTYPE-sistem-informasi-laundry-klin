"""Penempatan rak dan master rak."""
from flask import Blueprint, render_template, request

from ..constants import S_DI_RAK, S_LOLOS_QC
from ..db import buat_id, get_db
from ..services.rak import rak_dengan_pemakaian
from ..utils import kembali, tanggal_valid

bp = Blueprint("rak", __name__)


@bp.route("/rak")
def halaman_rak():
    conn = get_db()
    # Order yang bisa ditempatkan: sudah lolos pemeriksaan kualitas
    pesanan = conn.execute(
        """SELECT p.*, pel.nama,
                  (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
           FROM pesanan p LEFT JOIN pelanggan pel ON p.id_pelanggan = pel.id_pelanggan
           WHERE p.status_order = ?
           ORDER BY p.id_order""",
        (S_LOLOS_QC,),
    ).fetchall()
    rak = rak_dengan_pemakaian(conn)
    penempatan = conn.execute("""
        SELECT pr.*, r.kode_rak, pel.nama, p.status_order
        FROM penempatan_rak pr
        LEFT JOIN rak r ON pr.id_rak = r.id_rak
        LEFT JOIN pesanan p ON p.id_order = pr.id_order
        LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
        ORDER BY (pr.tanggal_pengambilan IS NOT NULL), pr.tanggal_penempatan DESC, pr.id_penempatan DESC
    """).fetchall()
    conn.close()
    return render_template("rak.html", pesanan=pesanan, rak=rak, penempatan=penempatan, active="rak")


@bp.route("/tambah_penempatan", methods=["POST"])
def tambah_penempatan():
    id_order = request.form.get("id_order", "")
    id_rak = request.form.get("id_rak", "")
    tgl = tanggal_valid(request.form.get("tanggal_penempatan"))
    if not tgl:
        return kembali("rak.halaman_rak", "tanggal_salah")

    conn = get_db()
    order = conn.execute("SELECT status_order FROM pesanan WHERE id_order = ?", (id_order,)).fetchone()
    rak = next((r for r in rak_dengan_pemakaian(conn) if r["id_rak"] == id_rak), None)
    if not order or not rak:
        conn.close()
        return kembali("rak.halaman_rak", "rak_tidak_valid")
    if order["status_order"] != S_LOLOS_QC:
        conn.close()
        return kembali("rak.halaman_rak", "rak_belum_lolos", o=id_order)
    if not conn.execute("SELECT 1 FROM item_pakaian WHERE id_order = ?", (id_order,)).fetchone():
        conn.close()
        return kembali("rak.halaman_rak", "rak_tanpa_item", o=id_order)
    if rak["penuh"]:
        conn.close()
        return kembali("rak.halaman_rak", "rak_penuh", x=rak["kode_rak"])

    conn.execute(
        "INSERT INTO penempatan_rak (id_order, id_rak, tanggal_penempatan) VALUES (?, ?, ?)",
        (id_order, id_rak, tgl.isoformat()),
    )
    conn.execute("UPDATE pesanan SET status_order = ? WHERE id_order = ?", (S_DI_RAK, id_order))
    conn.commit()
    conn.close()
    return kembali("rak.halaman_rak", "rak_ok", o=id_order, x=rak["kode_rak"])


@bp.route("/hapus_penempatan/<int:id_penempatan>", methods=["POST"])
def hapus_penempatan(id_penempatan):
    """Batalkan penempatan yang masih aktif (riwayat yang sudah diambil dipertahankan)."""
    conn = get_db()
    row = conn.execute(
        """SELECT pr.id_order, p.status_order FROM penempatan_rak pr
           JOIN pesanan p ON p.id_order = pr.id_order
           WHERE pr.id_penempatan = ? AND pr.tanggal_pengambilan IS NULL""",
        (id_penempatan,),
    ).fetchone()
    if row and row["status_order"] != S_DI_RAK:
        conn.close()
        return kembali("rak.halaman_rak", "rak_tidak_bisa_batal")
    if row:
        conn.execute("DELETE FROM penempatan_rak WHERE id_penempatan = ?", (id_penempatan,))
        conn.execute(
            "UPDATE pesanan SET status_order = ? WHERE id_order = ?", (S_LOLOS_QC, row["id_order"])
        )
        conn.commit()
    conn.close()
    return kembali("rak.halaman_rak")


@bp.route("/tambah_rak", methods=["POST"])
def tambah_rak():
    kode = request.form.get("kode_rak", "").strip()
    try:
        kapasitas = int(request.form.get("kapasitas_rak", ""))
    except ValueError:
        kapasitas = 0
    if not kode or kapasitas < 1:
        return kembali("rak.halaman_rak", "rak_input_salah")

    conn = get_db()
    if conn.execute("SELECT 1 FROM rak WHERE LOWER(kode_rak) = LOWER(?)", (kode,)).fetchone():
        conn.close()
        return kembali("rak.halaman_rak", "rak_kode_ada")
    conn.execute(
        "INSERT INTO rak VALUES (?, ?, ?)",
        (buat_id(conn, "rak", "id_rak", "RAK", lebar=2), kode, kapasitas),
    )
    conn.commit()
    conn.close()
    return kembali("rak.halaman_rak")


@bp.route("/hapus_rak/<id_rak>", methods=["POST"])
def hapus_rak(id_rak):
    conn = get_db()
    if conn.execute("SELECT 1 FROM penempatan_rak WHERE id_rak = ?", (id_rak,)).fetchone():
        conn.close()
        return kembali("rak.halaman_rak", "rak_punya_riwayat")
    conn.execute("DELETE FROM rak WHERE id_rak = ?", (id_rak,))
    conn.commit()
    conn.close()
    return kembali("rak.halaman_rak")
