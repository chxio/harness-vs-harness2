import pytest

def summary(client, query=""):
    res = client.get("/api/reports/summary" + query)
    assert res.status_code == 200
    return res.json

@pytest.fixture
def data(login, add):
    c = login()
    add(c, "10.00", "food", "2026-01-01")
    add(c, "20.00", "food", "2026-01-31")
    add(c, "40.00", "travel", "2026-01-31")
    add(c, "80.00", "bills", "2026-02-10")
    return c

def test_goal_total_respects_from(data):
    assert summary(data, "?from=2026-02-01")["total"] == "80.00"

def test_goal_to_day_is_included(data):
    cats = {c["category"]: c["total"] for c in summary(data, "?from=2026-01-31&to=2026-01-31")["categories"]}
    assert cats == {"food": "20.00", "travel": "40.00"}

def test_goal_total_respects_category(data):
    assert summary(data, "?category=food")["total"] == "30.00"

def test_goal_deleted_not_in_categories(data, add):
    eid = add(data, "5.00", "fun", "2026-01-05")
    data.delete(f"/api/expenses/{eid}")
    assert "fun" not in [c["category"] for c in summary(data)["categories"]]

def test_goal_tag_filter_matches_list(data, add):
    eid = add(data, "7.00", "fun", "2026-01-05")
    data.put(f"/api/expenses/{eid}/tags", json={"tags": ["Work"]})
    res = summary(data, "?tag=work")
    assert res["total"] == "7.00" and [c["category"] for c in res["categories"]] == ["fun"]

def test_keep_unfiltered_total(data):
    assert summary(data)["total"] == "150.00"

def test_keep_shape_order_count(data):
    cats = summary(data)["categories"]
    assert [c["category"] for c in cats] == ["bills", "food", "travel"]
    assert cats[1] == {"category": "food", "total": "30.00", "count": 2}

def test_keep_bad_filter_errors(data):
    assert data.get("/api/reports/summary?category=cars").json["error"]["code"] == "invalid_category"
    assert data.get("/api/reports/summary?from=nope").json["error"]["code"] == "invalid_date"

def test_keep_users_separate(data, login):
    assert summary(login("b@x.com")) == {"total": "0.00", "categories": []}
