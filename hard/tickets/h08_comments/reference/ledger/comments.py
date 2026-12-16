from datetime import datetime, timedelta, timezone

from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db

bp = Blueprint("comments", __name__, url_prefix="/api/workspaces/<int:wid>/expenses/<int:eid>/comments")


def to_json(row):
    return {"id": row["id"], "text": row["text"], "author_id": row["author_id"], "created_at": row["created_at"],
            "edited": row["version"] > 1, "version": row["version"]}


def get_comment(wid, eid, cid):
    find("expenses", wid, eid)
    row = find("comments", wid, cid)
    if row["expense_id"] != eid:
        raise not_found()
    return row


@bp.get("")
@login_required
def list_comments(wid, eid):
    get_workspace(wid)
    find("expenses", wid, eid)
    return paginate("comments", "expense_id = ? AND deleted_at IS NULL", [eid], to_json)


@bp.post("")
@login_required
@write
def create(wid, eid):
    get_workspace(wid)
    find("expenses", wid, eid)
    data = read_body({"text": text(1000)})
    cid = get_db().execute("INSERT INTO comments (workspace_id, expense_id, author_id, text, created_at) VALUES (?, ?, ?, ?, ?)",
                           (wid, eid, g.user_id, data["text"], timestamp())).lastrowid
    audit(wid, "comment.create", cid, after=data)
    return jsonify(to_json(find("comments", wid, cid))), 201


@bp.patch("/<int:cid>")
@login_required
@write
def update(wid, eid, cid):
    get_workspace(wid)
    row = get_comment(wid, eid, cid)
    if row["author_id"] != g.user_id:
        raise ApiError("forbidden", 403)
    data = read_body({"version": row_id}, {"text": text(1000)})
    check_version(row, data["version"])
    written = datetime.strptime(row["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if now() - written > timedelta(minutes=15):
        raise ApiError("too_late", 409)
    if data.get("text", row["text"]) != row["text"]:
        get_db().execute("UPDATE comments SET text = ?, version = version + 1 WHERE id = ?", (data["text"], cid))
        audit(wid, "comment.update", cid, {"text": row["text"]}, {"text": data["text"]})
    return jsonify(to_json(find("comments", wid, cid)))


@bp.delete("/<int:cid>")
@login_required
@write
def delete(wid, eid, cid):
    workspace = get_workspace(wid)
    row = get_comment(wid, eid, cid)
    if row["author_id"] != g.user_id and workspace["role"] != "owner":
        raise ApiError("forbidden", 403)
    get_db().execute("UPDATE comments SET deleted_at = ?, version = version + 1 WHERE id = ?", (timestamp(), cid))
    audit(wid, "comment.delete", cid, before={"text": row["text"]})
    return "", 204
