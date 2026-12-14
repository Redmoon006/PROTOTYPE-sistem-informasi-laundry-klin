"""Pemakaian rak (kapasitas dihitung dari penempatan aktif)."""

def rak_dengan_pemakaian(conn):
    rows = conn.execute("""
        SELECT r.*,
               (SELECT COUNT(*) FROM penempatan_rak pr
                WHERE pr.id_rak = r.id_rak AND pr.tanggal_pengambilan IS NULL) AS terpakai
        FROM rak r ORDER BY r.kode_rak
    """).fetchall()
    hasil = []
    for r in rows:
        d = dict(r)
        d["penuh"] = d["terpakai"] >= d["kapasitas_rak"]
        d["persen"] = min(100, round(d["terpakai"] / d["kapasitas_rak"] * 100)) if d["kapasitas_rak"] else 100
        d["status"] = "Penuh" if d["penuh"] else ("Tersedia" if d["terpakai"] == 0 else "Terisi")
        hasil.append(d)
    return hasil
