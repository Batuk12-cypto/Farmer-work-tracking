# Farmer Work Tracking

A small Flask-based app to track farm work entries and reports.

## Project structure

- `app.py` — main Flask application
- `farmer_tracker.db` — SQLite database (local)
- `templates/` — HTML templates (login, dashboard, reports, entry, records)
- `static/` — CSS and other static assets

## Requirements

- Python 3.8+
- Flask

Install dependencies (if you add a `requirements.txt`):

```bash
pip install -r requirements.txt
```

## Run locally

1. Ensure Python is installed.
2. (Optional) Create a virtualenv: `python -m venv venv` and activate it.
3. Install dependencies.
4. Run the app:

```bash
python app.py
```

The app should be available at `http://127.0.0.1:5000/` by default.

## Notes

- The project currently contains a local SQLite database file `farmer_tracker.db`.
- Consider adding a `.gitignore` to exclude environment folders and local DBs.

## License

This project does not include an explicit license. Add one if you plan to share it publicly.

---
Created/updated from local workspace on your request.
