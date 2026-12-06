# BFF architecture and workflows

## Architecture

The React application calls a same-origin authentication API. During local
development, Vite proxies `/api` requests to FastAPI. In production, serve both
behind one HTTPS origin or configure an equivalent same-site reverse proxy.
The browser receives only the app session cookie; Google OAuth tokens remain
inside the backend callback flow.

```mermaid
flowchart LR
    U[User] <--> B[Browser]
    B --> R[React + TypeScript<br/>Vite frontend]
    R -->|/api/auth/*<br/>session cookie + CSRF header| V[Vite proxy<br/>development only]
    V --> F[FastAPI BFF<br/>api/auth]
    F -->|parameterized SQL| D[(SQLite<br/>users + oauth_identities)]
    D -->|account records| F
    F -->|redirect / OIDC code exchange| G[Google OpenID Connect]
    G -->|verified identity| F
    F -. signs session .-> C[HttpOnly session cookie<br/>user_id + auth_provider + CSRF token]
    C --> B
```

In production, replace the Vite development proxy with a same-origin reverse
proxy or serve the built frontend through the deployment's web server. The
backend must be reachable at `/api`.

## Project layout

| Path | Responsibility |
| --- | --- |
| `main.py` | Creates the FastAPI application, initializes the database and optional Google client, and installs signed session middleware. |
| `api/auth/api_server.py` | Collects auth route modules under `/api/auth`. |
| `api/auth/login.py` | Local credential verification and session creation. |
| `api/auth/register.py` | Local account creation and automatic sign-in. |
| `api/auth/logout.py` | CSRF-protected session clearing. |
| `api/auth/check.py` | Session status and CSRF token bootstrap for the frontend. |
| `api/auth/userinfo.py` | Authenticated user details. |
| `api/auth/sso/google/login.py` | Starts Google OpenID Connect authorization. |
| `api/auth/sso/google/callback.py` | Validates the Google callback, links the identity, and establishes the app session. |
| `api/auth/database.py` | SQLite schema, password hashing/verification, and Google identity mapping. |
| `web/src/App.tsx` | React login/register view and same-origin API calls. |
| `web/vite.config.ts` | Local development proxy from `/api` to FastAPI. |
| `tests/test_auth_api.py` | API tests using temporary SQLite databases. |

## API contract

| Method | Route | Authentication | Result |
| --- | --- | --- | --- |
| `POST` | `/api/auth/login` | CSRF header required | Verifies User ID/password and creates a local session. |
| `POST` | `/api/auth/register` | CSRF header required | Creates an account and signs it in. |
| `POST` | `/api/auth/logout` | CSRF header required | Clears the session. |
| `GET` | `/api/auth/check` | None | Returns `authenticated`, a CSRF token, and whether Google SSO is configured. |
| `GET` | `/api/auth/userinfo` | Signed-in session | Returns User ID and authentication provider; otherwise `401`. |
| `GET` | `/api/auth/sso/google/login` | Browser session | Redirects to Google, or returns `503` if OAuth is not configured. |
| `GET` | `/api/auth/sso/google/callback` | OAuth state in session | Completes OIDC and redirects to the frontend. |

`POST /api/auth/login`, `/register`, and `/logout` use the `X-CSRF-Token`
header. The frontend obtains the token from `GET /api/auth/check`.

## Local credential workflow

```mermaid
sequenceDiagram
    actor User
    participant React
    participant FastAPI
    participant SQLite

    React->>FastAPI: GET /api/auth/check
    FastAPI-->>React: authenticated=false + CSRF token
    User->>React: Enter credentials
    React->>FastAPI: POST /api/auth/login or /register<br/>JSON + X-CSRF-Token
    FastAPI->>FastAPI: Validate CSRF and input
    alt Registration
        FastAPI->>FastAPI: Hash password with Werkzeug
        FastAPI->>SQLite: Insert normalized User ID + password hash
        SQLite-->>FastAPI: Account created or duplicate
    else Sign in
        FastAPI->>SQLite: Load password hash by User ID
        SQLite-->>FastAPI: Matching account or no result
        FastAPI->>FastAPI: Check password hash
    end
    FastAPI-->>React: JSON result + signed HttpOnly session cookie
    React->>FastAPI: GET /api/auth/userinfo
    FastAPI-->>React: Current User ID and auth provider
```

## Google sign-in workflow

```mermaid
sequenceDiagram
    actor User
    participant React
    participant FastAPI
    participant Google
    participant SQLite

    User->>React: Select Continue with Google
    React->>FastAPI: GET /api/auth/sso/google/login
    FastAPI->>FastAPI: Create OAuth state/nonce in session
    FastAPI-->>Browser: Redirect to Google authorization
    Browser->>Google: Authenticate and authorize
    Google-->>FastAPI: Redirect to /api/auth/sso/google/callback
    FastAPI->>Google: Exchange authorization code
    Google-->>FastAPI: OIDC identity claims
    FastAPI->>FastAPI: Require verified email
    FastAPI->>SQLite: Find existing Google subject or matching local email
    SQLite-->>FastAPI: Linked account or matching local account
    FastAPI->>SQLite: Save first-time identity link, if needed
    FastAPI-->>React: Redirect with signed app session cookie
```

Google SSO is disabled until both `GOOGLE_CLIENT_ID` and
`GOOGLE_CLIENT_SECRET` are configured. New Google identities are linked only
to an existing local account whose User ID matches the verified Google email;
the app does not silently create or merge accounts.

## Data and security

- `users` stores a unique, case-insensitive User ID and a Werkzeug password
  hash. Passwords are never stored as plaintext.
- `oauth_identities` maps a provider and provider subject to an existing User
  ID. It contains no Google access or refresh token.
- The signed, HTTP-only `auth_session` cookie contains only the User ID,
  authentication provider, and CSRF token. It is not an OAuth token store.
- API writes require a session CSRF token in a custom request header.
- SQL statements use bound parameters.
- Google OAuth uses OpenID Connect and Authlib's state/nonce handling. The
  callback requires a verified email claim.
- The session cookie uses `SameSite=Lax`; configure a private stable
  `SECRET_KEY` and `COOKIE_SECURE=true` when serving production HTTPS.
- Use a persistent database volume in deployment. This starter does not yet
  provide account recovery, email verification, login throttling, or MFA.
