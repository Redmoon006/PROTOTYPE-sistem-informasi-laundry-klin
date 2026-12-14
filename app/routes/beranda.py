"""Beranda: ringkasan status pesanan dan hal yang perlu perhatian."""
from datetime import date, timedelta

from flask import Blueprint, render_template

from ..constants import S_BARU, S_MENUNGGU_QC, S_PROSES_SEMUA, S_SELESAI, S_SIAP
from ..db import get_db
from ..services.laporan import data_laporan

bp = Blueprint("beranda", __name__)


def _persen(sekarang, kemarin):
    """Perubahan dalam persen dibanding kemarin; None jika kemarin = 0."""
    if not kemarin:
        return None
    return round((sekarang - kemarin) / kemarin * 100)


@bp.route("/")
def index():
    conn = get_db()
    hari_ini = date.today().isoformat()
    kemarin = (date.today() - timedelta(days=1)).isoformat()

    def hitung(where, params=()):
        return conn.execute(f"SELECT COUNT(*) FROM pesanan WHERE {where}", params).fetchone()[0]

    jumlah = {
        "baru": hitung("status_order = ?", (S_BARU,)),
        "proses": hitung("status_order IN (?, ?, ?, ?)", S_PROSES_SEMUA),
        "siap": hitung("status_order = ?", (S_SIAP,)),
        "selesai": hitung("status_order = ?", (S_SELESAI,)),
    }
    aktif = hitung("status_order != ?", (S_SELESAI,))

    def item_masuk(tgl):
        return conn.execute(
            """SELECT COUNT(*) FROM item_pakaian i
               JOIN pesanan p ON p.id_order = i.id_order
               WHERE p.tanggal_masuk = ?""",
            (tgl,),
        ).fetchone()[0]

    order_hari_ini, order_kemarin = hitung("tanggal_masuk = ?", (hari_ini,)), hitung("tanggal_masuk = ?", (kemarin,))
    item_hari_ini, item_kemarin = item_masuk(hari_ini), item_masuk(kemarin)

    terbaru = conn.execute("""
        SELECT p.*, pel.nama,
               (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
        FROM pesanan p
        LEFT JOIN pelanggan pel ON p.id_pelanggan = pel.id_pelanggan
        ORDER BY p.tanggal_masuk DESC, p.id_order DESC
        LIMIT 5
    """).fetchall()

    laporan = data_laporan(conn)
    perhatian = {
        "bermasalah": len(laporan["item_bermasalah"]),
        "lama": sum(1 for r in laporan["lama_simpan"] if r["lama"]),
        "penuh": sum(1 for r in laporan["rak_status"] if r["penuh"]),
        "selisih": sum(1 for r in laporan["riwayat"] if r["selisih"]),
        "qc": hitung("status_order = ?", (S_MENUNGGU_QC,)),
        "tidak_lolos": sum(1 for r in laporan["riwayat_qc"] if r["hasil"] != "Lolos"),
        "notif": conn.execute(
            "SELECT COUNT(*) FROM notifikasi WHERE status_kirim != 'Terkirim'"
        ).fetchone()[0],
    }
    conn.close()

    return render_template(
        "dashboard.html",
        jumlah=jumlah,
        aktif=aktif,
        order_hari_ini=order_hari_ini,
        order_persen=_persen(order_hari_ini, order_kemarin),
        item_hari_ini=item_hari_ini,
        item_persen=_persen(item_hari_ini, item_kemarin),
        terbaru=terbaru,
        perhatian=perhatian,
        active="beranda",
    )
