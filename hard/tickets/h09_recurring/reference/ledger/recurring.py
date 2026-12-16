from calendar import monthrange

from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db
from .expenses import _check, insert

bp = Blueprint("recurring", __name__, url_prefix="/api/workspaces/<int:wid>/recurring")


def to_json(row):
    return {**{k: row[k] for k in ("id", "description", "category_id", "day", "start", "end")}, "amount": format_money(row["amount_paise"])}


@bp.get("")
@login_required
def list_recurring(wid):
    get_workspace(wid)
    return paginate("recurring", "workspace_id = ? AND deleted_at IS NULL", [wid], to_json)


@bp.post("")
@login_required
@write
def create(wid):
    workspace = get_workspace(wid, "editor")
    data = read_body({"description": text(200), "amount": money, "category_id": row_id, "day": whole(1, 31), "start": month},
                     {"end": month})
    if data.get("end", "9999-99") < data["start"]:
        raise invalid(end="invalid_month")
    _check(workspace, {"category_id": data["category_id"]})
    rid = get_db().execute(
        'INSERT INTO recurring (workspace_id, category_id, description, amount_paise, day, start, "end") VALUES (?, ?, ?, ?, ?, ?, ?)',
        (wid, data["category_id"], data["description"], data["amount"], data["day"], data["start"], data.get("end"))).lastrowid
    row = find("recurring", wid, rid)
    audit(wid, "recurring.create", rid, after=to_json(row))
    return jsonify(to_json(row)), 201


@bp.delete("/<int:rid>")
@login_required
@write
def delete(wid, rid):
    get_workspace(wid, "editor")
    row = find("recurring", wid, rid)
    get_db().execute("UPDATE recurring SET deleted_at = ? WHERE id = ?", (timestamp(), rid))
    audit(wid, "recurring.delete", rid, before=to_json(row))
    return "", 204


def due(row, limit):
    year, number = int(row["start"][:4]), int(row["start"][5:])
    while f"{year:04d}-{number:02d}" <= min(limit[:7], row["end"] or limit[:7]):
        value = f"{year:04d}-{number:02d}-{min(row['day'], monthrange(year, number)[1]):02d}"
        if value <= limit:
            yield value
        year, number = (year + 1, 1) if number == 12 else (year, number + 1)


@bp.post("/run")
@login_required
@write
def run(wid):
    workspace, conn, created = get_workspace(wid, "editor"), get_db(), 0
    closed = {r["month"] for r in conn.execute("SELECT month FROM closed_months WHERE workspace_id = ?", (wid,))}
    for row in conn.execute("SELECT r.* FROM recurring r JOIN categories c ON c.id = r.category_id WHERE r.workspace_id = ?"
                            " AND r.deleted_at IS NULL AND c.deleted_at IS NULL ORDER BY r.id", (wid,)).fetchall():
        for value in due(row, today(workspace).isoformat()):
            if value[:7] in closed:
                continue
            if conn.execute("INSERT OR IGNORE INTO recurring_done VALUES (?, ?)", (row["id"], value[:7])).rowcount:
                insert(wid, {"category_id": row["category_id"], "description": row["description"], "amount": row["amount_paise"], "spent_on": value})
                created += 1
    return jsonify(created=created)
