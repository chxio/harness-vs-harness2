from flask import Blueprint, g, jsonify

from .core import (
    ApiError, audit, check_open, check_version, day, emit, find, format_money, get_workspace, invalid,
    login_required, money, paginate, read_body, read_query, row_id, text, timestamp, today, write,
)
from .db import get_db
from .rates import currency, to_rupees

bp = Blueprint("expenses", __name__, url_prefix="/api/workspaces/<int:wid>/expenses")

FIELDS = {"description": text(200), "amount": money, "category_id": row_id, "spent_on": day}


def to_json(row):
    return {"id": row["id"], "description": row["description"], "amount": format_money(row["amount_paise"]),
            "category_id": row["category_id"], "spent_on": row["spent_on"], "created_by": row["created_by"],
            "version": row["version"], "currency": row["currency"], "rupees": format_money(row["rupees_paise"])}


def _values(row):
    """The editable fields, as the audit log shows them."""
    return {k: v for k, v in to_json(row).items() if k in FIELDS or k == "currency"}


def _check(workspace, data):
    """Rules that need the database or the calendar."""
    bad = {}
    if "category_id" in data:
        try:
            find("categories", workspace["id"], data["category_id"])
        except ApiError:
            bad["category_id"] = "not_found"
    if "spent_on" in data and data["spent_on"] > today(workspace).isoformat():
        bad["spent_on"] = "in_future"
    if bad:
        raise invalid(**bad)


def insert(wid, data):
    """Save a checked expense, with its audit entry and event. Returns the row."""
    check_open(wid, data["spent_on"])
    eid = get_db().execute(
        "INSERT INTO expenses (workspace_id, created_by, category_id, description, amount_paise, spent_on, currency, rupees_paise)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (wid, g.user_id, data["category_id"], data["description"], data["amount"], data["spent_on"],
         data.get("currency", "INR"), to_rupees(wid, data["amount"], data.get("currency", "INR"), data["spent_on"]))).lastrowid
    row = find("expenses", wid, eid)
    audit(wid, "expense.create", eid, after=_values(row))
    emit(wid, "expense.create", eid)
    return row


@bp.get("")
@login_required
def list_expenses(wid):
    get_workspace(wid)
    query = {"from": day, "to": day, "category_id": lambda v: row_id(int(v) if v.isascii() and v.isdigit() else 0)}
    data = read_query(**query)
    where, params = "workspace_id = ? AND deleted_at IS NULL", [wid]
    for name, clause in (("from", "spent_on >= ?"), ("to", "spent_on <= ?"), ("category_id", "category_id = ?")):
        if name in data:
            where += f" AND {clause}"
            params.append(data[name])
    return paginate("expenses", where, params, to_json)


@bp.post("")
@login_required
@write
def create(wid):
    workspace = get_workspace(wid, "editor")
    data = read_body(FIELDS, {"currency": currency})
    _check(workspace, data)
    return jsonify(to_json(insert(wid, data))), 201


@bp.get("/<int:eid>")
@login_required
def get_one(wid, eid):
    get_workspace(wid)
    return jsonify(to_json(find("expenses", wid, eid)))


@bp.patch("/<int:eid>")
@login_required
@write
def update(wid, eid):
    workspace = get_workspace(wid, "editor")
    row = find("expenses", wid, eid)
    data = read_body({"version": row_id}, {**FIELDS, "currency": currency})
    check_version(row, data.pop("version"))
    _check(workspace, data)
    check_open(wid, row["spent_on"], data.get("spent_on", row["spent_on"]))
    new = {"description": row["description"], "amount": row["amount_paise"], "category_id": row["category_id"],
           "spent_on": row["spent_on"], "currency": row["currency"], **data}
    rupees = row["rupees_paise"]
    if (new["amount"], new["currency"], new["spent_on"]) != (row["amount_paise"], row["currency"], row["spent_on"]):
        rupees = to_rupees(wid, new["amount"], new["currency"], new["spent_on"])
    get_db().execute(
        "UPDATE expenses SET description = ?, amount_paise = ?, category_id = ?, spent_on = ?, currency = ?, rupees_paise = ?"
        " WHERE id = ?",
        (new["description"], new["amount"], new["category_id"], new["spent_on"], new["currency"], rupees, eid))
    after = find("expenses", wid, eid)
    if _values(after) != _values(row):
        get_db().execute("UPDATE expenses SET version = version + 1 WHERE id = ?", (eid,))
        audit(wid, "expense.update", eid, _values(row), _values(after))
        emit(wid, "expense.update", eid)
    return jsonify(to_json(find("expenses", wid, eid)))


@bp.delete("/<int:eid>")
@login_required
@write
def delete(wid, eid):
    get_workspace(wid, "editor")
    row = find("expenses", wid, eid)
    check_open(wid, row["spent_on"])
    get_db().execute("UPDATE expenses SET deleted_at = ?, version = version + 1 WHERE id = ?", (timestamp(), eid))
    audit(wid, "expense.delete", eid, before=_values(row))
    emit(wid, "expense.delete", eid)
    return "", 204
