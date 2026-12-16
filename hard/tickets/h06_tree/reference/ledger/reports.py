from flask import Blueprint, jsonify

from .categories import below, children
from .core import format_money, get_workspace, login_required, month, read_query, today
from .db import get_db

bp = Blueprint("reports", __name__, url_prefix="/api/workspaces/<int:wid>/reports")


@bp.get("/summary")
@login_required
def summary(wid):
    """Spending per category in one month (default: the current one), by category name."""
    workspace = get_workspace(wid)
    chosen = read_query(month=month).get("month", today(workspace).isoformat()[:7])
    spent = {r["category_id"]: (r["total"], r["count"]) for r in get_db().execute(
        "SELECT category_id, SUM(amount_paise) AS total, COUNT(*) AS count FROM expenses"
        " WHERE workspace_id = ? AND deleted_at IS NULL AND substr(spent_on, 1, 7) = ? GROUP BY category_id",
        (wid, chosen))}
    tree, items = children(wid), []
    for c in get_db().execute("SELECT * FROM categories WHERE workspace_id = ? AND deleted_at IS NULL"
                              " ORDER BY name, id", (wid,)).fetchall():
        family = [spent[x][0] for x in below(tree, c["id"]) if x in spent]
        if family:
            total, count = spent.get(c["id"], (0, 0))
            items.append({"category_id": c["id"], "name": c["name"], "parent_id": c["parent_id"],
                          "total": format_money(total), "count": count, "total_with_children": format_money(sum(family))})
    return jsonify(month=chosen, total=format_money(sum(t for t, _ in spent.values())), categories=items)
