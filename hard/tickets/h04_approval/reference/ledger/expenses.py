from flask import Blueprint, g, jsonify

from .core import (
    ApiError, audit, check_open, check_version, day, emit, find, format_money, get_workspace, invalid,
    login_required, money, one_of, paginate, read_body, read_query, row_id, text, timestamp, today, write,
)
from .db import get_db

bp = Blueprint("expenses", __name__, url_prefix="/api/workspaces/<int:wid>/expenses")

FIELDS = {"description": text(200), "amount": money, "category_id": row_id, "spent_on": day}


def to_json(row):
    return {"id": row["id"], "description": row["description"], "amount": format_money(row["amount_paise"]),
            "category_id": row["category_id"], "spent_on": row["spent_on"], "created_by": row["created_by"],
            "version": row["version"], "status": row["status"]}


def _values(row):
    """The editable fields, as the audit log shows them."""
    return {k: v for k, v in to_json(row).items() if k in FIELDS}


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


def _status(workspace, amount):
    limit = workspace["approval_limit"]
    return "pending" if limit is not None and amount > limit else "approved"


def insert(workspace, data):
    """Save a checked expense, with its audit entry and event. Returns the row."""
    wid = workspace["id"]
    check_open(wid, data["spent_on"])
    eid = get_db().execute(
        "INSERT INTO expenses (workspace_id, created_by, category_id, description, amount_paise, spent_on, status)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (wid, g.user_id, data["category_id"], data["description"], data["amount"], data["spent_on"],
         _status(workspace, data["amount"]))).lastrowid
    row = find("expenses", wid, eid)
    audit(wid, "expense.create", eid, after=_values(row))
    emit(wid, "expense.create", eid)
    return row


@bp.get("")
@login_required
def list_expenses(wid):
    get_workspace(wid)
    query = {"from": day, "to": day, "category_id": lambda v: row_id(int(v) if v.isascii() and v.isdigit() else 0),
             "status": one_of("approved", "pending", "rejected")}
    data = read_query(**query)
    where, params = "workspace_id = ? AND deleted_at IS NULL", [wid]
    for name, clause in (("from", "spent_on >= ?"), ("to", "spent_on <= ?"), ("category_id", "category_id = ?"),
                         ("status", "status = ?")):
        if name in data:
            where += f" AND {clause}"
            params.append(data[name])
    return paginate("expenses", where, params, to_json)


@bp.post("")
@login_required
@write
def create(wid):
    workspace = get_workspace(wid, "editor")
    data = read_body(FIELDS)
    _check(workspace, data)
    return jsonify(to_json(insert(workspace, data))), 201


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
    data = read_body({"version": row_id}, FIELDS)
    check_version(row, data.pop("version"))
    _check(workspace, data)
    check_open(wid, row["spent_on"], data.get("spent_on", row["spent_on"]))
    new = {"description": row["description"], "amount": row["amount_paise"], "category_id": row["category_id"],
           "spent_on": row["spent_on"], **data}
    get_db().execute(
        "UPDATE expenses SET description = ?, amount_paise = ?, category_id = ?, spent_on = ? WHERE id = ?",
        (new["description"], new["amount"], new["category_id"], new["spent_on"], eid))
    after = find("expenses", wid, eid)
    if _values(after) != _values(row):
        status = row["status"]
        if status != "approved" or new["amount"] > row["amount_paise"]:
            status = _status(workspace, new["amount"])
        get_db().execute("UPDATE expenses SET status = ?, version = version + 1 WHERE id = ?", (status, eid))
        audit(wid, "expense.update", eid, _values(row), _values(after))
        emit(wid, "expense.update", eid)
    return jsonify(to_json(find("expenses", wid, eid)))


def _decide(wid, eid, status, action):
    get_workspace(wid, "owner")
    row = find("expenses", wid, eid)
    check_version(row, read_body({"version": row_id})["version"])
    owners = get_db().execute("SELECT COUNT(*) FROM members WHERE workspace_id = ? AND role = 'owner'", (wid,)).fetchone()[0]
    if row["created_by"] == g.user_id and owners > 1:
        raise ApiError("own_expense", 403)
    if row["status"] != "pending":
        raise ApiError("not_pending", 409)
    check_open(wid, row["spent_on"])
    get_db().execute("UPDATE expenses SET status = ?, version = version + 1 WHERE id = ?", (status, eid))
    audit(wid, action, eid, {"status": "pending"}, {"status": status})
    emit(wid, action, eid)
    return jsonify(to_json(find("expenses", wid, eid)))


@bp.post("/<int:eid>/approve")
@login_required
@write
def approve(wid, eid):
    return _decide(wid, eid, "approved", "expense.approve")


@bp.post("/<int:eid>/reject")
@login_required
@write
def reject(wid, eid):
    return _decide(wid, eid, "rejected", "expense.reject")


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
