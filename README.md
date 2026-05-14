# Shree Radha Kripa Properties

Premium Flask + SQLite real estate platform for Jaipur property listings.

## Current Architecture

- `app.py` keeps the existing Flask route contract stable.
- `templates/base.html` provides SEO, shared assets, navbar, footer and global UI shell.
- `templates/components/` contains reusable Jinja components.
- `templates/pages/` contains route-level page templates.
- `static/css/` contains the legacy compatibility stylesheet plus modular CSS layers.
- `static/js/` contains modular JavaScript for UI, animation, sliders, dashboard preview and EMI calculation.
- `database.db` remains at the project root for backward compatibility.
- `database/`, `services/`, and `utils/` are prepared for future incremental migration work.
- `backups/` contains timestamped safety backups.

## Run Locally

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Admin Login

- Email: `admin@srkproperties.com`
- Password: `admin123`

## Production Notes

- Set `SECRET_KEY` in the environment before deployment.
- Render start command: `gunicorn app:app`
- Copy `.env.example` to `.env` locally and never commit real secrets.
- Keep `database.db` backed up before schema changes.
- Uploaded property images are validated by extension and saved with collision-safe filenames.
- CSRF tokens are required for POST forms.
- Existing routes, authentication, analytics, contact forms and admin workflows are preserved.
