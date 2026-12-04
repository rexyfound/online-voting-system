# Online Voting System (Python / Flask)

A web-based online voting system for educational use. It supports voter registration/login, admin-managed elections and candidates, one-vote-per-user enforcement per election, and results display.

## Features
- **Authentication:** voter registration, login/logout, password hashing, session-based auth
- **Roles:** `admin` and `voter` with server-side access control
- **Admin:** create/edit elections, manage candidates, open/close/draft elections, view results
- **Voting:** list/view elections, cast exactly one vote per election while open, confirmation of recorded vote
- **Results:** per-candidate counts and percentages (visible to admins anytime; to voters after election is closed)
- **Integrity:** database unique constraint on `(user_id, election_id)` and transactional vote casting

## Tech stack
- Python 3.11+
- Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF
- SQLite (default local database)
- Pytest for tests

## Project structure
```text
app/
  __init__.py        # app factory, DB init, default admin seeding
  extensions.py      # db, login manager, CSRF
  models.py          # User, Election, Candidate, Vote
  decorators.py      # admin_required guard
  auth/              # auth routes/forms
  admin/             # admin routes/forms
  elections/         # voter/election routes
  services/          # voting logic and tallying
  templates/         # Jinja2 templates
  static/css/        # styles
tests/               # pytest tests
config.py            # configuration
run.py               # entry point
```

## Setup and run (Windows PowerShell)
1. **Create and activate a virtual environment** (recommended):
   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   If `py` is unavailable, try `python -m venv .venv`.

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **(Optional) Configure environment:**
   Copy `.env.example` to `.env` and adjust values (especially `SECRET_KEY` and default admin credentials).

4. **Run the application:**
   ```powershell
   python run.py
   ```
   Then open http://127.0.0.1:5000 in your browser.

On first run, the app creates the SQLite database in `instance/voting.db` and seeds a default admin user if none exists.

## Vercel demo deployment

Vercel can run the Flask app through `wsgi.py`. For a quick presentation deployment without a database service, the app uses `/tmp/voting.db`; that storage is temporary and isolated to a serverless instance. Elections, accounts, and votes may be lost or inconsistent between requests. Configure a persistent PostgreSQL `DATABASE_URL` in Vercel before using this for anything beyond a demo. Set `SECRET_KEY` and `DEFAULT_ADMIN_PASSWORD` as Vercel environment variables as well.

## Default admin (development)
Configured via `config.py` / environment variables:
- **Username:** `admin` (or `DEFAULT_ADMIN_USERNAME`)
- **Email:** `admin@example.com` (or `DEFAULT_ADMIN_EMAIL`)
- **Password:** `admin123` (or `DEFAULT_ADMIN_PASSWORD`)

**Change these credentials before any non-local/demo use.**

## Usage flow
1. Log in as admin and create an election.
2. Add at least one candidate, then set the election status to **Open**.
3. Register/log in as a voter, open the election, and cast a vote (one per election).
4. Close the election to allow voters to view results (admins can view results anytime).

## Running tests
```powershell
pytest -q
```

## Notes & limitations
- This project is intended for **educational/local use**. Real-world public elections require much stronger identity verification, auditing, infrastructure hardening, and compliance controls.
- Votes are associated with user accounts internally to enforce one-vote-per-user; if strict ballot secrecy is required, the data model should be extended to separate participation records from ballot choices.
- CSRF protection is enabled for forms; use a strong `SECRET_KEY` and secure cookie settings for any deployment.
