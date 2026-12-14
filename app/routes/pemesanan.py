"""Pemesanan: pelanggan -> pesanan -> item pakaian, serta cetak label barcode."""
import os
import shutil
from datetime import date, timedelta

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from ..constants import JENIS_PAKAIAN, KONDISI_AWAL, LAYANAN, S_BARU, S_ITEM_BISA_DIUBAH, S_MANUAL
from ..db import buat_id, get_db
from ..services.pelanggan import cari_pelanggan, ringkas_pelanggan
from ..utils import hapus_file_foto, ke_item, ke_pelanggan, ke_pesanan, kembali, kenali_gambar, normalisasi_hp, tanggal_valid

bp = Blueprint("pemesanan", __name__)


@bp.route("/pemesanan")
def halaman_pemesanan():
    """Halaman gabungan: cari pelanggan (HP) -> buat pesanan -> catat item. Plus daftar pesanan & pelanggan."""
    tab = request.args.get("tab", "baru")
    if tab not in ("baru", "pesanan", "pelanggan"):
        tab = "baru"
    hp = request.args.get("hp", "").strip()
    id_order = request.args.get("order", "").strip()
    id_pelanggan = request.args.get("pelanggan", "").strip()

    conn = get_db()
    order = items = None
    if id_order:
        order = conn.execute(
            """SELECT p.*, pel.nama, pel.no_hp FROM pesanan p
               LEFT JOIN pelanggan pel ON p.id_pelanggan = pel.id_pelanggan
               WHERE p.id_order = ?""",
            (id_order,),
        ).fetchone()
        if order:
            id_pelanggan = order["id_pelanggan"]
            items = conn.execute(
                "SELECT * FROM item_pakaian WHERE id_order = ? ORDER BY id_item", (id_order,)
            ).fetchall()
    pelanggan = ringkas_pelanggan(conn, id_pelanggan) if id_pelanggan else None

    hasil = None  # hasil pencarian nomor HP
    if hp and not pelanggan:
        ketemu = cari_pelanggan(conn, hp)
        hasil = {
            "hp": hp,
            "valid": len(normalisasi_hp(hp)) >= 9,
            "pelanggan": ringkas_pelanggan(conn, ketemu["id_pelanggan"]) if ketemu else None,
        }

    daftar_pesanan = daftar_pelanggan = None
    if tab == "pesanan":
        daftar_pesanan = conn.execute("""
            SELECT p.*, pel.nama, pel.no_hp,
                   (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
            FROM pesanan p
            LEFT JOIN pelanggan pel ON p.id_pelanggan = pel.id_pelanggan
            ORDER BY p.tanggal_masuk DESC, p.id_order DESC
        """).fetchall()
    elif tab == "pelanggan":
        daftar_pelanggan = conn.execute("""
            SELECT pel.*,
                   (SELECT COUNT(*) FROM pesanan p WHERE p.id_pelanggan = pel.id_pelanggan) AS jumlah_order
            FROM pelanggan pel ORDER BY pel.id_pelanggan
        """).fetchall()
    n_pesanan = conn.execute("SELECT COUNT(*) FROM pesanan").fetchone()[0]
    n_pelanggan = conn.execute("SELECT COUNT(*) FROM pelanggan").fetchone()[0]
    conn.close()

    return render_template(
        "pemesanan.html",
        active="pemesanan", tab=tab, hp=hp,
        hasil=hasil, pelanggan=pelanggan, order=order, items=items,
        daftar_pesanan=daftar_pesanan, daftar_pelanggan=daftar_pelanggan,
        n_pesanan=n_pesanan, n_pelanggan=n_pelanggan,
        selesai_default=(date.today() + timedelta(days=2)).isoformat(),
    )


# Alamat lama tetap berfungsi (bookmark / tautan lama)
@bp.route("/pelanggan")
def halaman_pelanggan():
    return ke_pelanggan()


@bp.route("/pesanan")
def halaman_pesanan():
    return ke_pesanan()


@bp.route("/item")
def halaman_item():
    return redirect(url_for("pemesanan.halaman_pemesanan", order=request.args.get("order") or None))


@bp.route("/tambah_pesanan", methods=["POST"])
def tambah_pesanan():
    id_pelanggan = request.form.get("id_pelanggan", "")
    masuk = tanggal_valid(request.form.get("tanggal_masuk"))
    selesai = tanggal_valid(request.form.get("tanggal_selesai"))
    if not masuk or not selesai or selesai < masuk:
        return kembali("pemesanan.halaman_pemesanan", "tanggal_salah", pelanggan=id_pelanggan)

    layanan = request.form.get("layanan", "")
    if layanan not in LAYANAN:
        return kembali("pemesanan.halaman_pemesanan", "layanan_salah", pelanggan=id_pelanggan)

    conn = get_db()
    ada = conn.execute(
        "SELECT 1 FROM pelanggan WHERE id_pelanggan = ?", (id_pelanggan,)
    ).fetchone()
    if not ada:
        conn.close()
        return kembali("pemesanan.halaman_pemesanan", "pelanggan_tidak_ada")

    # ID order: ORD-<tanggal masuk>-<nomor urut hari itu>, mis. ORD-20261213-001
    id_order = buat_id(conn, "pesanan", "id_order", "ORD-" + masuk.strftime("%Y%m%d"))
    conn.execute(
        """INSERT INTO pesanan
           (id_order, id_pelanggan, tanggal_masuk, tanggal_selesai, status_order, layanan)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (id_order, id_pelanggan, masuk.isoformat(), selesai.isoformat(), S_BARU, layanan),
    )
    conn.commit()
    conn.close()
    return kembali("pemesanan.halaman_pemesanan", "order_ok", pelanggan=id_pelanggan, order=id_order, o=id_order)


@bp.route("/ubah_status/<id_order>", methods=["POST"])
def ubah_status(id_order):
    """Tahap pengerjaan: Diterima -> Diproses -> Menunggu Pemeriksaan.
    Tahap berikutnya diatur lewat Pemeriksaan, Rak, tombol Siap Diambil, dan Serah Terima."""
    status = request.form.get("status_order")
    if status in S_MANUAL:
        conn = get_db()
        conn.execute(
            "UPDATE pesanan SET status_order = ? WHERE id_order = ? AND status_order IN (?, ?, ?)",
            (status, id_order) + S_MANUAL,
        )
        conn.commit()
        conn.close()
    if request.form.get("dari") == "order":
        return ke_item(None, id_order)
    return ke_pesanan()


def _hapus_order(conn, id_order=None):
    """Hapus order beserta item (dan fotonya), pemeriksaan, notifikasi, penempatan rak, dan serah terima."""
    where, params = ("WHERE id_order = ?", (id_order,)) if id_order else ("", ())
    for (foto,) in conn.execute(f"SELECT foto FROM item_pakaian {where}", params):
        hapus_file_foto(foto)
    conn.execute(
        f"DELETE FROM pemeriksaan_item WHERE id_qc IN (SELECT id_qc FROM pemeriksaan {where})", params
    )
    for tabel in (
        "item_pakaian", "pemeriksaan", "notifikasi", "penempatan_rak", "serah_terima", "pesanan",
    ):
        conn.execute(f"DELETE FROM {tabel} {where}", params)


@bp.route("/hapus_pesanan/<id_order>", methods=["POST"])
def hapus_pesanan(id_order):
    conn = get_db()
    _hapus_order(conn, id_order)
    conn.commit()
    conn.close()
    return ke_pesanan()


@bp.route("/hapus_semua_pesanan", methods=["POST"])
def hapus_semua_pesanan():
    conn = get_db()
    _hapus_order(conn)
    conn.commit()
    conn.close()
    return ke_pesanan()


# ----------------------------------------------------------------------
# ITEM PAKAIAN (dicatat pada halaman Pemesanan)
# ----------------------------------------------------------------------
@bp.route("/tambah_item", methods=["POST"])
def tambah_item():
    id_order = request.form.get("id_order", "")
    jenis = request.form.get("jenis", "")
    warna = request.form.get("warna", "").strip()
    kondisi = request.form.get("kondisi_awal", "")
    catatan = request.form.get("catatan", "").strip()
    try:
        jumlah = int(request.form.get("jumlah") or 1)
    except ValueError:
        jumlah = 0

    if jenis not in JENIS_PAKAIAN or kondisi not in KONDISI_AWAL or not 1 <= jumlah <= 50:
        return ke_item("item_input_salah", id_order)

    foto = request.files.get("foto")
    data = foto.read() if foto else b""
    ekstensi = kenali_gambar(data) if data else None
    if not ekstensi:
        return ke_item("foto_salah", id_order)

    conn = get_db()
    order = conn.execute(
        "SELECT status_order FROM pesanan WHERE id_order = ?", (id_order,)
    ).fetchone()
    if not order or order["status_order"] not in S_ITEM_BISA_DIUBAH:
        conn.close()
        return ke_item("item_terkunci", id_order, o=id_order)

    pertama = None
    for _ in range(jumlah):
        # Kode item: <ID order>-<nomor urut item>, mis. ORD-20261213-001-01
        id_item = buat_id(conn, "item_pakaian", "id_item", id_order, lebar=2)
        nama_foto = id_item + ekstensi
        path = os.path.join(current_app.config["UPLOAD_DIR"], nama_foto)
        if pertama is None:
            with open(path, "wb") as f:
                f.write(data)
            pertama = path
        else:
            shutil.copyfile(pertama, path)
        conn.execute(
            "INSERT INTO item_pakaian VALUES (?, ?, ?, ?, ?, ?, ?)",
            (id_item, id_order, jenis, warna, kondisi, catatan, nama_foto),
        )
    conn.commit()
    conn.close()
    return ke_item("item_ok", id_order, o=id_order, n=jumlah)


@bp.route("/hapus_item/<id_item>", methods=["POST"])
def hapus_item(id_item):
    conn = get_db()
    row = conn.execute(
        """SELECT i.foto, i.id_order, p.status_order FROM item_pakaian i
           JOIN pesanan p ON p.id_order = i.id_order WHERE i.id_item = ?""",
        (id_item,),
    ).fetchone()
    if row and row["status_order"] not in S_ITEM_BISA_DIUBAH:
        conn.close()
        return ke_item("item_terkunci", row["id_order"], o=row["id_order"])
    if row:
        hapus_file_foto(row["foto"])
        conn.execute("DELETE FROM pemeriksaan_item WHERE id_item = ?", (id_item,))
        conn.execute("DELETE FROM item_pakaian WHERE id_item = ?", (id_item,))
        conn.commit()
    conn.close()
    return ke_item(None, row["id_order"]) if row else ke_pesanan()


@bp.route("/label/<kode>")
def halaman_label(kode):
    """Halaman cetak label barcode (60x70 mm). `kode` = ID order (semua item) atau kode satu item."""
    conn = get_db()
    items = conn.execute(
        """SELECT i.*, pel.nama, p.tanggal_masuk
           FROM item_pakaian i
           JOIN pesanan p ON p.id_order = i.id_order
           LEFT JOIN pelanggan pel ON p.id_pelanggan = pel.id_pelanggan
           WHERE i.id_order = ? OR i.id_item = ?
           ORDER BY i.id_item""",
        (kode, kode),
    ).fetchall()
    conn.close()
    return render_template("label.html", items=items, kode=kode)
