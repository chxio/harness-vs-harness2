def test_roles(team):
    e = team.expense()
    url = f"{team.url}/expenses/{e['id']}"
    assert team.viewer.get(url).status_code == 200
    assert team.viewer.delete(url).status_code == 403
    assert team.outsider.get(url).status_code == 404


def test_edit_needs_current_version(team):
    e = team.expense()
    url = f"{team.url}/expenses/{e['id']}"
    res = team.editor.patch(url, json={"version": 1, "amount": "12.5"})
    assert (res.json["amount"], res.json["version"]) == ("12.50", 2)
    assert team.editor.patch(url, json={"version": 1, "amount": "9"}).status_code == 409


def test_every_bad_field_is_reported(team):
    res = team.editor.post(f"{team.url}/expenses", json={"amount": 5, "spent_on": "2026-06-01", "x": 1})
    assert res.json["error"] == {"code": "invalid", "fields": {
        "amount": "invalid_amount", "description": "required", "category_id": "required", "x": "unknown"}}


def test_closed_month(team):
    e = team.expense(spent_on="2026-05-31")
    team.owner.post(f"{team.url}/months/2026-05/close")
    res = team.editor.delete(f"{team.url}/expenses/{e['id']}")
    assert (res.status_code, res.json["error"]["code"]) == (409, "month_closed")


def test_idempotency_key(team):
    body = {"amount": "1", "spent_on": "2026-06-01", "description": "Tea", "category_id": team.food}
    first = team.editor.post(f"{team.url}/expenses", json=body, headers={"Idempotency-Key": "a"})
    again = team.editor.post(f"{team.url}/expenses", json=body, headers={"Idempotency-Key": "a"})
    assert first.json == again.json
    assert len(team.viewer.get(f"{team.url}/expenses").json["items"]) == 1


def test_pages(team):
    ids = [team.expense()["id"] for _ in range(3)]
    page = team.viewer.get(f"{team.url}/expenses?limit=2").json
    assert [i["id"] for i in page["items"]] == ids[:0:-1]
    rest = team.viewer.get(f"{team.url}/expenses?limit=2&after={page['next']}").json
    assert ([i["id"] for i in rest["items"]], rest["next"]) == ([ids[0]], None)


def test_today_is_local(team, clock):
    clock.set("2026-06-15T19:00")  # already 16 June in India
    assert team.expense(spent_on="2026-06-16")["spent_on"] == "2026-06-16"


def test_summary(team):
    team.expense("10.00")
    team.expense("5.25", category_id=team.category("Travel"))
    res = team.viewer.get(f"{team.url}/reports/summary?month=2026-06").json
    assert (res["total"], [c["name"] for c in res["categories"]]) == ("15.25", ["Food", "Travel"])


def test_category_names_are_unique(team):
    assert team.editor.post(f"{team.url}/categories", json={"name": " food "}).status_code == 409
