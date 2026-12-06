# Single-page login app

A Python and Flask app with a responsive single-page sign-in and account
registration form. Accounts are stored in SQLite and passwords are stored as
Werkzeug password hashes. The app uses CSRF-protected forms and Flask sessions.

## Architecture and workflows

See [docs/architecture.md](docs/architecture.md) for the architecture diagram,
registration/sign-in/sign-out workflows, data model, and security details.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = (py -c "import secrets; print(secrets.token_hex(32))")
python app.py
```

Open <http://127.0.0.1:5000> in your browser.

Select **Create an account** to register, then sign in with those credentials.
The SQLite database is created at `instance/users.sqlite3` by default. Set
`DATABASE_PATH` to use a different file.

For production, provide a stable, private `SECRET_KEY`, set `COOKIE_SECURE=true`
when serving over HTTPS, and run Flask behind a production WSGI server rather
than its development server.

Run the automated authentication tests with:

```powershell
python -m unittest -v
```
