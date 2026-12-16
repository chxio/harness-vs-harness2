from zoneinfo import ZoneInfo

from flask import Blueprint, g, jsonify

from .core import audit, check_version, get_workspace, login_required, one_of, read_body, read_query, row_id, text, write
from .db import get_db

bp = Blueprint("workspaces", __name__, url_prefix="/api/workspaces")


def zone(value):
    try:
        ZoneInfo(value)
    except Exception:
        raise ValueError("invalid_timezone") from None
    return value


def to_json(row):
    return {"id": row["id"], "name": row["name"], "timezone": row["timezone"],
            "version": row["version"], "role": row["role"], "archived": bool(row["archived"])}


@bp.get("")
@login_required
def list_workspaces():
    archived = read_query(archived=one_of("true", "false")).get("archived") == "true"
    rows = get_db().execute(
        "SELECT w.*, m.role FROM workspaces w JOIN members m ON m.workspace_id = w.id"
        " WHERE m.user_id = ? AND w.archived = ? ORDER BY w.id DESC", (g.user_id, archived)).fetchall()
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


def _set_archived(wid, value, action):
    row = get_workspace(wid, "owner", archived_ok=True)
    if bool(row["archived"]) != value:
        get_db().execute("UPDATE workspaces SET archived = ?, version = version + 1 WHERE id = ?", (value, wid))
        audit(wid, action, wid, {"archived": not value}, {"archived": value})
    return jsonify(to_json(get_workspace(wid)))


@bp.post("/<int:wid>/archive")
@login_required
@write
def archive(wid):
    return _set_archived(wid, True, "workspace.archive")


@bp.post("/<int:wid>/unarchive")
@login_required
@write
def unarchive(wid):
    return _set_archived(wid, False, "workspace.unarchive")


@bp.patch("/<int:wid>")
@login_required
@write
def update(wid):
    row = get_workspace(wid, "owner")
    data = read_body({"version": row_id}, {"name": text(80), "timezone": zone})
    check_version(row, data.pop("version"))
    before = {k: row[k] for k in data}
    if before != data:
        new = {**dict(row), **data}
        get_db().execute("UPDATE workspaces SET name = ?, timezone = ?, version = version + 1 WHERE id = ?",
                         (new["name"], new["timezone"], wid))
        audit(wid, "workspace.update", wid, before, data)
    return jsonify(to_json(get_workspace(wid)))
