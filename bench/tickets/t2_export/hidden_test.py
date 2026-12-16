import csv, io
from pathlib import Path
import expenses_app

URL = "/api/expenses/export.csv"

def rows(client, query=""):
    res = client.get(URL + query)
    assert res.status_code == 200
    return list(csv.reader(io.StringIO(res.get_data().decode("utf-8-sig"))))

def test_goal_header_and_row(login, add):
    c = login(); add(c, "12.5", "food", "2026-01-15", "Lunch")
    assert rows(c) == [["date", "description", "category", "amount", "tags"],
                       ["2026-01-15", "Lunch", "food", "12.50", ""]]

def test_goal_download_headers(login):
    res = login().get(URL)
    assert res.status_code == 200 and res.mimetype == "text/csv"
    cd = res.headers["Content-Disposition"]
    assert "attachment" in cd and "expenses.csv" in cd

def test_goal_filters_and_order(login, add):
    c = login()
    add(c, spent_on="2026-01-01", description="a"); add(c, spent_on="2026-01-31", description="b")
    add(c, spent_on="2026-01-31", description="c"); add(c, spent_on="2026-01-31", description="d", category="fun")
    assert [r[1] for r in rows(c, "?from=2026-01-02&to=2026-01-31&category=food")[1:]] == ["c", "b"]

def test_goal_tags_cell_and_tag_filter(login, add):
    c = login(); add(c); eid = add(c, description="Cab")
    c.put(f"/api/expenses/{eid}/tags", json={"tags": ["work", "airport"]})
    assert [(r[1], r[4]) for r in rows(c, "?tag=work")[1:]] == [("Cab", "airport work")]

def test_goal_quotes_commas_unicode(login, add):
    c = login(); text = 'Chai, "special" चाय'; add(c, description=text)
    assert rows(c)[1][1] == text

def test_goal_formulas_made_safe(login, add):
    c = login()
    for d in ["=1+1", "+91 call", "-refund", "@home"]: add(c, description=d)
    assert sorted(r[1] for r in rows(c)[1:]) == sorted(["'=1+1", "'+91 call", "'-refund", "'@home"])

def test_goal_formula_tags_made_safe(login, add):
    c = login(); eid = add(c)
    c.put(f"/api/expenses/{eid}/tags", json={"tags": ["=cmd"]})
    assert rows(c)[1][4] == "'=cmd"

def test_goal_private_and_no_deleted(login, add):
    a, b = login("a@x.com"), login("b@x.com")
    add(a, description="mine"); gone = add(a, description="gone"); add(b, description="theirs")
    a.delete(f"/api/expenses/{gone}")
    assert [r[1] for r in rows(a)[1:]] == ["mine"]

def test_goal_export_is_audited(login, app):
    import sqlite3
    login().get(URL)
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        assert conn.execute("SELECT COUNT(*) FROM audit_log WHERE action = 'expense.export'").fetchone()[0] == 1

def test_goal_login_and_filter_errors(login, app):
    res = app.test_client().get(URL)
    assert res.status_code == 401 and res.json["error"]["code"] == "login_required"
    assert login().get(URL + "?from=nope").json["error"]["code"] == "invalid_date"

def test_goal_link_on_page():
    base = Path(expenses_app.__file__).parent
    page = "".join(p.read_text(encoding="utf-8") for d in ("templates", "static") for p in (base / d).glob("*.*"))
    assert "export.csv" in page and "Export CSV" in page

def test_keep_list_unchanged(login, add):
    c = login(); eid = add(c, description="=1+1")
    assert c.get("/api/expenses").json["expenses"] == [{"id": eid, "description": "=1+1", "category": "food",
        "amount": "10.00", "spent_on": "2026-01-15", "tags": []}]
