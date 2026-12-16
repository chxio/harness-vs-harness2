from flask import Blueprint, jsonify

from .core import audit, get_workspace, invalid, login_required, month, write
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
