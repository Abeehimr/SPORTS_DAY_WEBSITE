import re
from datetime import datetime
from sqlite3 import IntegrityError
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from .database import get_db

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_RE = re.compile(r"^[0-9+\-\s]{7,20}$")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("student.dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([name, email, phone, password, confirm_password]):
            flash("All fields are required.", "warning")
            return render_template("auth/register.html")
        if not EMAIL_RE.match(email):
            flash("Enter a valid email address.", "warning")
            return render_template("auth/register.html")
        if not PHONE_RE.match(phone):
            flash("Enter a valid phone number.", "warning")
            return render_template("auth/register.html")
        if password != confirm_password:
            flash("Passwords do not match.", "warning")
            return render_template("auth/register.html")

        db = get_db()
        now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        try:
            db.execute(
                """
                INSERT INTO users (name, email, phone, password, role, created_at)
                VALUES (?, ?, ?, ?, 'student', ?)
                """,
                (name, email, phone, generate_password_hash(password), now),
            )
            db.commit()
        except IntegrityError:
            flash("Email already registered.", "danger")
            return render_template("auth/register.html")

        flash("Account created. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("student.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]
            if user["role"] == "admin":
                return redirect(url_for("admin.dashboard"))
            return redirect(url_for("student.dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("main.index"))
