from datetime import timedelta, timezone

from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db
from .expenses import _check, _values, to_json

bp = Blueprint("trash", __name__, url_prefix="/api/workspaces/<int:wid>")


def oldest():
    return (now().astimezone(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")


@bp.get("/trash")
@login_required
def trash(wid):
    get_workspace(wid)
    return paginate("expenses", "workspace_id = ? AND deleted_at >= ?", [wid, oldest()],
                    lambda row: {**to_json(row), "deleted_at": row["deleted_at"]})


@bp.post("/expenses/<int:eid>/restore")
@login_required
@write
def restore(wid, eid):
    workspace = get_workspace(wid, "editor")
    row = get_db().execute("SELECT * FROM expenses WHERE id = ? AND workspace_id = ?", (eid, wid)).fetchone()
    if row is None:
        raise not_found()
    data = read_body({}, {"category_id": row_id})
    if row["deleted_at"] is None:
        raise ApiError("not_deleted", 409)
    if row["deleted_at"] < oldest():
        raise ApiError("too_old", 409)
    _check(workspace, data)
    cid = data.get("category_id", row["category_id"])
    try:
        find("categories", wid, cid)
    except ApiError:
        raise ApiError("category_gone", 409)
    check_open(wid, row["spent_on"])
    get_db().execute("UPDATE expenses SET deleted_at = NULL, category_id = ?, version = version + 1 WHERE id = ?", (cid, eid))
    after = find("expenses", wid, eid)
    audit(wid, "expense.restore", eid, after=_values(after))
    emit(wid, "expense.restore", eid)
    return jsonify(to_json(after))
