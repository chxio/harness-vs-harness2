from datetime import date, timedelta

from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db

bp = Blueprint("trend", __name__, url_prefix="/api/workspaces/<int:wid>/reports/trend")


def next_start(value, by):
    if by == "week":
        return value + timedelta(days=7 - value.weekday())
    number = value.month // 1 if by == "month" else (value.month - 1) // 3 * 3 + 3
    return date(value.year + 1, 1, 1) if number == 12 else date(value.year, number + 1, 1)


def percent(new, old):
    """Tenths of a percent in whole numbers, rounded half away from zero."""
    diff = new - old
    tenths = (abs(diff) * 2000 + old) // (2 * old)
    return ("-" if diff < 0 and tenths else "") + f"{tenths // 10}.{tenths % 10}"


@bp.get("")
@login_required
def trend(wid):
    get_workspace(wid)
    names = {"from": day, "to": day, "by": one_of("week", "month", "quarter")}
    missing = {n: "required" for n in names if n not in request.args}
    try:
        data = read_query(**names)
    except ApiError as err:
        raise invalid(**err.fields, **missing)
    if missing:
        raise invalid(**missing)
    at, last = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    if last < at:
        raise invalid(to="invalid_date")
    spans = []
    while at <= last:
        following = next_start(at, data["by"])
        spans.append((at.isoformat(), min(following - timedelta(days=1), last).isoformat()))
        at = following
        if len(spans) > 120:
            raise invalid(to="too_long")
    items, before = [], None
    for start, end in spans:
        row = get_db().execute("SELECT COALESCE(SUM(amount_paise), 0) AS total, COUNT(*) AS count FROM expenses WHERE workspace_id = ?"
                               " AND deleted_at IS NULL AND spent_on BETWEEN ? AND ?", (wid, start, end)).fetchone()
        items.append({"start": start, "end": end, "total": format_money(row["total"]), "count": row["count"],
                      "change": percent(row["total"], before) if before else None})
        before = row["total"]
    return jsonify(items=items)
