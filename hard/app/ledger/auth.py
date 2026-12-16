from flask import Blueprint, current_app, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

from .core import ApiError, read_body
from .db import get_db

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def email(value):
    if not isinstance(value, str) or "@" not in value or len(value) > 200:
        raise ValueError("invalid_email")
    return value.strip().lower()


def password(value):
    if not isinstance(value, str) or not 8 <= len(value) <= 200:
        raise ValueError("invalid_password")
    return value


@bp.post("/register")
def register():
    data = read_body({"email": email, "password": password})
    conn = get_db()
    if conn.execute("SELECT 1 FROM users WHERE email = ?", (data["email"],)).fetchone():
        raise ApiError("email_taken", 409)
    cur = conn.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (
        data["email"], generate_password_hash(data["password"], method=current_app.config["HASH_METHOD"])))
    conn.commit()
    session.clear()
    session["user_id"] = cur.lastrowid
    return jsonify(id=cur.lastrowid, email=data["email"]), 201


@bp.post("/login")
def login():
    data = read_body({"email": email, "password": password})
    user = get_db().execute("SELECT * FROM users WHERE email = ?", (data["email"],)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], data["password"]):
        raise ApiError("bad_login", 401)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(id=user["id"], email=user["email"])


@bp.post("/logout")
def logout():
    session.clear()
    return "", 204
