"""Fungsi bantu umum: tanggal, pengalihan halaman, nomor HP, tautan WhatsApp, dan foto."""
import os
import re
from datetime import date
from urllib.parse import quote

from flask import current_app, redirect, url_for


def tanggal_valid(teks):
    try:
        return date.fromisoformat(teks)
    except (TypeError, ValueError):
        return None


def kembali(endpoint, kode=None, **params):
    if kode:
        params["pesan"] = kode
    return redirect(url_for(endpoint, **params))


def ke_pelanggan(kode=None, **params):
    return kembali("pemesanan.halaman_pemesanan", kode, tab="pelanggan", **params)


def ke_pesanan(kode=None, **params):
    return kembali("pemesanan.halaman_pemesanan", kode, tab="pesanan", **params)


def ke_item(kode, id_order, **params):
    """Kembali ke langkah pencatatan item untuk sebuah order."""
    return kembali("pemesanan.halaman_pemesanan", kode, order=id_order, **params)


def normalisasi_hp(teks):
    """Samakan format nomor: '0812-345', '+62 812 345', '62812345' -> '62812345'."""
    angka = re.sub(r"\D", "", teks or "")
    if angka.startswith("0"):
        angka = "62" + angka[1:]
    elif angka.startswith("8"):
        angka = "62" + angka
    return angka


def wa_link(no_hp, pesan):
    """Tautan WhatsApp dengan pesan terisi; None jika nomor tidak valid."""
    nomor = normalisasi_hp(no_hp)
    if len(nomor) < 9:
        return None
    return "https://wa.me/%s?text=%s" % (nomor, quote(pesan))


def kenali_gambar(data):
    """Ekstensi file berdasarkan isi (bukan nama file); None jika bukan gambar yang diizinkan."""
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def hapus_file_foto(nama):
    if nama:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_DIR"], os.path.basename(nama)))
        except OSError:
            pass

