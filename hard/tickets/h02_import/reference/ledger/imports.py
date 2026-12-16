import csv
import io

from flask import Blueprint, jsonify

from .core import ApiError, check_open, get_workspace, invalid, login_required, read_body, today, write
from .db import get_db
from .expenses import FIELDS, insert

bp = Blueprint("imports", __name__, url_prefix="/api/workspaces/<int:wid>/expenses/import")
COLUMNS = {"date": "spent_on", "description": "description", "amount": "amount"}


def raw_text(value):
    if not isinstance(value, str):
        raise ValueError("invalid_text")
    return value


def flag(value):
    if not isinstance(value, bool):
        raise ValueError("invalid_choice")
    return value


def read_rows(text):
    """Yield (line where the row starts, cells), leaving out empty lines."""
    reader, start = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline="")), 1
    for cells in reader:
        if cells:
            yield start, cells
        start = reader.line_num + 1


def parse(workspace, header, cells, categories):
    values, bad = {}, {}
    cells = dict(zip(header, cells + [None] * 4)) if len(cells) <= 4 else dict.fromkeys(header)
    for column, field in COLUMNS.items():
        try:
            values[field] = FIELDS[field]((cells[column] or "").strip())
        except ValueError as err:
            bad[column] = str(err)
    category = categories.get(" ".join((cells["category"] or "").split()).casefold())
    if category is None:
        bad["category"] = "not_found"
    values["category_id"] = category
    if "spent_on" in values:
        if values["spent_on"] > today(workspace).isoformat():
            bad["date"] = "in_future"
        else:
            try:
                check_open(workspace["id"], values["spent_on"])
            except ApiError as err:
                bad["date"] = err.code
    return values, bad


def same(spent_on, description, category_id, amount):
    return spent_on, description.casefold(), category_id, amount


@bp.post("")
@login_required
@write
def import_csv(wid):
    workspace = get_workspace(wid, "editor")
    data = read_body({"csv": raw_text}, {"dry_run": flag})
    rows = list(read_rows(data["csv"]))
    header = [c.strip().lower() for c in rows[0][1]] if rows else []
    if sorted(header) != ["amount", "category", "date", "description"]:
        raise invalid(csv="invalid_header")
    if len(rows) > 1001:
        raise invalid(csv="too_long")
    conn = get_db()
    categories = {r["name"].casefold(): r["id"] for r in conn.execute(
        "SELECT id, name FROM categories WHERE workspace_id = ? AND deleted_at IS NULL", (wid,))}
    seen = {same(r["spent_on"], r["description"], r["category_id"], r["amount_paise"]) for r in conn.execute(
        "SELECT * FROM expenses WHERE workspace_id = ? AND deleted_at IS NULL", (wid,))}
    lines, fresh, skipped = {}, [], 0
    for line, cells in rows[1:]:
        values, bad = parse(workspace, header, cells, categories)
        if bad:
            lines[str(line)] = bad
            continue
        key = same(values["spent_on"], values["description"], values["category_id"], values["amount"])
        if key in seen:
            skipped += 1
        else:
            seen.add(key)
            fresh.append(values)
    if lines:
        raise ImportFailed(lines)
    if not data.get("dry_run"):
        for values in fresh:
            insert(wid, values)
    return jsonify(created=len(fresh), skipped=skipped)


class ImportFailed(Exception):
    def __init__(self, lines):
        super().__init__("import_failed")
        self.lines = lines


@bp.errorhandler(ImportFailed)
def failed(err):
    return jsonify(error={"code": "import_failed", "lines": err.lines}), 400
