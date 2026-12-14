"""Pencarian dan ringkasan data pelanggan."""
from ..utils import normalisasi_hp
def cari_pelanggan(conn, hp):
    """Pelanggan dengan nomor HP yang sama (apa pun format penulisannya), atau None."""
    target = normalisasi_hp(hp)
    if len(target) < 9:
        return None
    for row in conn.execute("SELECT * FROM pelanggan"):
        if normalisasi_hp(row["no_hp"]) == target:
            return row
    return None


def ringkas_pelanggan(conn, id_pelanggan):
    """Data pelanggan + riwayat singkat (jumlah cuci, terakhir cuci, 3 order terakhir)."""
    pel = conn.execute("SELECT * FROM pelanggan WHERE id_pelanggan = ?", (id_pelanggan,)).fetchone()
    if not pel:
        return None
    data = dict(pel)
    data["jumlah_order"] = conn.execute(
        "SELECT COUNT(*) FROM pesanan WHERE id_pelanggan = ?", (id_pelanggan,)
    ).fetchone()[0]
    data["terakhir"] = conn.execute(
        "SELECT MAX(tanggal_masuk) FROM pesanan WHERE id_pelanggan = ?", (id_pelanggan,)
    ).fetchone()[0]
    data["riwayat"] = conn.execute(
        """SELECT p.id_order, p.tanggal_masuk, p.status_order,
                  (SELECT COUNT(*) FROM item_pakaian i WHERE i.id_order = p.id_order) AS jumlah_item
           FROM pesanan p WHERE p.id_pelanggan = ?
           ORDER BY p.tanggal_masuk DESC, p.id_order DESC LIMIT 3""",
        (id_pelanggan,),
    ).fetchall()
    return data
