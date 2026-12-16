"""Shared helpers. docs/CONVENTIONS.md explains the rules behind them."""
import hashlib
import json
import re
import unicodedata
from datetime import date, datetime, timezone
from functools import wraps
from zoneinfo import ZoneInfo

from flask import current_app, g, jsonify, make_response, request, session

from .db import get_db

ROLES = ("viewer", "editor", "owner")


# ---- errors ----------------------------------------------------------------

class ApiError(Exception):
    def __init__(self, code, status=400, fields=None):
        super().__init__(code)
        self.code, self.status, self.fields = code, status, fields


def invalid(**fields):
    return ApiError("invalid", 400, fields)


def not_found():
    return ApiError("not_found", 404)


def init_app(app):
    @app.errorhandler(ApiError)
    def handle(err):
        body = {"code": err.code}
        if err.fields:
            body["fields"] = err.fields
        return jsonify(error=body), err.status


# ---- time ------------------------------------------------------------------

def system_clock():
    return datetime.now(timezone.utc)


def now():
    return current_app.config["CLOCK"]()


def timestamp():
    return now().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today(workspace):
    return now().astimezone(ZoneInfo(workspace["timezone"])).date()


# ---- field parsers: return the stored value or raise ValueError(code) ------

def text(limit=200):
    def parse(value):
        if not isinstance(value, str):
            raise ValueError("invalid_text")
        value = " ".join(unicodedata.normalize("NFC", value).split())
        if not value or len(value) > limit:
            raise ValueError("invalid_text")
        return value
    return parse


def money(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,2})?", value):
        raise ValueError("invalid_amount")
    rupees, _, paise = value.partition(".")
    total = int(rupees) * 100 + int(paise.ljust(2, "0"))
    if total == 0:
        raise ValueError("invalid_amount")
    return total


def format_money(paise):
    sign = "-" if paise < 0 else ""
    return f"{sign}{abs(paise) // 100}.{abs(paise) % 100:02d}"


def day(value):
    try:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("invalid_date") from None


def month(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value):
        raise ValueError("invalid_month")
    return value


def whole(low, high):
    def parse(value):
        if type(value) is not int or not low <= value <= high:
            raise ValueError("invalid_number")
        return value
    return parse


def one_of(*choices):
    def parse(value):
        if not isinstance(value, str) or value not in choices:
            raise ValueError("invalid_choice")
        return value
    return parse


row_id = whole(1, 2**53)


def _read(data, required, optional):
    out, bad = {}, {name: "unknown" for name in data if name not in required and name not in optional}
    for name, parse in {**required, **optional}.items():
        if name not in data:
            if name in required:
                bad[name] = "required"
            continue
        try:
            out[name] = parse(data[name])
        except ValueError as err:
            bad[name] = str(err)
    if bad:
        raise ApiError("invalid", 400, bad)
    return out


def read_body(required=None, optional=None):
    """Parse the JSON body. Reports every bad field at once."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("invalid_json")
    return _read(data, required or {}, optional or {})


def read_query(**optional):
    """Parse query parameters. `limit` and `after` belong to paginate()."""
    data = {k: v for k, v in request.args.items() if k not in ("limit", "after")}
    return _read(data, {}, optional)


# ---- access ----------------------------------------------------------------

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            raise ApiError("login_required", 401)
        g.user_id = session["user_id"]
        return view(*args, **kwargs)
    return wrapped


def get_workspace(wid, role="viewer", archived_ok=False):
    """The workspace, if the signed-in user is a member with at least this role.
    Asking for more than viewer means a change, which an archived workspace refuses."""
    row = get_db().execute(
        "SELECT w.*, m.role FROM workspaces w JOIN members m ON m.workspace_id = w.id"
        " WHERE w.id = ? AND m.user_id = ?", (wid, g.user_id)).fetchone()
    if row is None:
        raise not_found()
    if ROLES.index(row["role"]) < ROLES.index(role):
        raise ApiError("forbidden", 403)
    if role != "viewer" and row["archived"] and not archived_ok:
        raise ApiError("archived", 409)
    return row


def find(table, wid, entity_id):
    row = get_db().execute(
        f"SELECT * FROM {table} WHERE id = ? AND workspace_id = ? AND deleted_at IS NULL",
        (entity_id, wid)).fetchone()
    if row is None:
        raise not_found()
    return row


# ---- writes ----------------------------------------------------------------

def write(view):
    """One transaction per request, with Idempotency-Key support."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        conn, key = get_db(), request.headers.get("Idempotency-Key")
        digest = hashlib.sha256(
            f"{request.method} {request.path}\n".encode() + request.get_data()).hexdigest()
        conn.execute("BEGIN IMMEDIATE")
        try:
            if key:
                seen = conn.execute("SELECT * FROM idempotency_keys WHERE user_id = ? AND key = ?",
                                    (g.user_id, key)).fetchone()
                if seen:
                    if seen["request_hash"] != digest:
                        raise ApiError("key_reused", 409)
                    conn.rollback()
                    return current_app.response_class(
                        seen["response"], seen["status"], mimetype="application/json")
            response = make_response(view(*args, **kwargs))
            if key:
                conn.execute("INSERT INTO idempotency_keys VALUES (?, ?, ?, ?, ?)",
                             (g.user_id, key, digest, response.status_code, response.get_data(as_text=True)))
            conn.commit()
            return response
        except BaseException:
            conn.rollback()
            raise
    return wrapped


def audit(wid, action, entity_id, before=None, after=None):
    """Log a change. `before` and `after` are dicts; only fields that differ are kept."""
    before, after = before or {}, after or {}
    changes = {k: [before.get(k), after.get(k)] for k in sorted({*before, *after})
               if before.get(k) != after.get(k)}
    get_db().execute(
        "INSERT INTO audit_log (workspace_id, user_id, action, entity_id, changes, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (wid, g.user_id, action, entity_id, json.dumps(changes), timestamp()))


def emit(wid, name, entity_id):
    get_db().execute("INSERT INTO outbox (workspace_id, name, entity_id, created_at) VALUES (?, ?, ?, ?)",
                     (wid, name, entity_id, timestamp()))


def check_version(row, version):
    if row["version"] != version:
        raise ApiError("conflict", 409)


def check_open(wid, *days):
    """Raise month_closed if any of these dates is in a closed month."""
    for value in days:
        if get_db().execute("SELECT 1 FROM closed_months WHERE workspace_id = ? AND month = ?",
                            (wid, value[:7])).fetchone():
            raise ApiError("month_closed", 409)


# ---- lists -----------------------------------------------------------------

def paginate(table, where, params, to_json):
    """Newest first. `?limit=` is 1 to 200 (default 50) and `?after=` is the cursor from `next`."""
    bad, values = {}, {"limit": 50, "after": None}
    for name, high in (("limit", 200), ("after", 2**53)):
        raw = request.args.get(name)
        if raw is not None:
            if not re.fullmatch(r"[0-9]{1,16}", raw) or not 1 <= int(raw) <= high:
                bad[name] = "invalid_number"
            else:
                values[name] = int(raw)
    if bad:
        raise ApiError("invalid", 400, bad)
    if values["after"]:
        where, params = f"({where}) AND id < ?", [*params, values["after"]]
    rows = get_db().execute(f"SELECT * FROM {table} WHERE {where} ORDER BY id DESC LIMIT ?",
                            [*params, values["limit"] + 1]).fetchall()
    more = len(rows) > values["limit"]
    rows = rows[:values["limit"]]
    return jsonify(items=[to_json(row) for row in rows], next=rows[-1]["id"] if more else None)
