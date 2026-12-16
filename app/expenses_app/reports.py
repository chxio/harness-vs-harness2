from flask import Blueprint, g, jsonify, request

from .auth import login_required
from .db import get_db
from .validation import format_amount, parse_category, parse_date

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@bp.get("/summary")
@login_required
def summary():
    """Totals per category, plus a grand total, for the filters given."""
    where = "user_id = ?"
    params = [g.user_id]
    if request.args.get("from"):
        where += " AND spent_on >= ?"
        params.append(parse_date(request.args["from"]))
    if request.args.get("to"):
        where += " AND spent_on < ?"
        params.append(parse_date(request.args["to"]))
    conn = get_db()
    rows = conn.execute(
        "SELECT category, SUM(amount_paise) AS total, COUNT(*) AS count"
        f" FROM expenses WHERE {where} GROUP BY category ORDER BY category",
        params,
    ).fetchall()
    if request.args.get("category"):
        category = parse_category(request.args["category"])
        rows = [row for row in rows if row["category"] == category]
    grand = conn.execute(
        "SELECT COALESCE(SUM(amount_paise), 0) FROM expenses"
        " WHERE user_id = ? AND deleted_at IS NULL",
        (g.user_id,),
    ).fetchone()[0]
    return jsonify(
        total=format_amount(grand),
        categories=[
            {"category": r["category"], "total": format_amount(r["total"]), "count": r["count"]}
            for r in rows
        ],
    )
