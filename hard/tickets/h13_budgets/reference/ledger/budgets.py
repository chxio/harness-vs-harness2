from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db

bp = Blueprint("budgets", __name__, url_prefix="/api/workspaces/<int:wid>/budgets")


def maybe_money(value):
    return None if value is None else money(value)


def show(paise):
    return None if paise is None else format_money(paise)


@bp.put("")
@login_required
@write
def put(wid):
    get_workspace(wid, "editor")
    data, conn = read_body({"category_id": row_id, "month": month, "amount": maybe_money}), get_db()
    try:
        find("categories", wid, data["category_id"])
    except ApiError:
        raise invalid(category_id="not_found")
    key = (data["category_id"], data["month"])
    old = conn.execute("SELECT amount_paise FROM budgets WHERE category_id = ? AND month = ?", key).fetchone()
    answer = {**data, "amount": show(data["amount"])}
    if old is None or old["amount_paise"] != data["amount"]:
        conn.execute("INSERT OR REPLACE INTO budgets VALUES (?, ?, ?, ?)", (wid, *key, data["amount"]))
        audit(wid, "budget.update" if old else "budget.create", data["category_id"],
              {"month": data["month"], "amount": show(old["amount_paise"])} if old else None, answer)
    return jsonify(answer)


def following(value):
    year, number = int(value[:4]), int(value[5:])
    return f"{year + 1:04d}-01" if number == 12 else f"{year:04d}-{number + 1:02d}"


@bp.get("")
@login_required
def show_budgets(wid):
    workspace, conn, items = get_workspace(wid), get_db(), []
    chosen = read_query(month=month).get("month", today(workspace).isoformat()[:7])
    for c in conn.execute("SELECT * FROM categories WHERE workspace_id = ? AND deleted_at IS NULL ORDER BY name, id", (wid,)).fetchall():
        steps = {r["month"]: r["amount_paise"] for r in conn.execute("SELECT * FROM budgets WHERE category_id = ? AND month <= ?", (c["id"], chosen))}
        spent = {r["m"]: r["s"] for r in conn.execute("SELECT substr(spent_on, 1, 7) m, SUM(amount_paise) s FROM expenses"
                                                      " WHERE category_id = ? AND deleted_at IS NULL GROUP BY m", (c["id"],))}
        if not steps:
            continue
        at, budget, left = min(steps), None, 0
        while True:
            budget = steps.get(at, budget)
            carried = max(left, 0)
            left = 0 if budget is None else budget + carried - spent.get(at, 0)
            if at == chosen:
                break
            at = following(at)
        if budget is not None:
            items.append({"category_id": c["id"], "budget": show(budget), "carried": show(carried), "spent": show(spent.get(at, 0)), "left": show(left)})
    return jsonify(items=items)
