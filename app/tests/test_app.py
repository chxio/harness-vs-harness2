def test_login_is_required(app):
    res = app.test_client().get("/api/expenses")
    assert res.status_code == 401
    assert res.json["error"]["code"] == "login_required"


def test_register_logout_login(login):
    client = login()
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/expenses").status_code == 401
    res = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "password1"})
    assert res.status_code == 200


def test_create_edit_delete(login, add):
    client = login()
    eid = add(client, amount="12.5")
    assert client.get(f"/api/expenses/{eid}").json["amount"] == "12.50"
    res = client.patch(f"/api/expenses/{eid}", json={"amount": "20.00"})
    assert res.json["amount"] == "20.00"
    assert client.delete(f"/api/expenses/{eid}").status_code == 204
    assert client.get("/api/expenses").json["expenses"] == []


def test_rejects_bad_input(login):
    client = login()
    good = {"amount": "1.00", "category": "food", "spent_on": "2026-01-01", "description": "x"}
    for field, bad in [("amount", 1.5), ("amount", "0"), ("category", "cars"), ("spent_on", "1 Jan")]:
        res = client.post("/api/expenses", json={**good, field: bad})
        assert res.status_code == 400, (field, bad)


def test_list_filters(login, add):
    client = login()
    add(client, spent_on="2026-01-01")
    keep = add(client, spent_on="2026-01-31", category="travel")
    res = client.get("/api/expenses?from=2026-01-02&to=2026-01-31&category=travel")
    assert [e["id"] for e in res.json["expenses"]] == [keep]


def test_tags_and_history(login, add):
    client = login()
    eid = add(client)
    assert client.put(f"/api/expenses/{eid}/tags", json={"tags": ["Work", "team"]}).json["tags"] == ["team", "work"]
    actions = [h["action"] for h in client.get(f"/api/expenses/{eid}/history").json["history"]]
    assert actions == ["expense.create", "expense.tag"]


def test_summary(login, add):
    client = login()
    add(client, amount="10.00")
    add(client, amount="5.25", category="travel")
    res = client.get("/api/reports/summary").json
    assert res["total"] == "15.25"
    assert len(res["categories"]) == 2


def test_page_loads(app):
    assert b"Expense tracker" in app.test_client().get("/").data
