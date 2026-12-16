from flask import Blueprint, jsonify

from .core import format_money, get_workspace, login_required, month, read_query, today
from .db import get_db

bp = Blueprint("reports", __name__, url_prefix="/api/workspaces/<int:wid>/reports")


@bp.get("/summary")
@login_required
def summary(wid):
    """Spending per category in one month (default: the current one), by category name."""
    workspace = get_workspace(wid)
    chosen = read_query(month=month).get("month", today(workspace).isoformat()[:7])
    rows = get_db().execute(
        "SELECT c.id, c.name, SUM(e.amount_paise) AS total, COUNT(*) AS count"
        " FROM expenses e JOIN categories c ON c.id = e.category_id"
        " WHERE e.workspace_id = ? AND e.deleted_at IS NULL AND e.status = 'approved' AND substr(e.spent_on, 1, 7) = ?"
        " GROUP BY c.id ORDER BY c.name, c.id", (wid, chosen)).fetchall()
    return jsonify(month=chosen, total=format_money(sum(r["total"] for r in rows)), categories=[
        {"category_id": r["id"], "name": r["name"], "total": format_money(r["total"]), "count": r["count"]}
        for r in rows])
