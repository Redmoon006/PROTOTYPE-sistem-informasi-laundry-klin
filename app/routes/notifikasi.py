"""Notifikasi pengambilan: tandai siap diambil dan kirim lewat WhatsApp."""
from datetime import datetime

from flask import Blueprint, current_app, redirect, render_template

from ..constants import S_DI_RAK, S_SIAP
from ..db import buat_id, get_db
from ..utils import kembali, wa_link

bp = Blueprint("notifikasi", __name__)


@bp.route("/tandai_siap/<id_order>", methods=["POST"])
def tandai_siap(id_order):
    """Petugas menandai order siap diambil -> sistem menyiapkan notifikasi untuk pelanggan."""
    conn = get_db()
    row = conn.execute(
        """SELECT p.status_order, pel.nama,
                  (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
           FROM pesanan p LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           WHERE p.id_order = ?""",
        (id_order,),
    ).fetchone()
    rak = conn.execute(
        """SELECT r.kode_rak FROM penempatan_rak pr JOIN rak r ON r.id_rak = pr.id_rak
           WHERE pr.id_order = ? AND pr.tanggal_pengambilan IS NULL""",
        (id_order,),
    ).fetchone()
    if not row or row["status_order"] != S_DI_RAK or not rak:
        conn.close()
        return kembali("rak.halaman_rak", "siap_tidak_valid", o=id_order)

    pesan = (
        "Halo %s, cucian Anda dengan ID order %s (%d item) sudah selesai dan siap diambil di %s. "
        "Lokasi rak: %s. Terima kasih."
        % (row["nama"] or "Pelanggan", id_order, row["jumlah_item"], current_app.config["OUTLET_NAME"], rak["kode_rak"])
    )
    conn.execute(
        "INSERT INTO notifikasi VALUES (?, ?, ?, ?, ?, ?, NULL)",
        (
            buat_id(conn, "notifikasi", "id_notifikasi", "NTF"), id_order, "Siap Diambil",
            pesan, "Menunggu dikirim", datetime.now().strftime("%Y-%m-%d %H:%M"),
        ),
    )
    conn.execute("UPDATE pesanan SET status_order = ? WHERE id_order = ?", (S_SIAP, id_order))
    conn.commit()
    conn.close()
    return kembali("notifikasi.halaman_notifikasi", "siap_ok", o=id_order)


@bp.route("/notifikasi")
def halaman_notifikasi():
    conn = get_db()
    rows = conn.execute(
        """SELECT n.*, pel.nama, pel.no_hp
           FROM notifikasi n
           JOIN pesanan p ON p.id_order = n.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           ORDER BY (n.status_kirim = 'Terkirim'), n.waktu_dibuat DESC, n.id_notifikasi DESC"""
    ).fetchall()
    conn.close()
    daftar = []
    for r in rows:
        d = dict(r)
        d["link"] = wa_link(d["no_hp"], d["pesan"]) if d["no_hp"] else None
        daftar.append(d)
    return render_template(
        "notifikasi.html", active="notifikasi",
        menunggu=[d for d in daftar if d["status_kirim"] != "Terkirim"],
        terkirim=[d for d in daftar if d["status_kirim"] == "Terkirim"],
    )


@bp.route("/kirim_notifikasi/<id_notifikasi>", methods=["POST"])
def kirim_notifikasi(id_notifikasi):
    """Tandai terkirim lalu buka WhatsApp dengan pesan yang sudah terisi."""
    conn = get_db()
    row = conn.execute(
        """SELECT n.*, pel.no_hp FROM notifikasi n
           JOIN pesanan p ON p.id_order = n.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           WHERE n.id_notifikasi = ?""",
        (id_notifikasi,),
    ).fetchone()
    if not row:
        conn.close()
        return kembali("notifikasi.halaman_notifikasi", "notif_tidak_ada")
    link = wa_link(row["no_hp"], row["pesan"]) if row["no_hp"] else None
    if link and row["status_kirim"] != "Terkirim":
        conn.execute(
            "UPDATE notifikasi SET status_kirim = 'Terkirim', waktu_kirim = ? WHERE id_notifikasi = ?",
            (datetime.now().strftime("%Y-%m-%d %H:%M"), id_notifikasi),
        )
        conn.commit()
    conn.close()
    return redirect(link) if link else kembali("notifikasi.halaman_notifikasi")
