"""Perhitungan data laporan operasional (dipakai halaman Laporan dan Beranda)."""
from datetime import date

from flask import current_app

from ..constants import S_MANUAL
from ..utils import tanggal_valid
from .rak import rak_dengan_pemakaian


def data_laporan(conn):
    hari_ini = date.today()

    item_bermasalah = conn.execute(
        """SELECT * FROM (
               SELECT i.*, p.status_order, pel.nama,
                      (SELECT qi.hasil FROM pemeriksaan_item qi
                       WHERE qi.id_item = i.id_item ORDER BY qi.id_qc DESC LIMIT 1) AS hasil_qc
               FROM item_pakaian i
               JOIN pesanan p ON p.id_order = i.id_order
               LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
               WHERE p.status_order IN (?, ?, ?)
           )
           WHERE kondisi_awal != 'Baik' OR COALESCE(hasil_qc, 'sesuai') != 'sesuai'
           ORDER BY id_item DESC""",
        S_MANUAL,
    ).fetchall()

    lama_simpan = []
    for r in conn.execute(
        """SELECT pr.id_order, pr.tanggal_penempatan, rk.kode_rak, pel.nama,
                  (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = pr.id_order) AS jumlah_item
           FROM penempatan_rak pr
           JOIN rak rk ON rk.id_rak = pr.id_rak
           JOIN pesanan p ON p.id_order = pr.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           WHERE pr.tanggal_pengambilan IS NULL"""
    ):
        d = dict(r)
        tgl = tanggal_valid(d["tanggal_penempatan"])
        d["hari"] = (hari_ini - tgl).days if tgl else 0
        d["lama"] = d["hari"] >= current_app.config["BATAS_LAMA_SIMPAN_HARI"]
        lama_simpan.append(d)
    lama_simpan.sort(key=lambda d: -d["hari"])

    riwayat = []
    for r in conn.execute(
        """SELECT s.*, pel.nama,
                  (SELECT rk.kode_rak FROM penempatan_rak pr JOIN rak rk ON rk.id_rak = pr.id_rak
                   WHERE pr.id_order = s.id_order ORDER BY pr.id_penempatan DESC LIMIT 1) AS kode_rak
           FROM serah_terima s
           JOIN pesanan p ON p.id_order = s.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           ORDER BY s.tanggal_serah DESC, s.id_serah DESC"""
    ):
        d = dict(r)
        d["selisih"] = d["jumlah_tercatat"] != d["jumlah_diverifikasi"]
        riwayat.append(d)

    riwayat_qc = conn.execute(
        """SELECT q.*, pel.nama
           FROM pemeriksaan q
           JOIN pesanan p ON p.id_order = q.id_order
           LEFT JOIN pelanggan pel ON pel.id_pelanggan = p.id_pelanggan
           ORDER BY q.waktu DESC, q.id_qc DESC"""
    ).fetchall()

    return {
        "item_bermasalah": item_bermasalah,
        "lama_simpan": lama_simpan,
        "rak_status": rak_dengan_pemakaian(conn),
        "riwayat": riwayat,
        "riwayat_qc": riwayat_qc,
    }
