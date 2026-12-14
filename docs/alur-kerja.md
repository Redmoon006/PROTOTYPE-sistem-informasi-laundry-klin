# Alur kerja

## 1. Pemesanan
1. Petugas memasukkan **nomor HP**. Format `0812...`, `+62812...`, dan `62812...` dianggap sama.
   - Sudah pernah cuci: data dan riwayat tampil, lanjut membuat pesanan.
   - Belum pernah: petugas mengisi data pelanggan (ID `PLG-NNN` otomatis).
2. Membuat pesanan dan memilih layanan (Cuci Komplit, Cuci Kering, Setrika Saja, Express Kilat).
   ID order dibuat otomatis, misalnya `ORD-20261214-001`.
3. Mencatat setiap pakaian: jenis, warna, kondisi awal, dan **foto wajib**. Item mendapat kode
   `ORD-20261214-001-01` dan label barcode 60 x 70 mm.

## 2. Proses pencucian
Status diubah di Daftar Pesanan: `Diterima` -> `Diproses` -> `Menunggu Pemeriksaan`.
Item hanya bisa ditambah atau dihapus selama status `Diterima` atau `Diproses`.

## 3. Pemeriksaan kualitas
Petugas membandingkan setiap item dengan foto dan kondisi awal, lalu memilih
*Sesuai data awal*, *Kondisi berubah*, atau *Tidak ditemukan*.

- Semua sesuai: status `Lolos Pemeriksaan`.
- Ada yang tidak sesuai: catatan wajib diisi, status kembali ke `Diproses`.

Item dihitung **bermasalah** di Laporan selama order belum lolos pemeriksaan. Setelah lolos
(misalnya noda sudah hilang), item keluar dari daftar. Riwayat tetap tersimpan.

## 4. Penyimpanan di rak
Hanya order yang lolos pemeriksaan yang bisa ditempatkan ke rak. Kapasitas rak dihitung dari
penempatan yang masih aktif. Status menjadi `Disimpan di Rak`.

## 5. Notifikasi pengambilan
Tombol **Siap Diambil** di menu Rak mengubah status menjadi `Siap Diambil` dan membuat notifikasi
berisi ID order dan kode rak. Di menu Notifikasi, petugas menekan **Kirim via WhatsApp**.
Penempatan rak tidak bisa dibatalkan setelah order ditandai siap diambil.

## 6. Serah terima
Hanya order `Siap Diambil`. Petugas memindai ID order dan mencocokkan jumlah item. Jika berbeda,
catatan alasan wajib diisi dan serah terima ditandai **Selisih** di Laporan. Rak otomatis kosong.

## ID otomatis

| Data | Format |
|---|---|
| Pelanggan | `PLG-001` |
| Order | `ORD-YYYYMMDD-NNN` |
| Item | `ORD-YYYYMMDD-NNN-NN` |
| Rak | `RAK-01` |
| Pemeriksaan | `QC-001` |
| Notifikasi | `NTF-001` |
| Serah terima | `SRH-001` |
