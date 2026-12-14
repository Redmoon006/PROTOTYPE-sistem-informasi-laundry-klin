"""Serah terima cucian kepada pelanggan."""
from datetime import datetime

from flask import Blueprint, render_template, request

from ..constants import S_SELESAI, S_SIAP
from ..db import buat_id, get_db
from ..utils import kembali

bp = Blueprint("serah_terima", __name__)


@bp.route("/serah_terima")
def halaman_serah_terima():
    conn = get_db()
    di_rak = conn.execute(
        """SELECT p.id_order, pel.nama, r.kode_rak, pr.tanggal_penempatan,
                  (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
           FROM pesanan p
           JOIN penempatan_rak pr ON pr.id_order = p.id_order AND pr.tanggal_pengambilan IS NULL
           JOIN rak r ON r.id_rak = pr.id_rak
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           WHERE p.status_order = ?
           ORDER BY pr.tanggal_penempatan""",
        (S_SIAP,),
    ).fetchall()
    riwayat = conn.execute(
        """SELECT s.*, pel.nama
           FROM serah_terima s
           JOIN pesanan p ON p.id_order = s.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           ORDER BY s.tanggal_serah DESC, s.id_serah DESC"""
    ).fetchall()
    conn.close()
    return render_template(
        "serah_terima.html", di_rak=di_rak, riwayat=riwayat, active="serah"
    )


@bp.route("/proses_serah_terima", methods=["POST"])
def proses_serah_terima():
    id_order = request.form.get("id_order", "").strip().upper()
    penerima = request.form.get("nama_penerima", "").strip()
    catatan = request.form.get("catatan", "").strip()
    try:
        diverifikasi = int(request.form.get("jumlah_diverifikasi", ""))
    except ValueError:
        diverifikasi = -1
    if not id_order or not penerima or diverifikasi < 0:
        return kembali("serah_terima.halaman_serah_terima", "serah_input_salah")

    conn = get_db()
    order = conn.execute("SELECT status_order FROM pesanan WHERE id_order = ?", (id_order,)).fetchone()
    if not order:
        conn.close()
        return kembali("serah_terima.halaman_serah_terima", "serah_tidak_ditemukan", o=id_order)
    if order["status_order"] != S_SIAP:
        conn.close()
        return kembali("serah_terima.halaman_serah_terima", "serah_belum_di_rak", o=id_order, x=order["status_order"])

    tercatat = conn.execute(
        "SELECT COUNT(*) FROM item_pakaian WHERE id_order = ?", (id_order,)
    ).fetchone()[0]
    selisih = diverifikasi != tercatat
    if selisih and not catatan:
        conn.close()
        return kembali("serah_terima.halaman_serah_terima", "serah_selisih_catatan", o=id_order)

    sekarang = datetime.now()
    conn.execute(
        "INSERT INTO serah_terima VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            buat_id(conn, "serah_terima", "id_serah", "SRH"),
            id_order,
            sekarang.strftime("%Y-%m-%d %H:%M"),
            tercatat,
            diverifikasi,
            penerima,
            catatan,
        ),
    )
    conn.execute(
        "UPDATE penempatan_rak SET tanggal_pengambilan = ? WHERE id_order = ? AND tanggal_pengambilan IS NULL",
        (sekarang.date().isoformat(), id_order),
    )
    conn.execute("UPDATE pesanan SET status_order = ? WHERE id_order = ?", (S_SELESAI, id_order))
    conn.commit()
    conn.close()
    return kembali("serah_terima.halaman_serah_terima", "serah_selisih" if selisih else "serah_ok", o=id_order)
