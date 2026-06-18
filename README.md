# PHVirtualAssistants

A two-sided marketplace that matches Filipino virtual assistants (VAs) with business owners (BOs). The backend is a **FastAPI** JSON API; the frontend is a set of static, browser-rendered pages built with the [Core](https://github.com/icevelez/Core) framework (no build step). FastAPI serves both the API and the static pages from a single process.

## Tech Stack

- **Backend:** Python 3.12+, FastAPI (`fastapi[standard]`), httpx (Google OAuth)
- **Frontend:** Core — single-file `.html` components with fine-grained reactivity, loaded directly in the browser via import maps (no bundler)
- **Database:** pluggable adapter — SQLite (default) or Firestore
- **Auth:** opaque session-token cookies; sign-in via Google OAuth

## Project Layout

```
phvirtualassistants/
├── main.py              # FastAPI app: router wiring, page-auth middleware, static mount, page catch-all
├── deps.py              # Shared dependencies: DB handle + CurrentUser / CurrentVA / CurrentBO guards
├── pyproject.toml       # Project metadata and dependencies
├── .env.example         # Required environment variables
│
├── db/                  # Data layer (storage-agnostic)
│   ├── base.py          #   Dataclasses (User, VAProfile, Resume, Match, …) + abstract Database interface
│   ├── __init__.py      #   get_database() — picks backend from DB_BACKEND
│   ├── sqlite_adapter.py#   SQLite implementation (+ password hashing helpers)
│   └── firestore_adapter.py # Firestore implementation
│
├── routers/             # API endpoints, one module per domain (all prefixed /api)
│   ├── auth.py          #   Google OAuth login/callback, logout, session "me"
│   ├── onboarding.py    #   Role selection + initial profile setup
│   ├── users.py         #   Account profile, password, notifications, account deletion
│   ├── vas.py           #   VA profile, dashboard stats, resume, public VA browse/detail
│   ├── matches.py       #   BO → VA match requests and accept/decline
│   └── messages.py      #   Message threads between a VA and a BO
│
└── static/              # Frontend (served at /static, rendered client-side by Core)
    ├── core/            #   core.js + handlebar.js (Core runtime / template compiler)
    ├── styles/          #   index.css (global styles)
    ├── components/      #   Reusable Core components (button, modal, toast, forms, nav, …)
    └── routes/          #   Pages — each folder is a URL
        ├── index.html   #     Public marketing landing page
        ├── login/ signup/ onboarding/
        ├── settings/ billing/
        ├── va/          #     VA dashboard, matches, messages, resume
        └── bo/          #     Business-owner dashboard, matches, messages, VA detail view
```

## How Routing Works

### Pages
Each subfolder of `static/routes/` is a route. A request to `/{path}` is served by FastAPI's catch-all (`main.py`), which returns `static/routes/{path}/index.html`. That HTML file is a thin shell: it sets up the Core import map and mounts the page's root component, `page.html`, into `#app`. The component then fetches data from the `/api/*` endpoints.

The repo root (`/`) serves `static/routes/index.html`, the public landing page.

### Page authentication
An HTTP middleware in `main.py` guards page navigations. Paths beginning with `settings`, `billing`, `bo`, or `va` require a valid `session_token` cookie; without one the user is redirected to `/login`. Public pages (`/`, `/login`, `/signup`, `/onboarding`) and all `/api` / `/static` requests bypass this middleware — API endpoints enforce their own access control.

### API authentication & roles
`deps.py` provides the dependencies routers use to authenticate and authorize:

- `DbDep` — the shared `Database` instance
- `CurrentUser` — resolves the signed-in user from the session cookie (401 if missing/expired)
- `CurrentVA` / `CurrentBO` — same, but 403 unless the user's `role` matches

## Data Layer

`db/base.py` defines the domain dataclasses and an abstract `Database` interface covering users, sessions, VA profiles, resumes, matches, message threads/messages, notification prefs, and dashboard stats. `get_database()` (`db/__init__.py`) selects an implementation at runtime based on the `DB_BACKEND` env var — `sqlite` (default) or `firestore` — so routers never depend on a specific store.

## API Endpoints

All endpoints are prefixed with `/api`.

| Area      | Method & Path                              | Purpose                                  |
|-----------|--------------------------------------------|------------------------------------------|
| Auth      | `GET /api/auth/google`                     | Begin Google OAuth                       |
|           | `GET /api/auth/google/callback`            | OAuth callback → set session cookie      |
|           | `POST /api/auth/logout`                    | End current session                      |
|           | `GET /api/auth/me`                         | Current session user                     |
| Onboarding| `POST /api/onboarding`                     | Choose role + set name/company           |
| Users     | `GET/PATCH /api/users/me`                  | View / update profile                    |
|           | `PATCH /api/users/me/password`             | Change password                          |
|           | `DELETE /api/users/me`                     | Delete account                           |
|           | `POST /api/users/me/logout-all`            | Revoke all sessions                      |
|           | `GET/PATCH /api/users/me/notifications`    | Notification preferences                 |
| VAs       | `GET/PATCH /api/va/profile`                | Own VA profile                           |
|           | `GET /api/va/dashboard`                    | VA dashboard stats                       |
|           | `GET/PUT /api/va/resume`                   | Own resume                               |
|           | `GET /api/vas`                             | Browse/search VAs                        |
|           | `GET /api/vas/{va_id}`                      | Public VA detail                         |
| Matches   | `GET /api/matches`                         | Matches for the current user             |
|           | `POST /api/matches`                        | BO requests a match with a VA            |
|           | `PATCH /api/matches/{match_id}`            | VA accepts / declines                    |
| Messages  | `GET/POST /api/messages/threads`           | List / start threads                     |
|           | `GET /api/messages/threads/{thread_id}`    | Read a thread                            |
|           | `POST /api/messages/threads/{thread_id}`   | Send a message                           |

## Roles

A user's `role` (set during onboarding) is one of:

- **`va`** — virtual assistant: maintains a profile/resume, receives match requests, accepts/declines, messages BOs. Lives under `/va/*`.
- **`bo`** — business owner: browses VAs, sends match requests, messages VAs. Lives under `/bo/*`.

## Configuration

Copy `.env.example` to `.env` and fill in:

| Variable               | Default                                              | Notes                              |
|------------------------|------------------------------------------------------|------------------------------------|
| `GOOGLE_CLIENT_ID`     | —                                                    | Google OAuth client ID (required)  |
| `GOOGLE_CLIENT_SECRET` | —                                                    | Google OAuth client secret (required) |
| `GOOGLE_REDIRECT_URI`  | `http://localhost:5321/api/auth/google/callback`     | Must match the Google console      |
| `DB_BACKEND`           | `sqlite`                                             | `sqlite` or `firestore`            |
| `SQLITE_PATH`          | `phva.db`                                            | SQLite file location               |

## Running Locally

```bash
# install dependencies (uv, or pip into a venv)
uv sync          # or: pip install -e .

# start the dev server on port 5321 (matches the default GOOGLE_REDIRECT_URI)
fastapi dev main.py --port 5321
```

The app runs on **port 5321** (`http://localhost:5321`) — this is the port the default `GOOGLE_REDIRECT_URI` expects, so the Google OAuth callback works out of the box. FastAPI serves the API and pages from the same origin. Interactive API docs are available at `http://localhost:5321/docs`.
