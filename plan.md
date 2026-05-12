# Sports Day Registration System — Plan & Checklist (Flask + SQLite)

**Date:** 2026-05-12  
**Goal:** Build a two-role (Student/Admin) Flask web app with session-based authentication, SQLite CRUD, Jinja2 templates, and JazzCash QR payment simulation.

---

## 1) Overall Flow (User Journeys)

### 1.1 Student Flow
1. **Home (`GET /`)**
   - Public landing page
   - Shows **active** sports (name, venue, date, fee)
   - Links: Login / Register (if not logged in)

2. **Register (`GET/POST /register`)**
   - Create student account (validated form)
   - Password stored **hashed**
   - Redirect to Login on success

3. **Login (`GET/POST /login`)**
   - On success set session:
     - `session['user_id']`
     - `session['user_name']`
     - `session['user_role']` (student/admin)
   - Redirect:
     - student → `/dashboard`
     - admin → `/admin/dashboard`

4. **Student Dashboard (`GET /dashboard`)**
   - Protected route (requires `session['user_id']`)
   - Summary cards:
     - total registered sports
     - pending payments
     - approved payments
   - List registrations + payment status

5. **Browse Sports (`GET /sports`)**
   - Active sports with full info + remaining slots
   - Show:
     - **Register** button if not registered
     - **Already Registered** badge if registered

6. **Sport Detail + Register (`GET/POST /sports/<sport_id>`)**
   - `GET`: full sport details (including full rules text)
   - `POST`: create registration with status **pending**
   - Prevent duplicates (also enforced by DB UNIQUE constraint)
   - Redirect to payment page after registering

7. **Payment (`GET/POST /pay/<registration_id>`)**
   - Show sport name + fee
   - Show static QR: `static/images/jazzcash_qr.png`
   - Student enters Transaction ID (payment reference)
   - Save `payment_ref`, keep status = `pending`
   - Redirect to dashboard

8. **My Registrations (`GET /my-registrations`)**
   - Table of all registrations for logged-in student
   - Status colors:
     - pending = orange
     - approved = green
     - rejected = red
   - Cancel button only if pending

9. **Cancel (`POST /cancel/<registration_id>`)**
   - Verify ownership: registration.user_id == session user_id
   - Allow only if `payment_status == 'pending'`
   - Delete registration → redirect back

10. **Logout (`GET /logout`)**
   - `session.clear()`
   - Flash message and redirect to `/`

---

### 1.2 Admin Flow
1. **Admin Login**
   - Same `/login`
   - Redirect to `/admin/dashboard` when role is admin

2. **Admin Dashboard (`GET /admin/dashboard`)**
   - Protected route (requires `session['user_role'] == 'admin'`)
   - Show stats:
     - total students registered
     - total sports
     - total registrations
     - pending payments count
     - revenue collected = sum(fee where approved)
   - Recent activity: last 10 registrations

3. **Manage Sports List (`GET /admin/sports`)**
   - List all sports (active + inactive)
   - Actions:
     - Add New Sport
     - Edit
     - Toggle active/inactive
     - Delete (POST)

4. **Add Sport (`GET/POST /admin/sports/add`)**
   - Validate:
     - name required
     - fee >= 0
     - max_players positive int

5. **Edit Sport (`GET/POST /admin/sports/edit/<sport_id>`)**
   - Pre-fill form
   - Same validation
   - Update record

6. **Delete Sport (`POST /admin/sports/delete/<sport_id>`)**
   - Must be POST
   - Block deletion if any registration exists for that sport

7. **View Registrations (`GET /admin/registrations`)**
   - Table: student name/email, sport, fee, txn id, status, date
   - Filters via query params:
     - `payment_status`
     - `sport_id`

8. **Approve/Reject Payment (`POST /admin/payment/<registration_id>`)**
   - Accept `status` = approved/rejected
   - Update `payment_status`
   - Flash message

---

## 2) Implementation Phases (Recommended Order)

### Phase A — Project Skeleton & DB
- [x] Create folder structure exactly as required
- [x] Add `requirements.txt`
- [x] Add `README.md` (run steps + admin creds)
- [ ] Create `database.py` with:
  - [ ] `get_db()` returning sqlite connection + `row_factory`
  - [ ] `close_db()` via `teardown_appcontext`
  - [ ] `init_db()` creating all tables with constraints + foreign keys
  - [ ] Seed at least **5 sports**
  - [ ] Seed **1 admin user** (hashed password)

### Phase B — Auth (Sessions, Hashing, Validation)
- [ ] `/register` GET + POST
  - [ ] Validate: empty fields, email format, phone format, passwords match
  - [ ] Hash password using `generate_password_hash`
  - [ ] Unique email check (handle gracefully + flash)
- [ ] `/login` GET + POST
  - [ ] Verify using `check_password_hash`
  - [ ] Set session variables (id, name, role)
  - [ ] Redirect based on role
- [ ] `/logout`
  - [ ] `session.clear()`
  - [ ] Flash + redirect

### Phase C — Student Features
- [ ] `/` home shows active sports
- [ ] Decorator: `login_required` (checks `session['user_id']`)
- [ ] `/dashboard` summary + registered sports list
- [ ] `/sports` list all active sports + remaining slots
- [ ] `/sports/<sport_id>` GET details + POST register
  - [ ] Prevent duplicates (code + DB UNIQUE)
- [ ] `/pay/<registration_id>` GET + POST save txn id
- [ ] `/my-registrations` table + status colors + cancel button
- [ ] `/cancel/<registration_id>` POST ownership + pending-only delete

### Phase D — Admin Features
- [ ] Decorator: `admin_required` (checks `session['user_role'] == 'admin'`)
- [ ] `/admin/dashboard` stats + last 10 registrations
- [ ] `/admin/sports` list + actions
- [ ] `/admin/sports/add` add form + validation + insert
- [ ] `/admin/sports/edit/<sport_id>` edit form + update
- [ ] `/admin/sports/delete/<sport_id>` POST + block if registrations exist
- [ ] `/admin/registrations` list + filters
- [ ] `/admin/payment/<registration_id>` POST approve/reject

### Phase E — Templates, UI, Static
- [x] `templates/base.html`
   - [x] Navbar shows `session['user_name']` when logged in
   - [x] Role-based links (student vs admin)
   - [x] Flash messages block
   - [x] `{% block content %}` in main
- [x] All pages extend base.html
- [x] Add `static/css/style.css`
- [ ] Add `static/images/jazzcash_qr.png` (must exist)

### Phase F — Final Checks (Marks Protection)
- [ ] No plaintext passwords stored
- [ ] All protected routes enforce session checks
- [ ] All delete/status updates are POST only
- [ ] DB UNIQUE constraint exists on `(user_id, sport_id)`
- [ ] Prevent deleting sports with registrations
- [ ] Database closes cleanly (teardown)
- [ ] Seed data present (>= 5 sports)
- [ ] Admin credentials in README work
- [ ] App runs from `python app.py` with DB auto-created

---

## 3) Route Checklist (Quick Reference)

### Public / Auth
- [ ] `GET /` (home)
- [ ] `GET/POST /register`
- [ ] `GET/POST /login`
- [ ] `GET /logout`

### Student (Protected)
- [ ] `GET /dashboard`
- [ ] `GET /sports`
- [ ] `GET/POST /sports/<int:sport_id>`
- [ ] `GET/POST /pay/<int:registration_id>`
- [ ] `GET /my-registrations`
- [ ] `POST /cancel/<int:registration_id>`

### Admin (Admin-Protected)
- [ ] `GET /admin/dashboard`
- [ ] `GET /admin/sports`
- [ ] `GET/POST /admin/sports/add`
- [ ] `GET/POST /admin/sports/edit/<int:sport_id>`
- [ ] `POST /admin/sports/delete/<int:sport_id>`
- [ ] `GET /admin/registrations` (+ filters)
- [ ] `POST /admin/payment/<int:registration_id>`

---

## 4) Database Checklist (Schema Requirements)

### users
- [ ] `id` INTEGER PK AUTOINCREMENT
- [ ] `name` TEXT NOT NULL
- [ ] `email` TEXT NOT NULL UNIQUE
- [ ] `phone` TEXT NOT NULL
- [ ] `password` TEXT NOT NULL (hashed)
- [ ] `role` TEXT DEFAULT 'student' (student/admin)
- [ ] `created_at` TEXT NOT NULL (ISO datetime string)

### sports
- [ ] `id` INTEGER PK AUTOINCREMENT
- [ ] `name` TEXT NOT NULL UNIQUE
- [ ] `description` TEXT
- [ ] `rules` TEXT
- [ ] `fee` REAL NOT NULL DEFAULT 0
- [ ] `max_players` INTEGER DEFAULT 20
- [ ] `venue` TEXT
- [ ] `event_date` TEXT
- [ ] `is_active` INTEGER DEFAULT 1
- [ ] `created_at` TEXT NOT NULL

### registrations
- [ ] `id` INTEGER PK AUTOINCREMENT
- [ ] `user_id` INTEGER FK → users(id)
- [ ] `sport_id` INTEGER FK → sports(id)
- [ ] `payment_ref` TEXT
- [ ] `payment_status` TEXT DEFAULT 'pending'
- [ ] `registered_at` TEXT NOT NULL
- [ ] UNIQUE(user_id, sport_id)

---

## 5) Optional Bonus Checklist
- [ ] Search bar on sports list (name/venue)
- [ ] Pagination on admin registrations
- [ ] Export registrations CSV
- [ ] Bootstrap responsive UI
- [ ] Multiple QR accounts per sport (advanced)

---

## 6) “Done” Definition (Before ZIP Submission)
- [ ] App runs with `python app.py`
- [ ] DB auto-creates on first run and seeds data
- [ ] Student can: register → login → register sport → pay → see registrations → cancel pending
- [ ] Admin can: login → manage sports CRUD → view registrations → approve/reject payments
- [ ] All templates extend base.html and flash messages show properly
- [ ] `static/images/jazzcash_qr.png` exists and loads on payment page
- [ ] README contains your name, roll no, steps, and admin creds
- [ ] ZIP excludes `venv/` and `__pycache__/`
