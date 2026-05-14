from flask import g
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash
import os
import dotenv
dotenv.load_dotenv()  # Load environment variables from .env file  

# ---- Database connection ----
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect('sports_day.db')
        g.db.row_factory = sqlite3.Row
    return g.db

# ---- Initialize DB ----
def init_db():
    db = get_db()
    db.executescript('''
    CREATE TABLE IF NOT EXISTS users ( 
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('admin', 'student')),
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS sports ( 
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        rules TEXT,
        fee REAL NOT NULL DEFAULT 0,
        max_players INTEGER DEFAULT 20,
        venue TEXT,
        event_date TEXT,
        is_active BOOLEAN NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS registrations ( 
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        sport_id INTEGER NOT NULL,
        payment_status TEXT NOT NULL DEFAULT 'pending' CHECK(payment_status IN ('pending', 'approved', 'rejected')),
        payment_ref TEXT,
        registered_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (sport_id) REFERENCES sports (id),
        UNIQUE(user_id, sport_id)
    );
    CREATE TABLE IF NOT EXISTS sports_qr_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sport_id INTEGER NOT NULL,
        account_name TEXT NOT NULL,
        account_number TEXT NOT NULL,
        is_active BOOLEAN NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        FOREIGN KEY (sport_id) REFERENCES sports (id),
        UNIQUE(sport_id, account_number)
    );
    ''')
    db.commit()
    seed_sports()
    seed_admin()
    seed_qr_accounts()

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def seed_sports():
    db = get_db()
    now = datetime.utcnow().isoformat(timespec='seconds') + 'Z'
    cricket_rules = (
        "1. Each team must consist of exactly 11 players.\n"
        "2. All players must be enrolled BSCS students (verified by student ID).\n"
        "3. Match format: 10 overs per side.\n"
        "4. Protective gear (helmet, pads) is mandatory for batsmen.\n"
        "5. No professional or outside players are permitted.\n"
        "6. The umpire's decision is final.\n"
        "7. Disputes must be raised before the next ball is bowled.\n"
        "8. Registration fee of PKR 500 must be paid before match day."
    )
    badminton_rules = (
        "1. Singles only; each player competes individually.\n"
        "2. Matches are best of 3 games to 21 points.\n"
        "3. Players must bring their own rackets; shuttles are provided.\n"
        "4. Proper indoor shoes are mandatory on the court.\n"
        "5. Late arrival of more than 10 minutes results in forfeiture.\n"
        "6. The referee's decision is final.\n"
        "7. Registration fee of PKR 300 must be paid before match day."
    )
    table_tennis_rules = (
        "1. Singles only; each player competes individually.\n"
        "2. Matches are best of 5 games to 11 points.\n"
        "3. Standard rackets are allowed; no speed glue.\n"
        "4. Proper indoor shoes are mandatory.\n"
        "5. Players must arrive 10 minutes before their match time.\n"
        "6. The referee's decision is final.\n"
        "7. Registration fee of PKR 200 must be paid before match day."
    )
    basketball_rules = (
        "1. Each team must consist of exactly 5 players on court.\n"
        "2. Games are 4 quarters of 8 minutes (running time).\n"
        "3. Substitutions are allowed at stoppages.\n"
        "4. Standard FIBA rules apply for fouls and violations.\n"
        "5. Teams must wear matching jerseys.\n"
        "6. No outside or professional players are permitted.\n"
        "7. Registration fee of PKR 350 must be paid before match day."
    )
    volleyball_rules = (
        "1. Each team must consist of exactly 6 players on court.\n"
        "2. Matches are best of 3 sets to 25 points.\n"
        "3. Proper sports shoes are mandatory.\n"
        "4. Substitutions are allowed between rallies.\n"
        "5. Teams must wear matching jerseys.\n"
        "6. No outside or professional players are permitted.\n"
        "7. Registration fee of PKR 300 must be paid before match day."
    )
    sports = [
        (
            "Cricket",
            "Limited-overs cricket tournament.",
            cricket_rules,
            500,
            22,
            "Main Ground, Block A",
            "",
            1,
            now,
        ),
        (
            "Badminton (Singles)",
            "Singles knockout matches.",
            badminton_rules,
            300,
            4,
            "Indoor Court, Sports Complex",
            "",
            1,
            now,
        ),
        (
            "Table Tennis (Singles)",
            "Singles knockout matches.",
            table_tennis_rules,
            200,
            2,
            "Indoor Hall, Main Block",
            "",
            1,
            now,
        ),
        (
            "Basketball (5v5)",
            "5v5 full-court games.",
            basketball_rules,
            350,
            6,
            "Basketball Court, Block A",
            "",
            1,
            now,
        ),
        (
            "Volleyball (6v6)",
            "6v6 indoor volleyball matches.",
            volleyball_rules,
            300,
            12,
            "Indoor Court, Block B",
            "",
            1,
            now,
        ),
    ]
    db.executemany('''
    INSERT OR IGNORE INTO sports (name, description, rules, fee, max_players, venue, event_date, is_active, created_at) 
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', sports)
    db.commit()

def seed_admin():
    db = get_db()
    now = datetime.utcnow().isoformat(timespec='seconds') + 'Z'
    admin = (
        "Admin User",
        os.environ.get("ADMIN_EMAIL"),
        "0300-0000000",
        generate_password_hash(os.environ.get("ADMIN_PASSWORD")),
        "admin",
        now,
    )
    db.execute('''
    INSERT OR IGNORE INTO users (name, email, phone, password, role, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', admin)
    db.commit()


def seed_qr_accounts():
    db = get_db()
    now = datetime.utcnow().isoformat(timespec='seconds') + 'Z'
    sports_map = {
        row["name"]: row["id"]
        for row in db.execute("SELECT id, name FROM sports").fetchall()
    }
    accounts = [
        ("Cricket", "Sports Day", "0300-0000000"),
        ("Cricket", "Cricket Sponsor", "0300-0000001"),
        ("Badminton (Singles)", "Sports Day", "0300-0000002"),
        ("Table Tennis (Singles)", "Sports Day", "0300-0000003"),
        ("Basketball (5v5)", "Sports Day", "0300-0000004"),
        ("Volleyball (6v6)", "Sports Day", "0300-0000005"),
    ]
    rows = []
    for sport_name, account_name, account_number in accounts:
        sport_id = sports_map.get(sport_name)
        if sport_id:
            rows.append((sport_id, account_name, account_number, 1, now))
    if rows:
        db.executemany(
            """
            INSERT OR IGNORE INTO sports_qr_accounts
                (sport_id, account_name, account_number, is_active, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            rows,
        )
        db.commit()