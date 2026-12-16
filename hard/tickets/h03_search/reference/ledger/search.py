import re
from calendar import monthrange

from flask import Blueprint, g

from .core import day, get_workspace, invalid, login_required, money, month, paginate, read_query
from .db import get_db
from .expenses import to_json

bp = Blueprint("search", __name__, url_prefix="/api/workspaces/<int:wid>/expenses/search")
TERM = re.compile(r'(-?)(?:([^\s":]*):)?(?:"([^"]*)"|([^\s"]*))(?=\s|$)')


def terms(query):
    """Split a query into (negated, key or None, value)."""
    out, pos = [], 0
    query = query.strip()
    while pos < len(query):
        match = TERM.match(query, pos)
        if not match or match.end() == pos:
            raise ValueError
        value = match[3] if match[3] is not None else match[4]
        value = " ".join(value.split())
        if not value or (match[3] is None and ":" in value and match[2] is None):
            raise ValueError
        out.append((bool(match[1]), match[2], value))
        pos = match.end()
        while pos < len(query) and query[pos].isspace():
            pos += 1
    if not out:
        raise ValueError
    return out


def amount_clause(value):
    if ".." in value:
        low, high = value.split("..", 1)
        return "amount_paise BETWEEN ? AND ?", [money(low), money(high)]
    op, rest = re.fullmatch(r"(>=|<=|>|<|)(.*)", value).groups()
    return f"amount_paise {op or '='} ?", [money(rest)]


def bounds(value):
    if len(value) == 7:
        month(value)
        return f"{value}-01", f"{value}-{monthrange(int(value[:4]), int(value[5:]))[1]:02d}"
    return day(value), day(value)


def date_clause(value):
    if ".." not in value:
        return "spent_on BETWEEN ? AND ?", list(bounds(value))
    low, high = value.split("..", 1)
    if not low and not high:
        raise ValueError
    return "spent_on BETWEEN ? AND ?", [bounds(low)[0] if low else "0000", bounds(high)[1] if high else "9999-99"]


def build(wid, query):
    conn = get_db()
    conn.create_function("has_text", 2, lambda text, part: part in text.casefold())
    clauses, params, wanted = [], [], []
    names = conn.execute("SELECT id, name FROM categories WHERE workspace_id = ?", (wid,)).fetchall()
    for negated, key, value in terms(query):
        if key is None:
            clause, args = "has_text(description, ?)", [value.casefold()]
        elif key == "amount":
            clause, args = amount_clause(value)
        elif key == "on":
            clause, args = date_clause(value)
        elif key == "by":
            clause = "created_by = ?" if value == "me" else "created_by IN (SELECT id FROM users WHERE email = ?)"
            args = [g.user_id] if value == "me" else [value.lower()]
        elif key == "cat":
            args = [r["id"] for r in names if r["name"].casefold() == value.casefold()]
            if not negated:
                wanted.append(args)
                continue
            clause = f"category_id IN ({','.join('?' * len(args))})"
        else:
            raise ValueError
        clauses.append(f"NOT ({clause})" if negated else clause)
        params += args
    if wanted:
        ids = [i for group in wanted for i in group]
        clauses.append(f"category_id IN ({','.join('?' * len(ids))})")
        params += ids
    return " AND ".join(clauses), params


@bp.get("")
@login_required
def search(wid):
    get_workspace(wid)
    query = read_query(q=lambda v: v).get("q")
    if query is None:
        raise invalid(q="required")
    try:
        where, params = build(wid, query)
    except ValueError:
        raise invalid(q="invalid_query")
    return paginate("expenses", f"workspace_id = ? AND deleted_at IS NULL AND {where}", [wid, *params], to_json)
