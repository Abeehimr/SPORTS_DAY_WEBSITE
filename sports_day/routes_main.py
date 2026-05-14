from flask import Blueprint, render_template
from .database import get_db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    db = get_db()
    sports = db.execute("SELECT * FROM sports WHERE is_active = 1").fetchall()
    return render_template("index.html", sports=sports)
