import json
import re
from datetime import datetime

from flask import Blueprint, g, jsonify

from .core import (
    ApiError, audit, check_open, check_version, day, emit, find, format_money, get_workspace, invalid,
    login_required, money, not_found, paginate, read_body, read_query, row_id, text, timestamp, today, write,
)
from .db import get_db

bp = Blueprint("expenses", __name__, url_prefix="/api/workspaces/<int:wid>/expenses")

FIELDS = {"description": text(200), "amount": money, "category_id": row_id, "spent_on": day}


def to_json(row):
    return {"id": row["id"], "description": row["description"], "amount": format_money(row["amount_paise"]),
            "category_id": row["category_id"], "spent_on": row["spent_on"], "created_by": row["created_by"],
            "version": row["version"]}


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


def insert(wid, data):
    """Save a checked expense, with its audit entry and event. Returns the row."""
    check_open(wid, data["spent_on"])
    eid = get_db().execute(
        "INSERT INTO expenses (workspace_id, created_by, category_id, description, amount_paise, spent_on)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (wid, g.user_id, data["category_id"], data["description"], data["amount"], data["spent_on"])).lastrowid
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
    data = read_body(FIELDS)
    _check(workspace, data)
    return jsonify(to_json(insert(wid, data))), 201


@bp.get("/<int:eid>")
@login_required
def get_one(wid, eid):
    get_workspace(wid)
    data = read_query(at=moment)
    if "at" in data:
        return jsonify(state_at(wid, eid, data["at"]))
    return jsonify(to_json(find("expenses", wid, eid)))


def moment(value):
    if not re.fullmatch(r"[0-9-]{10}T[0-9:]{8}Z", value):
        raise ValueError("invalid_time")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("invalid_time") from None
    return value


def state_at(wid, eid, at):
    """Rebuild the expense from its audit entries up to this moment."""
    rows = get_db().execute(f"SELECT * FROM audit_log WHERE {LOG} AND created_at <= ? ORDER BY id", (wid, eid, at)).fetchall()
    if not rows or rows[-1]["action"] == "expense.delete":
        raise not_found()
    values = {}
    for row in rows:
        values.update({k: after for k, (_, after) in json.loads(row["changes"]).items()})
    return {"id": eid, "created_by": rows[0]["user_id"], "version": len(rows), **values}


LOG = "workspace_id = ? AND entity_id = ? AND action LIKE 'expense.%'"


@bp.get("/<int:eid>/history")
@login_required
def history(wid, eid):
    get_workspace(wid)
    if get_db().execute("SELECT 1 FROM expenses WHERE id = ? AND workspace_id = ?", (eid, wid)).fetchone() is None:
        raise not_found()
    return paginate("audit_log", LOG, [wid, eid], lambda row: {
        "id": row["id"], "action": row["action"], "user_id": row["user_id"], "at": row["created_at"], "changes": json.loads(row["changes"])})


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
