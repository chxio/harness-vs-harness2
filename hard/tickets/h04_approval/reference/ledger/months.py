from flask import Blueprint, jsonify

from .core import ApiError, audit, get_workspace, invalid, login_required, month, write
from .db import get_db

bp = Blueprint("months", __name__, url_prefix="/api/workspaces/<int:wid>/months")


def _month(value):
    try:
        return month(value)
    except ValueError as err:
        raise invalid(month=str(err))


@bp.get("")
@login_required
def list_closed(wid):
    get_workspace(wid)
    rows = get_db().execute("SELECT month FROM closed_months WHERE workspace_id = ? ORDER BY month DESC", (wid,))
    return jsonify(items=[row["month"] for row in rows], next=None)


@bp.post("/<value>/close")
@login_required
@write
def close(wid, value):
    get_workspace(wid, "owner")
    value = _month(value)
    if get_db().execute("SELECT 1 FROM expenses WHERE workspace_id = ? AND deleted_at IS NULL AND status = 'pending'"
                        " AND substr(spent_on, 1, 7) = ?", (wid, value)).fetchone():
        raise ApiError("pending_expenses", 409)
    cur = get_db().execute("INSERT OR IGNORE INTO closed_months VALUES (?, ?)", (wid, value))
    if cur.rowcount:
        audit(wid, "month.close", None, after={"month": value})
    return jsonify(month=value, closed=True)


@bp.post("/<value>/reopen")
@login_required
@write
def reopen(wid, value):
    get_workspace(wid, "owner")
    value = _month(value)
    cur = get_db().execute("DELETE FROM closed_months WHERE workspace_id = ? AND month = ?", (wid, value))
    if cur.rowcount:
        audit(wid, "month.reopen", None, before={"month": value})
    return jsonify(month=value, closed=False)
