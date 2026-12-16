from flask import Blueprint, g, jsonify, request

from . import audit
from .auth import login_required
from .db import get_db
from .errors import ApiError, not_found
from .validation import (
    format_amount,
    json_body,
    parse_amount,
    parse_category,
    parse_date,
    parse_description,
)

bp = Blueprint("expenses", __name__, url_prefix="/api/expenses")


def _tags(expense_id):
    rows = get_db().execute(
        "SELECT tag FROM expense_tags WHERE expense_id = ? ORDER BY tag", (expense_id,)
    )
    return [row["tag"] for row in rows]


def _to_json(row, tags=None):
    return {
        "id": row["id"],
        "description": row["description"],
        "category": row["category"],
        "amount": format_amount(row["amount_paise"]),
        "spent_on": row["spent_on"],
        "tags": _tags(row["id"]) if tags is None else tags,
    }


def _find(expense_id):
    row = get_db().execute(
        "SELECT * FROM expenses WHERE id = ? AND deleted_at IS NULL", (expense_id,)
    ).fetchone()
    if row is None:
        raise not_found()
    return row


@bp.get("")
@login_required
def list_expenses():
    sql = "SELECT * FROM expenses WHERE user_id = ? AND deleted_at IS NULL"
    params = [g.user_id]
    if request.args.get("from"):
        sql += " AND spent_on >= ?"
        params.append(parse_date(request.args["from"]))
    if request.args.get("to"):
        sql += " AND spent_on <= ?"
        params.append(parse_date(request.args["to"]))
    if request.args.get("category"):
        sql += " AND category = ?"
        params.append(parse_category(request.args["category"]))
    if request.args.get("tag"):
        sql += " AND id IN (SELECT expense_id FROM expense_tags WHERE tag = ?)"
        params.append(request.args["tag"].strip().lower())
    sql += " ORDER BY spent_on DESC, id DESC"
    rows = get_db().execute(sql, params).fetchall()
    tags = {}
    for row in get_db().execute(
        "SELECT t.expense_id, t.tag FROM expense_tags t JOIN expenses e ON e.id = t.expense_id"
        " WHERE e.user_id = ? AND e.deleted_at IS NULL ORDER BY t.tag",
        (g.user_id,),
    ):
        tags.setdefault(row["expense_id"], []).append(row["tag"])
    return jsonify(expenses=[_to_json(row, tags.get(row["id"], [])) for row in rows])


@bp.post("")
@login_required
def create_expense():
    data = json_body()
    values = (
        g.user_id,
        parse_description(data.get("description")),
        parse_category(data.get("category")),
        parse_amount(data.get("amount")),
        parse_date(data.get("spent_on")),
    )
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO expenses (user_id, description, category, amount_paise, spent_on)"
        " VALUES (?, ?, ?, ?, ?)",
        values,
    )
    audit.record("expense.create", cur.lastrowid)
    conn.commit()
    return jsonify(_to_json(_find(cur.lastrowid))), 201


@bp.get("/<int:expense_id>")
@login_required
def get_expense(expense_id):
    return jsonify(_to_json(_find(expense_id)))


@bp.patch("/<int:expense_id>")
@login_required
def update_expense(expense_id):
    row = _find(expense_id)
    data = json_body()
    description = parse_description(data.get("description", row["description"]))
    category = parse_category(data.get("category", row["category"]))
    amount = parse_amount(data["amount"]) if "amount" in data else row["amount_paise"]
    spent_on = parse_date(data.get("spent_on", row["spent_on"]))
    conn = get_db()
    conn.execute(
        "UPDATE expenses SET description = ?, category = ?, amount_paise = ?, spent_on = ?"
        " WHERE id = ?",
        (description, category, amount, spent_on, expense_id),
    )
    audit.record("expense.update", expense_id)
    conn.commit()
    return jsonify(_to_json(_find(expense_id)))


@bp.delete("/<int:expense_id>")
@login_required
def delete_expense(expense_id):
    _find(expense_id)
    conn = get_db()
    conn.execute("UPDATE expenses SET deleted_at = CURRENT_TIMESTAMP WHERE id = ?", (expense_id,))
    audit.record("expense.delete", expense_id)
    conn.commit()
    return "", 204


@bp.put("/<int:expense_id>/tags")
@login_required
def set_tags(expense_id):
    tags = json_body().get("tags")
    if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
        raise ApiError("invalid_tags", "Tags must be a list of words")
    conn = get_db()
    exists = conn.execute(
        "SELECT 1 FROM expenses WHERE id = ? AND deleted_at IS NULL", (expense_id,)
    ).fetchone()
    if exists is None:
        raise not_found()
    conn.execute("DELETE FROM expense_tags WHERE expense_id = ?", (expense_id,))
    conn.executemany(
        "INSERT INTO expense_tags (expense_id, tag) VALUES (?, ?)",
        [(expense_id, tag) for tag in sorted({t.strip().lower() for t in tags})],
    )
    audit.record("expense.tag", expense_id)
    conn.commit()
    return jsonify(tags=_tags(expense_id))


@bp.get("/<int:expense_id>/history")
@login_required
def history(expense_id):
    """Deleted expenses keep their history, so this does not use _find."""
    rows = get_db().execute(
        "SELECT action, created_at FROM audit_log"
        " WHERE entity_id = ? AND action LIKE 'expense.%' ORDER BY id",
        (expense_id,),
    ).fetchall()
    if not rows:
        raise not_found()
    return jsonify(history=[dict(row) for row in rows])
