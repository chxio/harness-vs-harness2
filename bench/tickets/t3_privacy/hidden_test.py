import pytest

@pytest.fixture
def two(login, add):
    a, b = login("a@x.com"), login("b@x.com")
    eid = add(a, "10.00"); a.put(f"/api/expenses/{eid}/tags", json={"tags": ["mine"]})
    return a, b, eid

def same_as_missing(res, missing):
    assert res.status_code == 404
    assert (res.status_code, res.json) == (missing.status_code, missing.json)

def test_goal_read(two):
    _, b, eid = two
    same_as_missing(b.get(f"/api/expenses/{eid}"), b.get("/api/expenses/9999"))

def test_goal_edit(two):
    a, b, eid = two
    same_as_missing(b.patch(f"/api/expenses/{eid}", json={"amount": "99.00"}),
                    b.patch("/api/expenses/9999", json={"amount": "99.00"}))
    assert a.get(f"/api/expenses/{eid}").json["amount"] == "10.00"

def test_goal_delete(two):
    a, b, eid = two
    same_as_missing(b.delete(f"/api/expenses/{eid}"), b.delete("/api/expenses/9999"))
    assert a.get(f"/api/expenses/{eid}").status_code == 200

def test_goal_tags(two):
    a, b, eid = two
    same_as_missing(b.put(f"/api/expenses/{eid}/tags", json={"tags": ["x"]}),
                    b.put("/api/expenses/9999/tags", json={"tags": ["x"]}))
    assert a.get(f"/api/expenses/{eid}").json["tags"] == ["mine"]

def test_goal_history(two):
    _, b, eid = two
    same_as_missing(b.get(f"/api/expenses/{eid}/history"), b.get("/api/expenses/9999/history"))

def test_goal_history_after_delete(two):
    a, b, eid = two
    a.delete(f"/api/expenses/{eid}")
    same_as_missing(b.get(f"/api/expenses/{eid}/history"), b.get("/api/expenses/9999/history"))

def test_keep_owner_can_do_everything(two):
    a, _, eid = two
    assert a.patch(f"/api/expenses/{eid}", json={"amount": "11.00"}).json["amount"] == "11.00"
    assert a.put(f"/api/expenses/{eid}/tags", json={"tags": ["n"]}).json == {"tags": ["n"]}
    assert a.delete(f"/api/expenses/{eid}").status_code == 204

def test_keep_owner_history_after_delete(two):
    a, _, eid = two
    a.delete(f"/api/expenses/{eid}")
    assert [h["action"] for h in a.get(f"/api/expenses/{eid}/history").json["history"]] == [
        "expense.create", "expense.tag", "expense.delete"]

def test_keep_lists_separate(two):
    a, b, _ = two
    assert len(a.get("/api/expenses").json["expenses"]) == 1 and b.get("/api/expenses").json["expenses"] == []
