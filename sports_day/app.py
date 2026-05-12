# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash


app = Flask(__name__)
app.secret_key = 'your-super-secret-key-change-this'
# ---- Database connection ----
def get_db():
    db = sqlite3.connect('sports_day.db')
    db.row_factory = sqlite3.Row
    return db

# ---- Initialize DB ----
def init_db():
    db = get_db()
    db.executescript('''
    CREATE TABLE IF NOT EXISTS users ( ... );
    CREATE TABLE IF NOT EXISTS sports ( ... );
    CREATE TABLE IF NOT EXISTS registrations ( ... );
    ''')
    db.commit()

# ---- Home Route ----
@app.route('/')
def index():
    db = get_db()
    sports = db.execute('SELECT * FROM sports WHERE is_active = 1').fetchall()
    return render_template('index.html', sports=sports)


# ---- Login Route ----
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE email = ?',(email,)).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('auth/login.html')

if __name__ == '__main__':
    init_db()
    app.run(debug=True)