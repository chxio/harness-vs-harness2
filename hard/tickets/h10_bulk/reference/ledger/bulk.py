from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db
from .expenses import FIELDS, _check, _values

bp = Blueprint("bulk", __name__, url_prefix="/api/workspaces/<int:wid>/expenses/bulk")


def item_list(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 100:
        raise ValueError("invalid_items")
    out = {}
    for item in value:
        if not isinstance(item, dict) or set(item) != {"id", "version"} or any(type(v) is not int for v in item.values()):
            raise ValueError("invalid_items")
        out[item["id"]] = item["version"]
    if len(out) != len(value):
        raise ValueError("invalid_items")
    return out


@bp.post("")
@login_required
@write
def bulk(wid):
    workspace = get_workspace(wid, "editor")
    data = read_body({"items": item_list}, {k: FIELDS[k] for k in ("description", "category_id", "spent_on")})
    items = data.pop("items")
    if not data:
        raise ApiError("nothing_to_set")
    _check(workspace, data)
    rows, bad = [], {}
    for eid, version in items.items():
        try:
            row = find("expenses", wid, eid)
            check_version(row, version)
            check_open(wid, row["spent_on"], data.get("spent_on", row["spent_on"]))
            rows.append(row)
        except ApiError as err:
            bad[str(eid)] = err.code
    if bad:
        raise BulkFailed(bad)
    changed = 0
    for row in rows:
        new = {k: row[k] for k in ("description", "category_id", "spent_on")} | data
        if any(new[k] != row[k] for k in new):
            get_db().execute("UPDATE expenses SET description = ?, category_id = ?, spent_on = ?, version = version + 1 WHERE id = ?",
                             (new["description"], new["category_id"], new["spent_on"], row["id"]))
            audit(wid, "expense.update", row["id"], _values(row), _values(find("expenses", wid, row["id"])))
            emit(wid, "expense.update", row["id"])
            changed += 1
    return jsonify(changed=changed)


class BulkFailed(Exception):
    def __init__(self, items):
        super().__init__("bulk_failed")
        self.items = items


@bp.errorhandler(BulkFailed)
def failed(err):
    return jsonify(error={"code": "bulk_failed", "items": err.items}), 409
