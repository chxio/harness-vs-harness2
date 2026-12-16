import sqlite3
from functools import wraps

from flask import Blueprint, g, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .errors import ApiError
from .validation import json_body

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            raise ApiError("login_required", "Log in first", 401)
        g.user_id = session["user_id"]
        return view(*args, **kwargs)

    return wrapped


def _credentials():
    data = json_body()
    email, password = data.get("email"), data.get("password")
    if not isinstance(email, str) or "@" not in email:
        raise ApiError("invalid_email", "Enter a valid email")
    if not isinstance(password, str) or len(password) < 8:
        raise ApiError("invalid_password", "Password needs at least 8 characters")
    return email.strip().lower(), password


@bp.post("/register")
def register():
    email, password = _credentials()
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email, generate_password_hash(password, method="pbkdf2:sha256")),
        )
    except sqlite3.IntegrityError:
        raise ApiError("email_taken", "That email is already registered", 409)
    conn.commit()
    session.clear()
    session["user_id"] = cur.lastrowid
    return jsonify(email=email), 201


@bp.post("/login")
def login():
    email, password = _credentials()
    user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        raise ApiError("bad_login", "Wrong email or password", 401)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(email=email)


@bp.post("/logout")
def logout():
    session.clear()
    return "", 204
