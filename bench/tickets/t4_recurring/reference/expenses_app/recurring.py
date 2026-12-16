from calendar import monthrange
from datetime import date

from flask import Blueprint, g, jsonify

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

bp = Blueprint("recurring", __name__, url_prefix="/api/recurring")


def _active():
    return get_db().execute(
        "SELECT * FROM recurring WHERE user_id = ? AND deleted_at IS NULL ORDER BY id", (g.user_id,)
    ).fetchall()


def _to_json(row):
    item = {k: row[k] for k in ("id", "description", "category", "day_of_month", "start_date", "end_date")}
    item["amount"] = format_amount(row["amount_paise"])
    return item


def _due_dates(row, through):
    last = min(through, row["end_date"] or through)
    year, month = int(row["start_date"][:4]), int(row["start_date"][5:7])
    while f"{year:04d}-{month:02d}" <= last[:7]:
        day = min(row["day_of_month"], monthrange(year, month)[1])
        due = date(year, month, day).isoformat()
        if row["start_date"] <= due <= last:
            yield due
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


@bp.get("")
@login_required
def list_recurring():
    return jsonify(recurring=[_to_json(row) for row in _active()])


@bp.post("")
@login_required
def create():
    data = json_body()
    day = data.get("day_of_month")
    if type(day) is not int or not 1 <= day <= 31:
        raise ApiError("invalid_day", "Day must be a whole number from 1 to 31")
    start = parse_date(data.get("start_date"))
    end = parse_date(data["end_date"]) if data.get("end_date") is not None else None
    if end and end < start:
        raise ApiError("invalid_date", "The end date is before the start date")
    values = (g.user_id, parse_description(data.get("description")), parse_category(data.get("category")),
              parse_amount(data.get("amount")), day, start, end)
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO recurring (user_id, description, category, amount_paise, day_of_month, start_date, end_date)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)", values)
    audit.record("recurring.create", cur.lastrowid)
    conn.commit()
    return jsonify(_to_json(conn.execute("SELECT * FROM recurring WHERE id = ?", (cur.lastrowid,)).fetchone())), 201


@bp.delete("/<int:recurring_id>")
@login_required
def delete(recurring_id):
    conn = get_db()
    cur = conn.execute(
        "UPDATE recurring SET deleted_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ? AND deleted_at IS NULL",
        (recurring_id, g.user_id))
    if cur.rowcount == 0:
        raise not_found()
    audit.record("recurring.delete", recurring_id)
    conn.commit()
    return "", 204


@bp.post("/run")
@login_required
def run():
    through = parse_date(json_body().get("through"))
    conn = get_db()
    created = 0
    for row in _active():
        for due in _due_dates(row, through):
            new = conn.execute("INSERT OR IGNORE INTO recurring_runs VALUES (?, ?)", (row["id"], due[:7]))
            if new.rowcount == 0:
                continue
            cur = conn.execute(
                "INSERT INTO expenses (user_id, description, category, amount_paise, spent_on) VALUES (?, ?, ?, ?, ?)",
                (g.user_id, row["description"], row["category"], row["amount_paise"], due))
            audit.record("expense.create", cur.lastrowid)
            created += 1
    conn.commit()
    return jsonify(created=created)
