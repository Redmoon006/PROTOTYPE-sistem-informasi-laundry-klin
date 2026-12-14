"""Sistem Informasi Laundry Klin - kontrol kualitas itemized dan manajemen rak penyimpanan."""
import os
import shutil
from datetime import date

from flask import Flask, request, url_for
from markupsafe import Markup

from .config import Config
from .constants import (
    HASIL_ITEM, JENIS_PAKAIAN, KONDISI_AWAL, LAYANAN, MENU, S_ITEM_BISA_DIUBAH, S_MANUAL,
)
from .db import init_db
from .messages import PESAN
from .services.barcode128 import code128_svg


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)

    _daftarkan_blueprint(app)
    _daftarkan_template(app)

    with app.app_context():
        _pindahkan_db_lama()
        init_db()
    return app


def _daftarkan_blueprint(app):
    from .routes import beranda, laporan, notifikasi, pelanggan, pemeriksaan, pemesanan, rak, serah_terima

    for modul in (beranda, pelanggan, pemesanan, pemeriksaan, rak, notifikasi, serah_terima, laporan):
        app.register_blueprint(modul.bp)


def _daftarkan_template(app):
    @app.context_processor
    def inject_globals():
        kode = request.args.get("pesan")
        pesan = None
        if kode in PESAN:
            jenis, teks = PESAN[kode]
            o = request.args.get("o", "")
            pesan = {
                "jenis": jenis,
                "teks": teks.format(
                    o=o, n=request.args.get("n", ""), x=request.args.get("x", "")
                ),
                "link": url_for("pemesanan.halaman_label", kode=o) if kode == "item_ok" and o else None,
            }
        return {
            "outlet_name": app.config["OUTLET_NAME"],
            "menu": MENU,
            "today": date.today().isoformat(),
            "pesan": pesan,
            "batas_lama": app.config["BATAS_LAMA_SIMPAN_HARI"],
            "jenis_pakaian": JENIS_PAKAIAN,
            "kondisi_awal": KONDISI_AWAL,
            "layanan_list": LAYANAN,
            "status_manual": S_MANUAL,
            "status_item_bisa": S_ITEM_BISA_DIUBAH,
            "hasil_item": HASIL_ITEM,
        }

    @app.template_filter("status_class")
    def status_class(status):
        """Warna badge sesuai status order."""
        s = (status or "").lower()
        if "sudah diambil" in s or "lolos" in s:
            return "badge-selesai"
        if s == "siap diambil":
            return "badge-siap"
        if "menunggu pemeriksaan" in s:
            return "badge-qc"
        if "diproses" in s or "disimpan" in s:
            return "badge-proses"
        return "badge-new"

    @app.template_filter("kondisi_class")
    def kondisi_class(kondisi):
        return "badge-selesai" if kondisi == "Baik" else "badge-bahaya"

    @app.template_filter("barcode")
    def barcode_filter(teks):
        return Markup(code128_svg(str(teks), tinggi=70, modul=2))


def _pindahkan_db_lama():
    """Database dari versi sebelumnya (laundry.db di folder proyek) dipindah ke instance/."""
    from .config import BASE_DIR

    lama = os.path.join(BASE_DIR, "laundry.db")
    from flask import current_app

    baru = current_app.config["DB_PATH"]
    if os.path.exists(lama) and not os.path.exists(baru) and os.path.abspath(lama) != os.path.abspath(baru):
        os.makedirs(os.path.dirname(baru), exist_ok=True)
        shutil.move(lama, baru)
