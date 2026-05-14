from datetime import datetime
import csv
import io
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from .database import get_db
from .decorators import admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    db = get_db()
    stats = db.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM users WHERE role = 'student') AS total_students,
            (SELECT COUNT(*) FROM sports) AS total_sports,
            (SELECT COUNT(*) FROM registrations) AS total_registrations,
            (SELECT COUNT(*) FROM registrations WHERE payment_status = 'pending') AS pending,
            (SELECT COALESCE(SUM(s.fee), 0) FROM registrations r
             JOIN sports s ON s.id = r.sport_id
             WHERE r.payment_status = 'approved') AS revenue
        """
    ).fetchone()
    recent = db.execute(
        """
        SELECT r.registered_at, r.payment_status, u.name AS student_name, s.name AS sport_name
        FROM registrations r
        JOIN users u ON u.id = r.user_id
        JOIN sports s ON s.id = r.sport_id
        ORDER BY r.registered_at DESC
        LIMIT 10
        """,
    ).fetchall()
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


@admin_bp.route("/sports")
@admin_required
def sports_list():
    db = get_db()
    sports = db.execute("SELECT * FROM sports ORDER BY name").fetchall()
    return render_template("admin/sports_list.html", sports=sports)


@admin_bp.route("/sports/add", methods=["GET", "POST"])
@admin_required
def add_sport():
    if request.method == "POST":
        return _save_sport()
    return render_template("admin/sport_form.html", sport=None)


@admin_bp.route("/sports/edit/<int:sport_id>", methods=["GET", "POST"])
@admin_required
def edit_sport(sport_id):
    db = get_db()
    sport = db.execute("SELECT * FROM sports WHERE id = ?", (sport_id,)).fetchone()
    if not sport:
        flash("Sport not found.", "danger")
        return redirect(url_for("admin.sports_list"))
    if request.method == "POST":
        return _save_sport(sport_id)
    return render_template("admin/sport_form.html", sport=sport)


@admin_bp.route("/sports/delete/<int:sport_id>", methods=["POST"])
@admin_required
def delete_sport(sport_id):
    db = get_db()
    has_regs = db.execute(
        "SELECT 1 FROM registrations WHERE sport_id = ? LIMIT 1", (sport_id,)
    ).fetchone()
    if has_regs:
        flash("Cannot delete sport with active registrations.", "warning")
        return redirect(url_for("admin.sports_list"))

    db.execute("DELETE FROM sports WHERE id = ?", (sport_id,))
    db.commit()
    flash("Sport deleted.", "success")
    return redirect(url_for("admin.sports_list"))


@admin_bp.route("/sports/toggle/<int:sport_id>", methods=["POST"])
@admin_required
def toggle_sport(sport_id):
    db = get_db()
    sport = db.execute("SELECT is_active FROM sports WHERE id = ?", (sport_id,)).fetchone()
    if not sport:
        flash("Sport not found.", "danger")
        return redirect(url_for("admin.sports_list"))

    new_status = 0 if sport["is_active"] else 1
    db.execute("UPDATE sports SET is_active = ? WHERE id = ?", (new_status, sport_id))
    db.commit()
    flash("Sport status updated.", "success")
    return redirect(url_for("admin.sports_list"))


@admin_bp.route("/registrations")
@admin_required
def registrations():
    db = get_db()
    status = request.args.get("payment_status", "").strip()
    sport_id = request.args.get("sport_id", "").strip()
    page = request.args.get("page", "1").strip()
    try:
        page = int(page)
    except ValueError:
        page = 1
    per_page = 1

    select_query = [
        "SELECT r.id, r.payment_status, r.payment_ref, r.registered_at,",
        "u.name AS student_name, u.email, s.name AS sport_name, s.fee,",
        "s.venue, s.event_date",
    ]
    from_query = [
        "FROM registrations r",
        "JOIN users u ON u.id = r.user_id",
        "JOIN sports s ON s.id = r.sport_id",
        "WHERE 1 = 1",
    ]
    params = []
    if status:
        from_query.append("AND r.payment_status = ?")
        params.append(status)
    if sport_id:
        from_query.append("AND r.sport_id = ?")
        params.append(sport_id)

    count_query = ["SELECT COUNT(*)"] + from_query
    total = db.execute(" ".join(count_query), params).fetchone()[0]
    total_pages = max(1, (total + per_page - 1) // per_page)
    if page < 1:
        page = 1
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page

    list_query = select_query + from_query + [
        "ORDER BY r.registered_at DESC",
        "LIMIT ? OFFSET ?",
    ]
    list_params = params + [per_page, offset]

    registrations = db.execute(" ".join(list_query), list_params).fetchall()
    sports = db.execute("SELECT id, name FROM sports ORDER BY name").fetchall()
    return render_template(
        "admin/registrations.html",
        registrations=registrations,
        sports=sports,
        selected_status=status,
        selected_sport=sport_id,
        page=page,
        total_pages=total_pages,
    )


@admin_bp.route("/registrations/export")
@admin_required
def export_registrations_csv():
    db = get_db()
    status = request.args.get("payment_status", "").strip()
    sport_id = request.args.get("sport_id", "").strip()

    query = [
        "SELECT r.id, r.payment_status, r.payment_ref, r.registered_at,",
        "u.name AS student_name, u.email, s.name AS sport_name, s.fee,",
        "s.venue, s.event_date",
        "FROM registrations r",
        "JOIN users u ON u.id = r.user_id",
        "JOIN sports s ON s.id = r.sport_id",
        "WHERE 1 = 1",
    ]
    params = []
    if status:
        query.append("AND r.payment_status = ?")
        params.append(status)
    if sport_id:
        query.append("AND r.sport_id = ?")
        params.append(sport_id)
    query.append("ORDER BY r.registered_at DESC")

    rows = db.execute(" ".join(query), params).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student Name",
            "Email",
            "Sport",
            "Fee",
            "Venue",
            "Event Date",
            "Transaction ID",
            "Status",
            "Registered At",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row["student_name"],
                row["email"],
                row["sport_name"],
                row["fee"],
                row["venue"],
                row["event_date"],
                row["payment_ref"] or "",
                row["payment_status"],
                row["registered_at"],
            ]
        )

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=registrations.csv"
    return response


@admin_bp.route("/payment/<int:registration_id>", methods=["POST"])
@admin_required
def update_payment(registration_id):
    status = request.form.get("status", "").strip().lower()
    if status not in {"approved", "rejected"}:
        flash("Invalid status.", "danger")
        return redirect(url_for("admin.registrations"))

    db = get_db()
    db.execute(
        "UPDATE registrations SET payment_status = ? WHERE id = ?",
        (status, registration_id),
    )
    db.commit()
    flash(f"Payment {status}.", "success")
    return redirect(url_for("admin.registrations"))


def _save_sport(sport_id=None):
    db = get_db()
    name = request.form.get("name", "").strip()
    fee = request.form.get("fee", "0").strip()
    max_players = request.form.get("max_players", "0").strip()
    venue = request.form.get("venue", "").strip()
    event_date = request.form.get("event_date", "").strip()
    description = request.form.get("description", "").strip()
    rules = request.form.get("rules", "").strip()
    is_active = 1 if request.form.get("is_active") == "on" else 0

    if not name:
        flash("Name is required.", "warning")
        return redirect(request.url)
    try:
        fee_value = float(fee)
        max_players_value = int(max_players)
    except ValueError:
        flash("Fee and max players must be valid numbers.", "warning")
        return redirect(request.url)
    if fee_value < 0 or max_players_value <= 0:
        flash("Fee must be >= 0 and max players must be > 0.", "warning")
        return redirect(request.url)

    if sport_id is None:
        now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        db.execute(
            """
            INSERT INTO sports
                (name, description, rules, fee, max_players, venue, event_date, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                description,
                rules,
                fee_value,
                max_players_value,
                venue,
                event_date,
                is_active,
                now,
            ),
        )
        db.commit()
        flash("Sport added.", "success")
        return redirect(url_for("admin.sports_list"))

    db.execute(
        """
        UPDATE sports
        SET name = ?, description = ?, rules = ?, fee = ?, max_players = ?,
            venue = ?, event_date = ?, is_active = ?
        WHERE id = ?
        """,
        (
            name,
            description,
            rules,
            fee_value,
            max_players_value,
            venue,
            event_date,
            is_active,
            sport_id,
        ),
    )
    db.commit()
    flash("Sport updated.", "success")
    return redirect(url_for("admin.sports_list"))
