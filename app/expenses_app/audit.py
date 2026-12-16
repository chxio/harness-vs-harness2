from flask import g

from .db import get_db


def record(action, entity_id=None):
    """Add an audit row. The caller commits it together with its own change."""
    get_db().execute(
        "INSERT INTO audit_log (user_id, action, entity_id) VALUES (?, ?, ?)",
        (g.user_id, action, entity_id),
    )
