from flask import Blueprint, jsonify

from .core import (
    ApiError, audit, check_version, find, get_workspace, invalid, login_required, paginate, read_body, row_id, text,
    timestamp, write,
)
from .db import get_db

bp = Blueprint("categories", __name__, url_prefix="/api/workspaces/<int:wid>/categories")


def to_json(row):
    return {"id": row["id"], "name": row["name"], "parent_id": row["parent_id"], "version": row["version"]}


def parent(value):
    return None if value is None else row_id(value)


def children(wid):
    """Map each category id (None for the top) to the ids directly below it."""
    out = {}
    for row in get_db().execute("SELECT id, parent_id FROM categories WHERE workspace_id = ? AND deleted_at IS NULL", (wid,)):
        out.setdefault(row["parent_id"], []).append(row["id"])
    return out


def below(tree, cid):
    """This category and everything under it."""
    return [cid] + [x for child in tree.get(cid, []) for x in below(tree, child)]


def _check_parent(wid, parent_id, cid=None):
    if parent_id is None:
        return
    try:
        row, level = find("categories", wid, parent_id), 1
    except ApiError:
        raise invalid(parent_id="not_found")
    tree = children(wid)
    if cid is not None and parent_id in below(tree, cid):
        raise invalid(parent_id="cycle")
    while row["parent_id"] is not None:
        row, level = find("categories", wid, row["parent_id"]), level + 1

    def height(x):
        return 1 + max((height(c) for c in tree.get(x, [])), default=0)
    if level + (height(cid) if cid is not None else 1) > 3:
        raise invalid(parent_id="too_deep")


def _check_name_free(wid, name, parent_id, except_id=None):
    rows = get_db().execute("SELECT id, name, parent_id FROM categories WHERE workspace_id = ? AND deleted_at IS NULL", (wid,))
    if any(r["name"].casefold() == name.casefold() and r["id"] != except_id and r["parent_id"] == parent_id for r in rows):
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
    data = {"parent_id": None, **read_body({"name": text(60)}, {"parent_id": parent})}
    _check_parent(wid, data["parent_id"])
    _check_name_free(wid, data["name"], data["parent_id"])
    cid = get_db().execute("INSERT INTO categories (workspace_id, name, parent_id) VALUES (?, ?, ?)",
                           (wid, data["name"], data["parent_id"])).lastrowid
    audit(wid, "category.create", cid, after=data)
    return jsonify(to_json(find("categories", wid, cid))), 201


@bp.patch("/<int:cid>")
@login_required
@write
def update(wid, cid):
    get_workspace(wid, "editor")
    row = find("categories", wid, cid)
    data = read_body({"version": row_id}, {"name": text(60), "parent_id": parent})
    check_version(row, data.pop("version"))
    before = {"name": row["name"], "parent_id": row["parent_id"]}
    after = {**before, **data}
    if after != before:
        _check_parent(wid, after["parent_id"], cid)
        _check_name_free(wid, after["name"], after["parent_id"], except_id=cid)
        get_db().execute("UPDATE categories SET name = ?, parent_id = ?, version = version + 1 WHERE id = ?",
                         (after["name"], after["parent_id"], cid))
        audit(wid, "category.update", cid, before, after)
    return jsonify(to_json(find("categories", wid, cid)))


@bp.delete("/<int:cid>")
@login_required
@write
def delete(wid, cid):
    get_workspace(wid, "editor")
    row = find("categories", wid, cid)
    conn = get_db()
    if children(wid).get(cid):
        raise ApiError("has_children", 409)
    if conn.execute("SELECT 1 FROM expenses WHERE category_id = ? AND deleted_at IS NULL", (cid,)).fetchone():
        raise ApiError("category_in_use", 409)
    conn.execute("UPDATE categories SET deleted_at = ?, version = version + 1 WHERE id = ?", (timestamp(), cid))
    audit(wid, "category.delete", cid, before={"name": row["name"]})
    return "", 204
