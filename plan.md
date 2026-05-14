# Sports Day Registration System — Plan & Checklist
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
- [x] Create `database.py` with:
  - [x] `get_db()` returning sqlite connection + `row_factory`
  - [x] `close_db()` via `teardown_appcontext`
  - [x] `init_db()` creating all tables with constraints + foreign keys
   - [x] Seed at least **5 sports**
   - [x] Seed **1 admin user** (hashed password)

### Phase B — Auth (Sessions, Hashing, Validation)
- [x] `/register` GET + POST
   - [x] Validate: empty fields, email format, phone format, passwords match
   - [x] Hash password using `generate_password_hash`
   - [x] Unique email check (handle gracefully + flash)
- [x] `/login` GET + POST
   - [x] Verify using `check_password_hash`
   - [x] Set session variables (id, name, role)
   - [x] Redirect based on role
- [x] `/logout`
   - [x] `session.clear()`
   - [x] Flash + redirect

### Phase C — Student Features
- [x] `/` home shows active sports
- [x] Decorator: `login_required` (checks `session['user_id']`)
- [x] `/dashboard` summary + registered sports list
- [x] `/sports` list all active sports + remaining slots
- [x] `/sports/<sport_id>` GET details + POST register
   - [x] Prevent duplicates (code + DB UNIQUE)
- [x] `/pay/<registration_id>` GET + POST save txn id
- [x] `/my-registrations` table + status colors + cancel button
- [x] `/cancel/<registration_id>` POST ownership + pending-only delete

### Phase D — Admin Features
- [x] Decorator: `admin_required` (checks `session['user_role'] == 'admin'`)
- [x] `/admin/dashboard` stats + last 10 registrations
- [x] `/admin/sports` list + actions
- [x] `/admin/sports/add` add form + validation + insert
- [x] `/admin/sports/edit/<sport_id>` edit form + update
- [x] `/admin/sports/delete/<sport_id>` POST + block if registrations exist
- [x] `/admin/registrations` list + filters
- [x] `/admin/payment/<registration_id>` POST approve/reject

### Phase E — Templates, UI, Static
- [x] `templates/base.html`
   - [x] Navbar shows `session['user_name']` when logged in
   - [x] Role-based links (student vs admin)
   - [x] Flash messages block
   - [x] `{% block content %}` in main
- [x] All pages extend base.html
- [x] Add `static/css/style.css`
- [x] Add `static/images/jazzcash_qr.png` (must exist)

### Phase F — Final Checks (Marks Protection)
- [x] No plaintext passwords stored
- [x] All protected routes enforce session checks
- [x] All delete/status updates are POST only
- [x] DB UNIQUE constraint exists on `(user_id, sport_id)`
- [x] Prevent deleting sports with registrations
- [x] Database closes cleanly (teardown)
- [x] Seed data present (>= 5 sports)
- [x] Admin credentials in README work
- [x] App runs from `python app.py` with DB auto-created

---

## 3) Route Checklist (Quick Reference)

### Public / Auth
- [x] `GET /` (home)
- [x] `GET/POST /register`
- [x] `GET/POST /login`
- [x] `GET /logout`

### Student (Protected)
- [x] `GET /dashboard`
- [x] `GET /sports`
- [x] `GET/POST /sports/<int:sport_id>`
- [x] `GET/POST /pay/<int:registration_id>`
- [x] `GET /my-registrations`
- [x] `POST /cancel/<int:registration_id>`

### Admin (Admin-Protected)
- [x] `GET /admin/dashboard`
- [x] `GET /admin/sports`
- [x] `GET/POST /admin/sports/add`
- [x] `GET/POST /admin/sports/edit/<int:sport_id>`
- [x] `POST /admin/sports/delete/<int:sport_id>`
- [x] `GET /admin/registrations` (+ filters)
- [x] `POST /admin/payment/<int:registration_id>`

---

## 4) Database Checklist (Schema Requirements)

### users
- [x] `id` INTEGER PK AUTOINCREMENT
- [x] `name` TEXT NOT NULL
- [x] `email` TEXT NOT NULL UNIQUE
- [x] `phone` TEXT NOT NULL
- [x] `password` TEXT NOT NULL (hashed)
- [x] `role` TEXT DEFAULT 'student' (student/admin)
- [x] `created_at` TEXT NOT NULL (ISO datetime string)

### sports
- [x] `id` INTEGER PK AUTOINCREMENT
- [x] `name` TEXT NOT NULL UNIQUE
- [x] `description` TEXT
- [x] `rules` TEXT
- [x] `fee` REAL NOT NULL DEFAULT 0
- [x] `max_players` INTEGER DEFAULT 20
- [x] `venue` TEXT
- [x] `event_date` TEXT
- [x] `is_active` INTEGER DEFAULT 1
- [x] `created_at` TEXT NOT NULL

### registrations
- [x] `id` INTEGER PK AUTOINCREMENT
- [x] `user_id` INTEGER FK → users(id)
- [x] `sport_id` INTEGER FK → sports(id)
- [x] `payment_ref` TEXT
- [x] `payment_status` TEXT DEFAULT 'pending'
- [x] `registered_at` TEXT NOT NULL
- [x] UNIQUE(user_id, sport_id)

---

## 5) Optional Bonus Checklist
- [x] Search bar on sports list (name/venue)
- [x] Pagination on admin registrations
- [x] Export registrations CSV
- [ ] Bootstrap responsive UI
- [x] Multiple QR accounts per sport (advanced)

---

## 6) “Done” Definition (Before ZIP Submission)
- [x] App runs with `python app.py`
- [x] DB auto-creates on first run and seeds data
- [x] Student can: register → login → register sport → pay → see registrations → cancel pending
- [x] Admin can: login → manage sports CRUD → view registrations → approve/reject payments
- [x] All templates extend base.html and flash messages show properly
- [x] `static/images/jazzcash_qr.png` exists and loads on payment page
- [ ] README contains your name, roll no, steps, and admin creds
- [ ] ZIP excludes `venv/` and `__pycache__/`
