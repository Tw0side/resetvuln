"""Harborline Operations Hub — intentionally vulnerable training application.

WARNING: This application contains deliberate security flaws for education:

  * Reflected XSS in /search (the `q` parameter is rendered with |safe).
  * The session cookie is readable by JavaScript (SESSION_COOKIE_HTTPONLY=False).
  * /reset-password trusts the session cookie alone: no current-password check,
    no CSRF token, no email confirmation, no re-authentication.

Never deploy this code, or patterns copied from it, to a real environment.
See README.md for the full attack chain and warnings.
"""

from __future__ import annotations

import os
import re
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import (
    Flask,
    abort,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from content import SEED_ARTICLES, SEED_USERS

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR.parent / "data" / "portal.db"

SIGN_IN_NOTICES = {
    "signed-out": "You've been signed out. See you next shift.",
    "password-updated": "Password updated. Sign in with your new password.",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    email            TEXT NOT NULL UNIQUE,
    display_name     TEXT NOT NULL,
    role             TEXT NOT NULL,
    team             TEXT NOT NULL,
    location         TEXT NOT NULL,
    employee_id      TEXT NOT NULL,
    joined           TEXT NOT NULL,
    initials         TEXT NOT NULL,
    password_hash    TEXT NOT NULL,
    session_version  INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS articles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    category    TEXT NOT NULL,
    summary     TEXT NOT NULL,
    body        TEXT NOT NULL,
    owner       TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    read_time   TEXT NOT NULL
);
"""


def init_db(path: str) -> None:
    """Create the SQLite schema and seed it on first start."""
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA)

        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            for user in SEED_USERS:
                conn.execute(
                    """
                    INSERT INTO users (
                        email, display_name, role, team, location, employee_id,
                        joined, initials, password_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["email"],
                        user["display_name"],
                        user["role"],
                        user["team"],
                        user["location"],
                        user["employee_id"],
                        user["joined"],
                        user["initials"],
                        generate_password_hash(user["password"]),
                    ),
                )

        if conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0] == 0:
            for article in SEED_ARTICLES:
                conn.execute(
                    """
                    INSERT INTO articles (
                        title, category, summary, body, owner, updated_at, read_time
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        article["title"],
                        article["category"],
                        article["summary"],
                        article["body"],
                        article["owner"],
                        article["updated_at"],
                        article["read_time"],
                    ),
                )

        conn.commit()
    finally:
        conn.close()


def create_app() -> Flask:
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY", "harborline-training-only-signing-key-change-me"
        ),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", str(DEFAULT_DB_PATH)),
        SESSION_COOKIE_NAME="harborline_session",
        # VULNERABLE BY DESIGN: JavaScript can read the session cookie.
        SESSION_COOKIE_HTTPONLY=False,
        # Defaults for HTTPS (e.g. behind the Cloudflare tunnel). Over plain
        # HTTP on a LAN address these are tightened below per request, since
        # browsers drop Secure cookies sent over a non-HTTPS, non-localhost
        # origin, which made sign-in look broken.
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        # Keep the signed cookie stable across refreshes; it is only reissued
        # when the session actually changes (sign-in, sign-out, reset).
        SESSION_REFRESH_EACH_REQUEST=False,
    )
    app.json.sort_keys = False

    @app.before_request
    def configure_cookie_policy() -> None:
        forwarded = request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip()
        secure = request.is_secure or forwarded.lower() == "https"
        app.config["SESSION_COOKIE_SECURE"] = secure
        app.config["SESSION_COOKIE_SAMESITE"] = "None" if secure else "Lax"

    init_db(app.config["DATABASE_PATH"])

    # ------------------------------------------------------------------ db ---
    def get_db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE_PATH"], timeout=5)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc: BaseException | None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    # --------------------------------------------------------------- auth ---
    def safe_next(target: str | None) -> bool:
        """Only allow same-site absolute paths as post-login destinations."""
        if not target:
            return False
        parsed = urlparse(target)
        return (
            not parsed.scheme
            and not parsed.netloc
            and target.startswith("/")
            and not target.startswith("//")
            and "\\" not in target
        )

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                destination = request.full_path.rstrip("?") if request.method == "GET" else ""
                return redirect(url_for("login", next=destination) if destination else url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    @app.before_request
    def load_current_user() -> None:
        g.user = None
        user_id = session.get("user_id")
        if user_id is None:
            return

        row = get_db().execute(
            """
            SELECT id, email, display_name, role, team, location, employee_id,
                   joined, initials, session_version
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

        if row is None or session.get("session_version") != row["session_version"]:
            session.clear()
            return

        g.user = row

    @app.context_processor
    def inject_template_globals() -> dict:
        return {"user": getattr(g, "user", None)}

    @app.after_request
    def baseline_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response

    # ------------------------------------------------------------- routes ---
    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.get("/")
    def index():
        return redirect(url_for("search"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user is not None and request.method == "GET":
            return redirect(url_for("search"))

        next_url = request.values.get("next", "")
        error = None
        email = ""

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            row = get_db().execute(
                "SELECT * FROM users WHERE lower(email) = ?", (email,)
            ).fetchone()

            if row is not None and check_password_hash(row["password_hash"], password):
                session.clear()
                session.permanent = True
                session["user_id"] = row["id"]
                session["session_version"] = row["session_version"]
                destination = next_url if safe_next(next_url) else url_for("search")
                return redirect(destination)

            error = "We couldn't sign you in with those details. Check your email and password and try again."

        return render_template(
            "login.html",
            error=error,
            notice=None,
            email=email,
            next_url=next_url,
        )

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user is not None and request.method == "GET":
            return redirect(url_for("search"))

        error = None
        display_name = ""
        email = ""

        if request.method == "POST":
            display_name = request.form.get("display_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not display_name or len(display_name) > 80:
                error = "Enter your name (up to 80 characters)."
            elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
                error = "Enter a valid email address."
            elif len(password) < 8:
                error = "Choose a password with at least 8 characters."
            elif len(password) > 128:
                error = "Keep your password to 128 characters or fewer."
            elif password != confirm_password:
                error = "The two passwords don't match. Try again."
            else:
                db = get_db()
                existing = db.execute(
                    "SELECT 1 FROM users WHERE lower(email) = ?", (email,)
                ).fetchone()
                if existing is not None:
                    error = "An account with that email already exists. Try signing in instead."
                else:
                    initials = "".join(
                        part[0].upper() for part in display_name.split()[:2]
                    ) or "HL"
                    cursor = db.execute(
                        """
                        INSERT INTO users (
                            email, display_name, role, team, location, employee_id,
                            joined, initials, password_hash, session_version
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                        """,
                        (
                            email,
                            display_name,
                            "Operations Associate",
                            "Regional Dispatch",
                            "Portland, OR",
                            "PENDING",
                            datetime.now().strftime("%B %Y"),
                            initials,
                            generate_password_hash(password),
                        ),
                    )
                    user_id = cursor.lastrowid
                    db.execute(
                        "UPDATE users SET employee_id = ? WHERE id = ?",
                        (f"HL-{1000 + user_id:04d}", user_id),
                    )
                    db.commit()

                    row = db.execute(
                        "SELECT * FROM users WHERE id = ?", (user_id,)
                    ).fetchone()
                    session.clear()
                    session.permanent = True
                    session["user_id"] = row["id"]
                    session["session_version"] = row["session_version"]
                    return redirect(url_for("search"))

        return render_template(
            "register.html",
            error=error,
            display_name=display_name,
            email=email,
        )

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login", notice="signed-out"))

    def build_results(raw_query: str):
        db = get_db()
        if not raw_query.strip():
            return db.execute(
                """
                SELECT id, title, category, summary, updated_at, read_time
                FROM articles ORDER BY updated_at DESC
                """
            ).fetchall()

        like = f"%{raw_query.strip()}%"
        return db.execute(
            """
            SELECT id, title, category, summary, updated_at, read_time
            FROM articles
            WHERE title LIKE ? OR summary LIKE ? OR body LIKE ? OR category LIKE ?
            ORDER BY
                CASE WHEN title LIKE ? THEN 0 ELSE 1 END,
                updated_at DESC
            """,
            (like, like, like, like, like),
        ).fetchall()

    @app.get("/search")
    def search():
        # VULNERABLE BY DESIGN: raw `q` is handed to the template, where it is
        # rendered with |safe so the handbook can show the user's phrase.
        raw_query = request.args.get("q", "")
        results = build_results(raw_query)
        return render_template("search.html", q=raw_query, results=results)

    @app.get("/docs/<int:doc_id>")
    def document(doc_id: int):
        db = get_db()
        article = db.execute(
            "SELECT * FROM articles WHERE id = ?", (doc_id,)
        ).fetchone()
        if article is None:
            abort(404)

        related = db.execute(
            """
            SELECT id, title, category
            FROM articles
            WHERE category = ? AND id != ?
            ORDER BY updated_at DESC
            LIMIT 3
            """,
            (article["category"], article["id"]),
        ).fetchall()
        return render_template("document.html", article=article, related=related)

    @app.get("/profile")
    @login_required
    def profile():
        return render_template("profile.html", error=None)

    @app.post("/reset-password")
    def reset_password():
        """Set a new password for whoever owns the current session.

        VULNERABLE BY DESIGN: possession of the session cookie is the only
        check. There is no current-password check, CSRF token, email loop, or
        recent-login requirement.
        """
        wants_json = request.is_json or request.accept_mimetypes.best == "application/json"

        def fail(message: str, status: int):
            if wants_json:
                return jsonify(ok=False, error=message), status
            return render_template("profile.html", error=message), status

        if g.user is None:
            message = "Your session has ended. Sign in again to update your password."
            if wants_json:
                return jsonify(ok=False, error=message), 401
            return (
                render_template(
                    "error.html",
                    code=401,
                    title="Sign in required",
                    message=message,
                ),
                401,
            )

        payload = request.get_json(silent=True) if request.is_json else request.form
        if not isinstance(payload, dict) and not hasattr(payload, "get"):
            payload = {}

        new_password = payload.get("new_password", "")
        confirm_password = payload.get("confirm_password")
        if not isinstance(new_password, str):
            new_password = ""
        if confirm_password is not None and not isinstance(confirm_password, str):
            confirm_password = ""

        if len(new_password) < 8:
            return fail("Choose a password with at least 8 characters.", 400)
        if len(new_password) > 128:
            return fail("Keep your new password to 128 characters or fewer.", 400)
        if confirm_password is not None and confirm_password != new_password:
            return fail("The two passwords don't match. Try again.", 400)

        db = get_db()
        db.execute(
            """
            UPDATE users
            SET password_hash = ?, session_version = session_version + 1
            WHERE id = ?
            """,
            (generate_password_hash(new_password), g.user["id"]),
        )
        db.commit()

        # End every active session, including this one. The new password is
        # now the only way back in.
        session.clear()

        if wants_json:
            return (
                jsonify(
                    ok=True,
                    message="Password updated. Sign in again with your new password.",
                ),
                200,
            )

        return render_template(
            "login.html",
            error=None,
            notice=SIGN_IN_NOTICES["password-updated"],
            email="",
            next_url="",
        )

    @app.get("/safety")
    def safety():
        return render_template("safety.html")

    @app.errorhandler(404)
    def not_found(_error):
        return (
            render_template(
                "error.html",
                code=404,
                title="Page not found",
                message="The page you were looking for may have moved, or the link may be out of date.",
            ),
            404,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8080")),
        debug=False,
        use_reloader=False,
    )
