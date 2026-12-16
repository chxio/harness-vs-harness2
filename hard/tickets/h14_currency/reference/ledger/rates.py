import re

from flask import Blueprint, g, jsonify, request

from .core import *  # noqa: F403
from .core import not_found
from .db import get_db

bp = Blueprint("rates", __name__, url_prefix="/api/workspaces/<int:wid>/rates")


def currency(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Z]{3}", value):
        raise ValueError("invalid_currency")
    return value


def rate(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,6})?", value):
        raise ValueError("invalid_rate")
    whole_part, _, part = value.partition(".")
    micros = int(whole_part) * 10**6 + int(part.ljust(6, "0"))
    if micros == 0:
        raise ValueError("invalid_rate")
    return micros


def to_rupees(wid, paise, code, spent_on):
    if code == "INR":
        return paise
    row = get_db().execute("SELECT micros FROM rates WHERE workspace_id = ? AND currency = ? AND date <= ? ORDER BY date DESC LIMIT 1",
                           (wid, code, spent_on)).fetchone()
    if row is None:
        raise invalid(currency="no_rate")
    return (paise * row["micros"] + 500_000) // 10**6


@bp.put("/<code>/<when>")
@login_required
@write
def put(wid, code, when):
    get_workspace(wid, "owner")
    bad = {}
    for name, parse, value in (("currency", currency, code), ("date", day, when)):
        try:
            parse(value)
        except ValueError as err:
            bad[name] = str(err)
    if code == "INR":
        bad["currency"] = "invalid_currency"
    if bad:
        raise invalid(**bad)
    micros, conn = read_body({"rate": rate})["rate"], get_db()
    old = conn.execute("SELECT micros FROM rates WHERE workspace_id = ? AND currency = ? AND date = ?", (wid, code, when)).fetchone()
    if old is None or old["micros"] != micros:
        conn.execute("INSERT OR REPLACE INTO rates VALUES (?, ?, ?, ?)", (wid, code, when, micros))
        audit(wid, "rate.update" if old else "rate.create", None, {"micros": old["micros"]} if old else None,
              {"currency": code, "date": when, "micros": micros})
    return jsonify(currency=code, date=when, rate=f"{micros // 10**6}.{micros % 10**6:06d}")
