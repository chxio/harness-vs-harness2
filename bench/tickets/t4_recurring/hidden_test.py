import sqlite3
import pytest

def make(c, **over):
    body = {"description": "Rent", "category": "bills", "amount": "15000.00", "day_of_month": 5, "start_date": "2026-01-01"}
    body.update(over)
    return c.post("/api/recurring", json=body)

def run(c, through):
    res = c.post("/api/recurring/run", json={"through": through})
    assert res.status_code == 200, res.data
    return res.json["created"]

def dates(c):
    return sorted(e["spent_on"] for e in c.get("/api/expenses").json["expenses"])

def test_goal_create_and_list(login):
    c = login(); res = make(c, amount="15000.5"); make(c, description="Music")
    assert res.status_code == 201
    item = c.get("/api/recurring").json["recurring"][0]
    assert item["id"] == res.json["id"]
    for k, v in {"description": "Rent", "category": "bills", "amount": "15000.50", "day_of_month": 5, "start_date": "2026-01-01"}.items():
        assert res.json[k] == v and item[k] == v
    assert [i["description"] for i in c.get("/api/recurring").json["recurring"]] == ["Rent", "Music"]

def test_goal_run_creates_expenses(login):
    c = login(); make(c)
    assert run(c, "2026-03-31") == 3 and dates(c) == ["2026-01-05", "2026-02-05", "2026-03-05"]
    e = c.get("/api/expenses").json["expenses"][0]
    assert (e["description"], e["category"], e["amount"]) == ("Rent", "bills", "15000.00")

def test_goal_boundaries_included(login):
    c = login(); make(c, start_date="2026-01-05")
    assert run(c, "2026-02-05") == 2 and dates(c) == ["2026-01-05", "2026-02-05"]

def test_goal_start_after_day_skips_month(login):
    c = login(); make(c, start_date="2026-01-06")
    run(c, "2026-02-28"); assert dates(c) == ["2026-02-05"]

def test_goal_end_date(login):
    c = login(); make(c, end_date="2026-02-05")
    run(c, "2026-06-30"); assert dates(c) == ["2026-01-05", "2026-02-05"]

def test_goal_short_months(login):
    c = login(); make(c, day_of_month=31, start_date="2028-01-31")
    run(c, "2028-04-30"); assert dates(c) == ["2028-01-31", "2028-02-29", "2028-03-31", "2028-04-30"]

def test_goal_twice_is_safe(login):
    c = login(); make(c)
    assert (run(c, "2026-02-28"), run(c, "2026-02-28"), run(c, "2026-03-31")) == (2, 0, 1)
    assert len(dates(c)) == 3

def test_goal_edited_or_deleted_not_recreated(login):
    c = login(); make(c); run(c, "2026-02-28")
    a, b = [e["id"] for e in c.get("/api/expenses").json["expenses"]]
    c.patch(f"/api/expenses/{a}", json={"spent_on": "2026-04-20", "description": "Moved"}); c.delete(f"/api/expenses/{b}")
    assert run(c, "2026-02-28") == 0 and dates(c) == ["2026-04-20"]

def test_goal_delete_stops_but_keeps(login):
    c = login(); rid = make(c).json["id"]; run(c, "2026-01-31")
    assert c.delete(f"/api/recurring/{rid}").status_code == 204
    assert c.get("/api/recurring").json["recurring"] == []
    assert run(c, "2026-06-30") == 0 and dates(c) == ["2026-01-05"]

@pytest.mark.parametrize("field,value,code", [("day_of_month", 0, "invalid_day"), ("day_of_month", 32, "invalid_day"),
    ("day_of_month", "5", "invalid_day"), ("day_of_month", True, "invalid_day"), ("amount", 5, "invalid_amount"),
    ("category", "cars", "invalid_category"), ("start_date", "x", "invalid_date"), ("end_date", "2025-12-31", "invalid_date")])
def test_goal_validation(login, field, value, code):
    res = make(login(), **{field: value})
    assert res.status_code == 400 and res.json["error"]["code"] == code

def test_goal_users_separate(login):
    a, b = login("a@x.com"), login("b@x.com"); rid = make(a).json["id"]
    assert b.get("/api/recurring").json["recurring"] == [] and run(b, "2026-03-31") == 0 and dates(a) == []
    res = b.delete(f"/api/recurring/{rid}")
    assert res.status_code == 404 and res.json["error"]["code"] == "not_found"
    assert run(a, "2026-01-31") == 1

def test_goal_audited(login, app):
    c = login(); rid = make(c).json["id"]; run(c, "2026-02-28"); c.delete(f"/api/recurring/{rid}")
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        got = [r[0] for r in conn.execute("SELECT action FROM audit_log ORDER BY id")]
    assert got.count("recurring.create") == 1 and got.count("recurring.delete") == 1 and got.count("expense.create") == 2

def test_goal_bad_through(login):
    res = login().post("/api/recurring/run", json={"through": "soon"})
    assert res.status_code == 400 and res.json["error"]["code"] == "invalid_date"

def test_keep_old_migrations_untouched():
    import hashlib, expenses_app
    from pathlib import Path
    files = sorted((Path(expenses_app.__file__).parent / "migrations").glob("*.sql"))[:2]
    text = "".join(f.read_text(encoding="utf-8") for f in files)
    assert hashlib.sha256(text.encode()).hexdigest() == "87f57b5bfad19ec973886aae1d857403c6ed2f637146f5b4209161f8716e1032"

def test_keep_manual_expenses(login, add):
    c = login(); add(c); assert dates(c) == ["2026-01-15"]
