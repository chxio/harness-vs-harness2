import pytest
from expenses_app import create_app

@pytest.fixture
def counted(tmp_path):
    seen = []
    app = create_app({"DATABASE": str(tmp_path / "c.db"), "SECRET_KEY": "t", "SQL_TRACE": seen.append})
    c = app.test_client()
    c.post("/api/auth/register", json={"email": "a@x.com", "password": "password1"})
    return c, seen, app

def fill(c, app, n, tagged=True):
    import sqlite3
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        for i in range(n):
            eid = conn.execute("INSERT INTO expenses (user_id, description, category, amount_paise, spent_on) VALUES (1, ?, 'food', 100, '2026-01-01')", (f"e{i}",)).lastrowid
            if tagged: conn.executemany("INSERT INTO expense_tags VALUES (?, ?)", [(eid, "b"), (eid, "a")])

def count(c, seen, query=""):
    seen.clear()
    res = c.get("/api/expenses" + query)
    assert res.status_code == 200
    return len([s for s in seen if s.lstrip().upper().startswith(("SELECT", "WITH"))]), res.json["expenses"]

def test_goal_few_queries(counted):
    c, seen, app = counted; fill(c, app, 50)
    assert count(c, seen)[0] <= 3

def test_goal_does_not_grow(counted):
    c, seen, app = counted; fill(c, app, 20); few = count(c, seen)[0]
    fill(c, app, 300); assert count(c, seen)[0] == few

def test_goal_filtered_is_fixed_too(counted):
    c, seen, app = counted; fill(c, app, 50)
    n, items = count(c, seen, "?tag=a&category=food")
    assert n <= 3 and len(items) == 50 and all(i["tags"] == ["a", "b"] for i in items)

def test_goal_very_long_list(counted):
    c, seen, app = counted; fill(c, app, 40000, tagged=False)
    n, items = count(c, seen)
    assert n <= 3 and len(items) == 40000

def test_keep_exact_response(login, add):
    c = login(); a = add(c, spent_on="2026-01-01", description="old"); b = add(c); d = add(c, category="fun")
    c.put(f"/api/expenses/{b}/tags", json={"tags": ["z", "with space", "a,b"]})
    items = c.get("/api/expenses").json["expenses"]
    assert [i["id"] for i in items] == [d, b, a]
    assert items[1] == {"id": b, "description": "Lunch", "category": "food", "amount": "10.00", "spent_on": "2026-01-15", "tags": ["a,b", "with space", "z"]}
    assert items[0]["tags"] == []

def test_keep_single_expense_tags(login, add):
    c = login(); eid = add(c)
    assert c.put(f"/api/expenses/{eid}/tags", json={"tags": ["B", "a"]}).json == {"tags": ["a", "b"]}
    assert c.get(f"/api/expenses/{eid}").json["tags"] == ["a", "b"]

def test_keep_users_separate(login, add):
    a, b = login("a@x.com"), login("b@x.com"); eid = add(a); add(b)
    a.put(f"/api/expenses/{eid}/tags", json={"tags": ["secret"]})
    assert [i["tags"] for i in b.get("/api/expenses").json["expenses"]] == [[]]
