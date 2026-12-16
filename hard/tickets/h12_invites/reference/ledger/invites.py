import hashlib
import secrets
from datetime import timedelta, timezone

from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db
from .auth import email
from .core import ROLES
from .workspaces import to_json as workspace_json

bp = Blueprint("invites", __name__, url_prefix="/api/workspaces/<int:wid>/invites")
accept_bp = Blueprint("accept", __name__)


def to_json(row):
    return {k: row[k] for k in ("id", "email", "role", "expires_at")}


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def close(row):
    get_db().execute("UPDATE invites SET deleted_at = ? WHERE id = ?", (timestamp(), row["id"]))


@bp.get("")
@login_required
def list_invites(wid):
    get_workspace(wid, "owner")
    return paginate("invites", "workspace_id = ? AND deleted_at IS NULL AND expires_at > ?", [wid, timestamp()], to_json)


@bp.post("")
@login_required
@write
def create(wid):
    get_workspace(wid, "owner")
    data, conn = read_body({"email": email, "role": one_of(*ROLES)}), get_db()
    if conn.execute("SELECT 1 FROM members m JOIN users u ON u.id = m.user_id WHERE m.workspace_id = ? AND u.email = ?",
                    (wid, data["email"])).fetchone():
        raise ApiError("already_member", 409)
    for old in conn.execute("SELECT * FROM invites WHERE workspace_id = ? AND email = ? AND deleted_at IS NULL", (wid, data["email"])).fetchall():
        close(old)
        audit(wid, "invite.delete", old["id"], before=to_json(old))
    token = secrets.token_urlsafe(32)
    expires = (now().astimezone(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    iid = conn.execute("INSERT INTO invites (workspace_id, email, role, token_hash, expires_at) VALUES (?, ?, ?, ?, ?)",
                       (wid, data["email"], data["role"], digest(token), expires)).lastrowid
    audit(wid, "invite.create", iid, after=data)
    return jsonify(token=token, **to_json(find("invites", wid, iid))), 201


@bp.delete("/<int:iid>")
@login_required
@write
def delete(wid, iid):
    get_workspace(wid, "owner")
    row = find("invites", wid, iid)
    close(row)
    audit(wid, "invite.delete", iid, before=to_json(row))
    return "", 204


def secret(value):
    if not isinstance(value, str):
        raise ValueError("invalid_text")
    return value


@accept_bp.post("/api/invites/accept")
@login_required
@write
def accept():
    token, conn = read_body({"token": secret})["token"], get_db()
    row = conn.execute("SELECT i.* FROM invites i JOIN users u ON u.email = i.email WHERE i.token_hash = ? AND u.id = ?"
                       " AND i.deleted_at IS NULL AND i.expires_at > ?", (digest(token), g.user_id, timestamp())).fetchone()
    if row is None:
        raise ApiError("invalid_invite", 404)
    wid = row["workspace_id"]
    if conn.execute("SELECT 1 FROM members WHERE workspace_id = ? AND user_id = ?", (wid, g.user_id)).fetchone():
        raise ApiError("already_member", 409)
    conn.execute("INSERT INTO members VALUES (?, ?, ?)", (wid, g.user_id, row["role"]))
    close(row)
    audit(wid, "invite.delete", row["id"], before=to_json(row))
    audit(wid, "member.create", g.user_id, after={"role": row["role"]})
    return jsonify(workspace_json(get_workspace(wid)))
