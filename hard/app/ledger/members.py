from flask import Blueprint, jsonify

from .auth import email
from .core import ROLES, ApiError, audit, get_workspace, invalid, login_required, not_found, one_of, read_body, write
from .db import get_db

bp = Blueprint("members", __name__, url_prefix="/api/workspaces/<int:wid>/members")


def find_member(wid, user_id):
    row = get_db().execute(
        "SELECT m.*, u.email FROM members m JOIN users u ON u.id = m.user_id"
        " WHERE m.workspace_id = ? AND m.user_id = ?", (wid, user_id)).fetchone()
    if row is None:
        raise not_found()
    return row


def to_json(row):
    return {"user_id": row["user_id"], "email": row["email"], "role": row["role"]}


def _keep_an_owner(wid, member):
    owners = get_db().execute("SELECT COUNT(*) FROM members WHERE workspace_id = ? AND role = 'owner'",
                              (wid,)).fetchone()[0]
    if member["role"] == "owner" and owners == 1:
        raise ApiError("last_owner", 409)


@bp.get("")
@login_required
def list_members(wid):
    get_workspace(wid)
    rows = get_db().execute(
        "SELECT m.*, u.email FROM members m JOIN users u ON u.id = m.user_id"
        " WHERE m.workspace_id = ? ORDER BY m.user_id DESC", (wid,)).fetchall()
    return jsonify(items=[to_json(row) for row in rows], next=None)


@bp.post("")
@login_required
@write
def add(wid):
    get_workspace(wid, "owner")
    data = read_body({"email": email, "role": one_of(*ROLES)})
    conn = get_db()
    user = conn.execute("SELECT id FROM users WHERE email = ?", (data["email"],)).fetchone()
    if user is None:
        raise invalid(email="not_found")
    if conn.execute("SELECT 1 FROM members WHERE workspace_id = ? AND user_id = ?", (wid, user["id"])).fetchone():
        raise ApiError("already_member", 409)
    conn.execute("INSERT INTO members VALUES (?, ?, ?)", (wid, user["id"], data["role"]))
    audit(wid, "member.create", user["id"], after={"role": data["role"]})
    return jsonify(to_json(find_member(wid, user["id"]))), 201


@bp.patch("/<int:user_id>")
@login_required
@write
def update(wid, user_id):
    get_workspace(wid, "owner")
    member = find_member(wid, user_id)
    role = read_body({"role": one_of(*ROLES)})["role"]
    if role != member["role"]:
        _keep_an_owner(wid, member)
        get_db().execute("UPDATE members SET role = ? WHERE workspace_id = ? AND user_id = ?", (role, wid, user_id))
        audit(wid, "member.update", user_id, {"role": member["role"]}, {"role": role})
    return jsonify(to_json(find_member(wid, user_id)))


@bp.delete("/<int:user_id>")
@login_required
@write
def remove(wid, user_id):
    get_workspace(wid, "owner")
    member = find_member(wid, user_id)
    _keep_an_owner(wid, member)
    get_db().execute("DELETE FROM members WHERE workspace_id = ? AND user_id = ?", (wid, user_id))
    audit(wid, "member.delete", user_id, before={"role": member["role"]})
    return "", 204
