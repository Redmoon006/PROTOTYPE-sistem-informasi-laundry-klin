"""Pemeriksaan kualitas setelah proses pencucian."""
from datetime import datetime

from flask import Blueprint, render_template, request

from ..constants import HASIL_ITEM, S_BARU, S_DIPROSES, S_LOLOS_QC, S_MENUNGGU_QC
from ..db import buat_id, get_db
from ..utils import kembali

bp = Blueprint("pemeriksaan", __name__)


@bp.route("/pemeriksaan")
def halaman_pemeriksaan():
    id_order = request.args.get("order", "").strip()
    conn = get_db()
    menunggu = conn.execute(
        """SELECT p.*, pel.nama,
                  (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
           FROM pesanan p LEFT JOIN pelanggan pel ON p.id_pelanggan = pel.id_pelanggan
           WHERE p.status_order = ?
           ORDER BY p.tanggal_masuk, p.id_order""",
        (S_MENUNGGU_QC,),
    ).fetchall()
    diproses = conn.execute(
        "SELECT COUNT(*) FROM pesanan WHERE status_order IN (?, ?)", (S_BARU, S_DIPROSES)
    ).fetchone()[0]

    order = items = None
    if id_order:
        order = next((o for o in menunggu if o["id_order"] == id_order), None)
        if not order:
            conn.close()
            return kembali("pemeriksaan.halaman_pemeriksaan", "qc_status", o=id_order)
        items = conn.execute(
            "SELECT * FROM item_pakaian WHERE id_order = ? ORDER BY id_item", (id_order,)
        ).fetchall()
    riwayat = conn.execute(
        """SELECT q.*, pel.nama
           FROM pemeriksaan q
           JOIN pesanan p ON p.id_order = q.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           ORDER BY q.waktu DESC, q.id_qc DESC"""
    ).fetchall()
    conn.close()
    return render_template(
        "pemeriksaan.html", active="pemeriksaan",
        menunggu=menunggu, diproses=diproses, order=order, items=items, riwayat=riwayat,
    )


@bp.route("/proses_pemeriksaan", methods=["POST"])
def proses_pemeriksaan():
    """Cocokkan jumlah dan kondisi tiap item dengan data awal."""
    id_order = request.form.get("id_order", "").strip()
    petugas = request.form.get("petugas", "").strip()
    catatan = request.form.get("catatan", "").strip()

    conn = get_db()
    order = conn.execute("SELECT status_order FROM pesanan WHERE id_order = ?", (id_order,)).fetchone()
    if not order or order["status_order"] != S_MENUNGGU_QC:
        conn.close()
        return kembali("pemeriksaan.halaman_pemeriksaan", "qc_status", o=id_order)
    items = conn.execute("SELECT id_item FROM item_pakaian WHERE id_order = ?", (id_order,)).fetchall()
    if not items:
        conn.close()
        return kembali("pemeriksaan.halaman_pemeriksaan", "qc_tanpa_item", o=id_order)

    hasil = {}
    for i in items:
        nilai = request.form.get("hasil_" + i["id_item"])
        if nilai not in HASIL_ITEM:
            conn.close()
            return kembali("pemeriksaan.halaman_pemeriksaan", "qc_input_salah", order=id_order)
        hasil[i["id_item"]] = nilai
    if not petugas:
        conn.close()
        return kembali("pemeriksaan.halaman_pemeriksaan", "qc_input_salah", order=id_order)

    lolos = all(v == "sesuai" for v in hasil.values())
    if not lolos and not catatan:
        conn.close()
        return kembali("pemeriksaan.halaman_pemeriksaan", "qc_catatan", order=id_order)

    id_qc = buat_id(conn, "pemeriksaan", "id_qc", "QC")
    conn.execute(
        "INSERT INTO pemeriksaan VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            id_qc, id_order, datetime.now().strftime("%Y-%m-%d %H:%M"),
            len(hasil), sum(1 for v in hasil.values() if v != "hilang"),
            "Lolos" if lolos else "Tidak Lolos", petugas, catatan,
        ),
    )
    conn.executemany(
        "INSERT INTO pemeriksaan_item VALUES (?, ?, ?)",
        [(id_qc, id_item, v) for id_item, v in hasil.items()],
    )
    # Lolos -> boleh disimpan di rak. Tidak lolos -> kembali diproses (perbaikan).
    conn.execute(
        "UPDATE pesanan SET status_order = ? WHERE id_order = ?",
        (S_LOLOS_QC if lolos else S_DIPROSES, id_order),
    )
    conn.commit()
    conn.close()
    return kembali("pemeriksaan.halaman_pemeriksaan", "qc_lolos" if lolos else "qc_gagal", o=id_order)
