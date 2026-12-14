"""Halaman laporan operasional."""
from flask import Blueprint, render_template

from ..db import get_db
from ..services.laporan import data_laporan

bp = Blueprint("laporan", __name__)


@bp.route("/laporan")
def halaman_laporan():
    conn = get_db()
    data = data_laporan(conn)
    conn.close()
    return render_template("laporan.html", active="laporan", **data)
