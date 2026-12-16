from flask import Blueprint, jsonify

from .auth import login_required
from .db import get_db
from .expenses import list_filter
from .validation import format_amount

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@bp.get("/summary")
@login_required
def summary():
    """Totals per category, plus a grand total, for the filters given."""
    where, params = list_filter()
    rows = get_db().execute(
        "SELECT category, SUM(amount_paise) AS total, COUNT(*) AS count"
        f" FROM expenses WHERE {where} GROUP BY category ORDER BY category",
        params,
    ).fetchall()
    return jsonify(
        total=format_amount(sum(r["total"] for r in rows)),
        categories=[
            {"category": r["category"], "total": format_amount(r["total"]), "count": r["count"]}
            for r in rows
        ],
    )
