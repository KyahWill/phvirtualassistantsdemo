from routers import auth, matches, messages, onboarding, users, vas
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from deps import get_db
from dotenv import load_dotenv

load_dotenv()


app = FastAPI(title="PHVirtualAssistants API")

# ── Auth guard for page routes ────────────────────────────────────────────────
# Page prefixes that require a signed-in user. `/api/*` endpoints guard
# themselves via the CurrentUser dependency, and `/`, `/login`, `/signup` and
# `/onboarding` stay public so new users can sign in and register.
_PROTECTED_PAGE_PREFIXES = ("settings", "billing", "bo", "va")


def _is_protected_page(path: str) -> bool:
    head = path.strip("/").split("/", 1)[0]
    return head in _PROTECTED_PAGE_PREFIXES


@app.middleware("http")
async def require_login_for_pages(request: Request, call_next):
    path = request.url.path
    # API and static assets handle their own access control.
    if not path.startswith("/api") and not path.startswith("/static") and _is_protected_page(path):
        session_token = request.cookies.get("session_token")
        user_id = get_db().get_session_user_id(session_token) if session_token else None
        if not user_id:
            return RedirectResponse(url="/login", status_code=302)
    return await call_next(request)

# ── API routers ───────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(users.router)
app.include_router(vas.router)
app.include_router(matches.router)
app.include_router(messages.router)

# ── Static assets (before the catch-all) ─────────────────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Page routes ───────────────────────────────────────────────────────────────


@app.get("/")
def read_root():
    return FileResponse("static/routes/index.html")


@app.get("/{page_path:path}")
def read_page(page_path: str):
    target = f"static/routes/{page_path}/index.html"
    if os.path.exists(target):
        return FileResponse(target)
    raise HTTPException(status_code=404, detail="Page not found")
