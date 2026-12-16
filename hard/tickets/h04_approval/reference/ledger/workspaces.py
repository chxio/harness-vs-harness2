from zoneinfo import ZoneInfo

from flask import Blueprint, g, jsonify

from .core import audit, check_version, format_money, get_workspace, login_required, money, read_body, row_id, text, write
from .db import get_db

bp = Blueprint("workspaces", __name__, url_prefix="/api/workspaces")


def zone(value):
    try:
        ZoneInfo(value)
    except Exception:
        raise ValueError("invalid_timezone") from None
    return value


def limit(value):
    return None if value is None else money(value)


def to_json(row):
    return {"id": row["id"], "name": row["name"], "timezone": row["timezone"],
            "version": row["version"],
            "approval_limit": None if row["approval_limit"] is None else format_money(row["approval_limit"]), "role": row["role"]}


@bp.get("")
@login_required
def list_workspaces():
    rows = get_db().execute(
        "SELECT w.*, m.role FROM workspaces w JOIN members m ON m.workspace_id = w.id"
        " WHERE m.user_id = ? ORDER BY w.id DESC", (g.user_id,)).fetchall()
    return jsonify(items=[to_json(row) for row in rows], next=None)


@bp.post("")
@login_required
@write
def create():
    data = read_body({"name": text(80)}, {"timezone": zone})
    conn = get_db()
    wid = conn.execute("INSERT INTO workspaces (name, timezone) VALUES (?, ?)",
                       (data["name"], data.get("timezone", "Asia/Kolkata"))).lastrowid
    conn.execute("INSERT INTO members VALUES (?, ?, 'owner')", (wid, g.user_id))
    audit(wid, "workspace.create", wid, after=data)
    return jsonify(to_json(get_workspace(wid))), 201


@bp.get("/<int:wid>")
@login_required
def get_one(wid):
    return jsonify(to_json(get_workspace(wid)))


@bp.patch("/<int:wid>")
@login_required
@write
def update(wid):
    row = get_workspace(wid, "owner")
    data = read_body({"version": row_id}, {"name": text(80), "timezone": zone, "approval_limit": limit})
    check_version(row, data.pop("version"))
    before = {k: row[k] for k in data}
    if before != data:
        new = {**dict(row), **data}
        get_db().execute("UPDATE workspaces SET name = ?, timezone = ?, approval_limit = ?, version = version + 1 WHERE id = ?",
                         (new["name"], new["timezone"], new["approval_limit"], wid))
        audit(wid, "workspace.update", wid, before, data)
    return jsonify(to_json(get_workspace(wid)))
