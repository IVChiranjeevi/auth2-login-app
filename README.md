# Authentication BFF

Python FastAPI backend and React/Vite TypeScript frontend. The browser talks to
same-origin BFF endpoints; credentials and provider tokens are handled on the
server. SQLite stores account records and password hashes.

## Run locally

Create and activate a Python environment, then install the backend packages:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Edit `.env` locally and provide values for the settings you use. This file is
ignored by Git and should never be committed.

In one terminal, start FastAPI:

```powershell
uvicorn main:app --env-file .env --reload
```

In another terminal, install and start the frontend:

```powershell
cd web
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` requests to FastAPI on
`http://localhost:8000`. The database is created at
`instance/users.sqlite3`; set `DATABASE_PATH` to change it.

## Google sign-in

Google SSO stays disabled unless both `GOOGLE_CLIENT_ID` and
`GOOGLE_CLIENT_SECRET` are set. Configure an OAuth client in Google Cloud and
set the local callback URL to:

```text
http://localhost:8000/api/auth/sso/google/callback
```

Set these values in `.env` before starting FastAPI:

```powershell
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/sso/google/callback
FRONTEND_URL=http://localhost:5173/
```

Also set `SECRET_KEY` to a private random value. Restart FastAPI after editing
`.env`; an already-running server does not read changed environment values.

For first-time Google sign-in, create a local account using the same verified
Google email as its User ID. The first successful Google callback links that
identity to the local account. Do not commit credentials; use environment
secrets in deployment.

For production, provide a stable private `SECRET_KEY`, set `COOKIE_SECURE=true`
when using HTTPS, configure the production Google callback and frontend URLs,
and use persistent database storage. The development server is not intended
for production.

## API routes

| Method | Route | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/login` | Verify local credentials and create a session. |
| `POST` | `/api/auth/register` | Create a local account and sign in. |
| `POST` | `/api/auth/logout` | Clear the session. |
| `GET` | `/api/auth/check` | Check authentication and obtain a CSRF token. |
| `GET` | `/api/auth/userinfo` | Return the current authenticated user. |
| `GET` | `/api/auth/sso/google/login` | Begin Google OpenID Connect. |
| `GET` | `/api/auth/sso/google/callback` | Validate the Google callback and establish a session. |

Run backend tests with:

```powershell
python -m unittest discover -s tests -v
```

Build and type-check the frontend with:

```powershell
cd web
npm run build
```

See [docs/architecture.md](docs/architecture.md) for diagrams and details.
