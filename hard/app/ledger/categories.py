from flask import Blueprint, jsonify

from .core import (
    ApiError, audit, check_version, find, get_workspace, login_required, paginate, read_body, row_id, text,
    timestamp, write,
)
from .db import get_db

bp = Blueprint("categories", __name__, url_prefix="/api/workspaces/<int:wid>/categories")


def to_json(row):
    return {"id": row["id"], "name": row["name"], "version": row["version"]}


def _check_name_free(wid, name, except_id=None):
    rows = get_db().execute("SELECT id, name FROM categories WHERE workspace_id = ? AND deleted_at IS NULL", (wid,))
    if any(r["name"].casefold() == name.casefold() and r["id"] != except_id for r in rows):
        raise ApiError("name_taken", 409)


@bp.get("")
@login_required
def list_categories(wid):
    get_workspace(wid)
    return paginate("categories", "workspace_id = ? AND deleted_at IS NULL", [wid], to_json)


@bp.post("")
@login_required
@write
def create(wid):
    get_workspace(wid, "editor")
    data = read_body({"name": text(60)})
    _check_name_free(wid, data["name"])
    cid = get_db().execute("INSERT INTO categories (workspace_id, name) VALUES (?, ?)", (wid, data["name"])).lastrowid
    audit(wid, "category.create", cid, after=data)
    return jsonify(to_json(find("categories", wid, cid))), 201


@bp.patch("/<int:cid>")
@login_required
@write
def update(wid, cid):
    get_workspace(wid, "editor")
    row = find("categories", wid, cid)
    data = read_body({"version": row_id}, {"name": text(60)})
    check_version(row, data["version"])
    name = data.get("name", row["name"])
    if name != row["name"]:
        _check_name_free(wid, name, except_id=cid)
        get_db().execute("UPDATE categories SET name = ?, version = version + 1 WHERE id = ?", (name, cid))
        audit(wid, "category.update", cid, {"name": row["name"]}, {"name": name})
    return jsonify(to_json(find("categories", wid, cid)))


@bp.delete("/<int:cid>")
@login_required
@write
def delete(wid, cid):
    get_workspace(wid, "editor")
    row = find("categories", wid, cid)
    conn = get_db()
    if conn.execute("SELECT 1 FROM expenses WHERE category_id = ? AND deleted_at IS NULL", (cid,)).fetchone():
        raise ApiError("category_in_use", 409)
    conn.execute("UPDATE categories SET deleted_at = ?, version = version + 1 WHERE id = ?", (timestamp(), cid))
    audit(wid, "category.delete", cid, before={"name": row["name"]})
    return "", 204
