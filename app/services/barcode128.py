"""Pembuat barcode Code 128 (SVG inline) tanpa pustaka tambahan.

Dipakai untuk label item pakaian: kode item (mis. ORD-20261213-001-01)
dicetak sebagai barcode agar bisa dipindai pemindai barcode / kamera ponsel.
Angka berurutan dipadatkan dengan Code Set C sehingga barcode lebih pendek.
"""
import re

# Pola batang (11 modul tiap simbol) untuk nilai 0..105
POLA = (
    "11011001100", "11001101100", "11001100110", "10010011000",
    "10010001100", "10001001100", "10011001000", "10011000100",
    "10001100100", "11001001000", "11001000100", "11000100100",
    "10110011100", "10011011100", "10011001110", "10111001100",
    "10011101100", "10011100110", "11001110010", "11001011100",
    "11001001110", "11011100100", "11001110100", "11101101110",
    "11101001100", "11100101100", "11100100110", "11101100100",
    "11100110100", "11100110010", "11011011000", "11011000110",
    "11000110110", "10100011000", "10001011000", "10001000110",
    "10110001000", "10001101000", "10001100010", "11010001000",
    "11000101000", "11000100010", "10110111000", "10110001110",
    "10001101110", "10111011000", "10111000110", "10001110110",
    "11101110110", "11010001110", "11000101110", "11011101000",
    "11011100010", "11011101110", "11101011000", "11101000110",
    "11100010110", "11101101000", "11101100010", "11100011010",
    "11101111010", "11001000010", "11110001010", "10100110000",
    "10100001100", "10010110000", "10010000110", "10000101100",
    "10000100110", "10110010000", "10110000100", "10011010000",
    "10011000010", "10000110100", "10000110010", "11000010010",
    "11001010000", "11110111010", "11000010100", "10001111010",
    "10100111100", "10010111100", "10010011110", "10111100100",
    "10011110100", "10011110010", "11110100100", "11110010100",
    "11110010010", "11011011110", "11011110110", "11110110110",
    "10101111000", "10100011110", "10001011110", "10111101000",
    "10111100010", "11110101000", "11110100010", "10111011110",
    "10111101110", "11101011110", "11110101110", "11010000100",
    "11010010000", "11010011100",
)
AKHIR = "1100011101011"  # stop + bar penutup (13 modul)
START_B, START_C = 104, 105
KE_C, KE_B = 99, 100


def _nilai(teks):
    """Ubah teks ASCII (32..126) menjadi daftar nilai simbol Code 128."""
    for ch in teks:
        if not 32 <= ord(ch) <= 126:
            raise ValueError("Karakter tidak didukung Code 128: %r" % ch)
    n = len(teks)
    # run angka yang layak dipadatkan: >=4 di awal/akhir, >=6 di tengah
    run = {}
    for m in re.finditer(r"\d+", teks):
        panjang = m.end() - m.start()
        tepi = m.start() == 0 or m.end() == n
        if panjang >= (4 if tepi else 6):
            run[m.start()] = panjang

    nilai, mode, i = [], None, 0
    if 0 in run and run[0] % 2 == 0:
        nilai.append(START_C)
        mode = "C"
    else:
        nilai.append(START_B)
        mode = "B"
    while i < n:
        if i in run:
            panjang = run[i]
            if panjang % 2 == 1:           # angka ganjil: satu digit di set B dulu
                if mode == "C":
                    nilai.append(KE_B)
                    mode = "B"
                nilai.append(ord(teks[i]) - 32)
                i += 1
                panjang -= 1
            if mode == "B":
                nilai.append(KE_C)
                mode = "C"
            for k in range(0, panjang, 2):
                nilai.append(int(teks[i + k : i + k + 2]))
            i += panjang
            continue
        if mode == "C":
            nilai.append(KE_B)
            mode = "B"
        nilai.append(ord(teks[i]) - 32)
        i += 1
    cek = (nilai[0] + sum(v * k for k, v in enumerate(nilai[1:], start=1))) % 103
    nilai.append(cek)
    return nilai


def bit_barcode(teks):
    """Barisan modul '1' (batang) dan '0' (spasi) untuk teks."""
    return "".join(POLA[v] for v in _nilai(teks)) + AKHIR


def code128_svg(teks, tinggi=60, modul=2, zona_tenang=10):
    """SVG barcode. Lebar mengikuti jumlah modul; `modul` = lebar 1 modul (px)."""
    bits = bit_barcode(teks)
    total = len(bits) + 2 * zona_tenang
    batang = []
    i = 0
    while i < len(bits):
        if bits[i] == "1":
            j = i
            while j < len(bits) and bits[j] == "1":
                j += 1
            batang.append(
                '<rect x="%d" y="0" width="%d" height="%d"/>' % (i + zona_tenang, j - i, tinggi)
            )
            i = j
        else:
            i += 1
    return (
        '<svg class="barcode" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
        'width="%d" height="%d" preserveAspectRatio="none" fill="#000" '
        'shape-rendering="crispEdges" role="img" aria-label="Barcode %s">%s</svg>'
        % (total, tinggi, total * modul, tinggi, teks, "".join(batang))
    )
