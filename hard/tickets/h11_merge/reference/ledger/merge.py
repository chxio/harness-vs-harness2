from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db
from .categories import to_json
from .expenses import _values

bp = Blueprint("merge", __name__, url_prefix="/api/workspaces/<int:wid>/categories/<int:cid>/merge")


@bp.post("")
@login_required
@write
def merge(wid, cid):
    get_workspace(wid, "editor")
    row, conn = find("categories", wid, cid), get_db()
    data = read_body({"version": row_id, "into": row_id})
    check_version(row, data["version"])
    if data["into"] == cid:
        raise invalid(into="same_category")
    try:
        target = find("categories", wid, data["into"])
    except ApiError:
        raise invalid(into="not_found")
    live = conn.execute("SELECT * FROM expenses WHERE category_id = ? AND deleted_at IS NULL ORDER BY id", (cid,)).fetchall()
    check_open(wid, *[e["spent_on"] for e in live])
    conn.execute("UPDATE expenses SET category_id = ?, version = version + (deleted_at IS NULL) WHERE category_id = ?", (target["id"], cid))
    for e in live:
        audit(wid, "expense.update", e["id"], _values(e), {**_values(e), "category_id": target["id"]})
        emit(wid, "expense.update", e["id"])
    conn.execute("UPDATE categories SET deleted_at = ?, version = version + 1 WHERE id = ?", (timestamp(), cid))
    audit(wid, "category.delete", cid, before={"name": row["name"]})
    return jsonify(to_json(target))
