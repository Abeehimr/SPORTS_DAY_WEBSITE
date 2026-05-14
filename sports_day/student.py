from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from .database import get_db
from .decorators import student_required

student_bp = Blueprint("student", __name__)


@student_bp.route("/dashboard")
@student_required
def dashboard():
    db = get_db()
    user_id = session["user_id"]
    stats = db.execute(
        """
        SELECT
            COUNT(*) AS total_registered,
            SUM(CASE WHEN payment_status = 'pending' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN payment_status = 'approved' THEN 1 ELSE 0 END) AS approved
        FROM registrations
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()
    registrations = db.execute(
        """
        SELECT r.id, r.payment_status, r.registered_at, s.name AS sport_name, s.fee
        FROM registrations r
        JOIN sports s ON s.id = r.sport_id
        WHERE r.user_id = ?
        ORDER BY r.registered_at DESC
        """,
        (user_id,),
    ).fetchall()
    return render_template("student/dashboard.html", stats=stats, registrations=registrations)


@student_bp.route("/sports")
@student_required
def sports_list():
    db = get_db()
    user_id = session["user_id"]
    query_text = request.args.get("q", "").strip()
    params = [user_id]
    filters = ""
    if query_text:
        filters = "AND (s.name LIKE ? OR s.venue LIKE ?)"
        like_value = f"%{query_text}%"
        params.extend([like_value, like_value])
    sports = db.execute(
        f"""
        SELECT s.*, 
               (s.max_players - COUNT(r.id)) AS slots_left,
               EXISTS(
                   SELECT 1 FROM registrations r2
                   WHERE r2.user_id = ? AND r2.sport_id = s.id
               ) AS is_registered
        FROM sports s
        LEFT JOIN registrations r ON r.sport_id = s.id
        WHERE s.is_active = 1
        {filters}
        GROUP BY s.id
        ORDER BY s.name
        """,
        params,
    ).fetchall()
    return render_template("student/sports_list.html", sports=sports, query_text=query_text)


@student_bp.route("/sports/<int:sport_id>", methods=["GET", "POST"])
@student_required
def sport_detail(sport_id):
    db = get_db()
    user_id = session["user_id"]
    sport = db.execute("SELECT * FROM sports WHERE id = ?", (sport_id,)).fetchone()
    if not sport or not sport["is_active"]:
        flash("Sport not available.", "warning")
        return redirect(url_for("student.sports_list"))

    existing = db.execute(
        "SELECT 1 FROM registrations WHERE user_id = ? AND sport_id = ?",
        (user_id, sport_id),
    ).fetchone()
    already_registered = existing is not None

    if request.method == "POST":
        if already_registered:
            flash("You are already registered for this sport.", "warning")
            return redirect(url_for("student.sport_detail", sport_id=sport_id))
        now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        try:
            db.execute(
                """
                INSERT INTO registrations (user_id, sport_id, payment_status, registered_at)
                VALUES (?, ?, 'pending', ?)
                """,
                (user_id, sport_id, now),
            )
            db.commit()
        except Exception:
            flash("Registration failed. Try again.", "danger")
            return redirect(url_for("student.sport_detail", sport_id=sport_id))

        registration_id = db.execute(
            "SELECT id FROM registrations WHERE user_id = ? AND sport_id = ?",
            (user_id, sport_id),
        ).fetchone()["id"]
        flash("Registration created. Please submit payment.", "success")
        return redirect(url_for("student.payment", registration_id=registration_id))

    return render_template(
        "student/sport_detail.html",
        sport=sport,
        already_registered=already_registered,
    )


@student_bp.route("/pay/<int:registration_id>", methods=["GET", "POST"])
@student_required
def payment(registration_id):
    db = get_db()
    user_id = session["user_id"]
    registration = db.execute(
        """
        SELECT r.id, r.payment_status, r.payment_ref, s.id AS sport_id,
               s.name AS sport_name, s.fee
        FROM registrations r
        JOIN sports s ON s.id = r.sport_id
        WHERE r.id = ? AND r.user_id = ?
        """,
        (registration_id, user_id),
    ).fetchone()
    if not registration:
        flash("Registration not found.", "danger")
        return redirect(url_for("student.dashboard"))

    accounts = db.execute(
        """
        SELECT account_name, account_number
        FROM sports_qr_accounts
        WHERE sport_id = ? AND is_active = 1
        ORDER BY id
        """,
        (registration["sport_id"],),
    ).fetchall()

    if request.method == "POST":
        payment_ref = request.form.get("payment_ref", "").strip()
        if not payment_ref:
            flash("Transaction ID is required.", "warning")
            return render_template("student/payment.html", registration=registration)

        db.execute(
            "UPDATE registrations SET payment_ref = ? WHERE id = ?",
            (payment_ref, registration_id),
        )
        db.commit()
        flash("Payment reference submitted. Awaiting admin approval.", "success")
        return redirect(url_for("student.dashboard"))

    return render_template(
        "student/payment.html",
        registration=registration,
        accounts=accounts,
    )


@student_bp.route("/my-registrations")
@student_required
def my_registrations():
    db = get_db()
    user_id = session["user_id"]
    registrations = db.execute(
        """
        SELECT r.id, r.payment_status, r.payment_ref, s.name AS sport_name, s.fee,
               s.venue, s.event_date
        FROM registrations r
        JOIN sports s ON s.id = r.sport_id
        WHERE r.user_id = ?
        ORDER BY r.registered_at DESC
        """,
        (user_id,),
    ).fetchall()
    return render_template("student/my_registrations.html", registrations=registrations)


@student_bp.route("/cancel/<int:registration_id>", methods=["POST"])
@student_required
def cancel_registration(registration_id):
    db = get_db()
    user_id = session["user_id"]
    reg = db.execute(
        "SELECT id, payment_status FROM registrations WHERE id = ? AND user_id = ?",
        (registration_id, user_id),
    ).fetchone()
    if not reg:
        flash("Registration not found.", "danger")
        return redirect(url_for("student.my_registrations"))
    if reg["payment_status"] != "pending":
        flash("Only pending registrations can be cancelled.", "warning")
        return redirect(url_for("student.my_registrations"))

    db.execute("DELETE FROM registrations WHERE id = ?", (registration_id,))
    db.commit()
    flash("Registration cancelled.", "success")
    return redirect(url_for("student.my_registrations"))
