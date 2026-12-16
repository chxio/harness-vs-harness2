"""Parsing and formatting shared by the API modules."""
import re
from datetime import date

from flask import request

from .errors import ApiError

AMOUNT = re.compile(r"\d{1,9}(\.\d{1,2})?", re.ASCII)
CATEGORIES = ("food", "travel", "bills", "fun", "other")


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("invalid_json", "Send a JSON object")
    return data


def parse_amount(value):
    """'12.5' -> 1250 paise. Amounts arrive as strings, never floats."""
    if not isinstance(value, str) or not AMOUNT.fullmatch(value):
        raise ApiError("invalid_amount", "Amount must be a string like '12.50'")
    rupees, _, paise = value.partition(".")
    total = int(rupees) * 100 + int(paise.ljust(2, "0"))
    if total == 0:
        raise ApiError("invalid_amount", "Amount must be more than zero")
    return total


def format_amount(paise):
    return f"{paise // 100}.{paise % 100:02d}"


def parse_date(value):
    try:
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ApiError("invalid_date", "Dates must look like 2026-01-31")


def parse_category(value):
    if value not in CATEGORIES:
        raise ApiError("invalid_category", "Category must be one of: " + ", ".join(CATEGORIES))
    return value


def parse_description(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ApiError("invalid_description", "Description must be 1 to 200 characters")
    return value.strip()
