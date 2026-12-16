from collections import Counter

from flask import Blueprint, jsonify

from .core import format_money, get_workspace, login_required
from .db import get_db
from .expenses import divide, get_shares

bp = Blueprint("balances", __name__, url_prefix="/api/workspaces/<int:wid>/balances")


@bp.get("")
@login_required
def balances(wid):
    get_workspace(wid)
    paid, owed = Counter(), Counter()
    for row in get_db().execute("SELECT * FROM expenses WHERE workspace_id = ? AND deleted_at IS NULL", (wid,)).fetchall():
        paid[row["created_by"]] += row["amount_paise"]
        for user, part in divide(row["amount_paise"], get_shares(row["id"]) or [(row["created_by"], 1)]):
            owed[user] += part
    members = {r["user_id"] for r in get_db().execute("SELECT user_id FROM members WHERE workspace_id = ?", (wid,))}
    users = sorted(u for u in members | set(paid) | set(owed) if u in members or paid[u] != owed[u])
    return jsonify(items=[{"user_id": u, "paid": format_money(paid[u]), "owed": format_money(owed[u]),
                           "net": format_money(paid[u] - owed[u])} for u in users])
