# Hospital Reception Management System

A simple, production-ready web application for hospital reception workflows.

- Backend: Flask + SQLAlchemy (SQLite)
- Frontend: HTML + Bootstrap 5 + Vanilla JS
- Theme: Blue `#2563eb`

## Features
- Patient registration: add, list, search, edit, delete
- Doctor management: add, list, edit, delete, daily schedule
- Appointments: create, view today, status (Waiting/In Progress/Completed/Cancelled), queue numbers
- Queue system: auto-generate queue numbers, display screen, call next patient
- Billing: record payments, printable receipts, daily revenue report
- Dashboard: today’s stats and quick actions

## Local Setup

Prerequisites:
- Python 3.10+
- pip

Steps:

```bash
# 1) Create and activate venv (Windows PowerShell)
python -m venv .venv
. .venv/Scripts/Activate.ps1

# 2) Install dependencies
pip install -r requirements.txt

# 3) Run the app (first run creates the SQLite DB in ./instance)
python app.py
# Open http://127.0.0.1:5000
```

Optional: seed demo data
```bash
python seed.py
```

## Project Structure
```
app.py
config.py
models.py
seed.py
Procfile
requirements.txt
static/
  css/style.css
  js/main.js
templates/
  base.html
  index.html
  patients/
    list.html
    form.html
  doctors/
    list.html
    form.html
    schedule.html
  appointments/
    list_today.html
    form.html
  billing/
    list.html
    form.html
    receipt.html
    daily_revenue.html
  queue/
    display.html
instance/
  hospital.db (created at runtime)
```

## Environment Variables
- `SECRET_KEY`: Set a strong secret in production.
- `DATABASE_URL`: Optional; defaults to local SQLite file.

## Production Run (Gunicorn)
```bash
gunicorn -b 0.0.0.0:8000 app:app
```

## Free Deployment Options

### Render
1. Push this repo to GitHub.
2. Create a new Web Service on Render.
3. Runtime: Python.
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `gunicorn -b 0.0.0.0:$PORT app:app`
6. Add environment variable `SECRET_KEY`.

### Railway
1. Push to GitHub and create a new Railway project from repo.
2. Railway auto-detects Python; set Start Command to `gunicorn -b 0.0.0.0:$PORT app:app`.
3. Add environment variable `SECRET_KEY`.

### PythonAnywhere (Free tier)
1. Create a new web app (Flask manual config).
2. Upload project files or pull from GitHub.
3. Set `Working directory` to your project folder.
4. In `WSGI configuration file`, point to the Flask app:
   ```python
   import sys, os
   project_path = '/home/<username>/<your-project-folder>'
   if project_path not in sys.path:
       sys.path.append(project_path)
   os.environ['SECRET_KEY'] = 'set-a-strong-secret'
   from app import app as application
   ```
5. Reload the app. The SQLite DB will be created under `instance/` on first request.

## Notes
- CSRF protection enabled for forms (Flask-WTF).
- Server validations on all critical endpoints.
- Mobile-responsive via Bootstrap.
- SQLite file lives in `./instance/hospital.db`.
