"""Konstanta domain: status order, layanan, daftar pilihan, dan menu navigasi."""

# Alur status order:
# Diterima -> Diproses -> Menunggu Pemeriksaan -> Lolos Pemeriksaan
#   -> Disimpan di Rak -> Siap Diambil (+ notifikasi) -> Sudah Diambil
S_BARU = "Diterima"
S_DIPROSES = "Diproses"
S_MENUNGGU_QC = "Menunggu Pemeriksaan"
S_LOLOS_QC = "Lolos Pemeriksaan"
S_DI_RAK = "Disimpan di Rak"
S_SIAP = "Siap Diambil"
S_SELESAI = "Sudah Diambil"
S_ITEM_BISA_DIUBAH = (S_BARU, S_DIPROSES)             # item masih boleh ditambah / dihapus
S_MANUAL = (S_BARU, S_DIPROSES, S_MENUNGGU_QC)        # diubah petugas lewat daftar pesanan
S_PROSES_SEMUA = (S_DIPROSES, S_MENUNGGU_QC, S_LOLOS_QC, S_DI_RAK)

LAYANAN = ["Cuci Komplit (Cuci + Setrika)", "Cuci Kering", "Setrika Saja", "Express Kilat"]
HASIL_ITEM = {
    "sesuai": "Sesuai data awal",
    "berubah": "Kondisi berubah",
    "hilang": "Tidak ditemukan",
}

JENIS_PAKAIAN = ["Baju", "Kemeja", "Celana", "Jaket", "Handuk", "Sprei", "Bed Cover", "Lainnya"]
KONDISI_AWAL = ["Baik", "Noda", "Sobek", "Luntur", "Kancing/Resleting rusak", "Lainnya"]

MENU = [
    ("beranda", "Beranda", "/"),
    ("pemesanan", "Pemesanan", "/pemesanan"),
    ("pemeriksaan", "Pemeriksaan", "/pemeriksaan"),
    ("rak", "Rak", "/rak"),
    ("notifikasi", "Notifikasi", "/notifikasi"),
    ("serah", "Serah Terima", "/serah_terima"),
    ("laporan", "Laporan", "/laporan"),
]
