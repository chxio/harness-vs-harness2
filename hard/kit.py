"""Helpers for the hidden tests. Copied next to them only while scoring."""
import sqlite3


def err(res):
    return res.status_code, (res.json or {}).get("error", {}).get("code")


def fields(res):
    assert err(res) == (400, "invalid"), (res.status_code, res.data[:300])
    return res.json["error"]["fields"]


def query(app, sql, *params):
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        return conn.execute(sql, params).fetchall()


def audits(app, action):
    return query(app, "SELECT entity_id FROM audit_log WHERE action = ? ORDER BY id", action)


def events(app, name):
    return query(app, "SELECT entity_id FROM outbox WHERE name = ? ORDER BY id", name)


def footprint(app):
    """Number of rows in the log tables, to prove that a request left nothing behind."""
    return [query(app, f"SELECT COUNT(*) FROM {t}")[0][0] for t in ("audit_log", "outbox", "expenses", "categories")]


def ok(res, status=200):
    assert res.status_code == status, (res.status_code, res.data[:300])
    return res.json
