from kit import *
def make(team, by="editor", **kw): return getattr(team, by).post(f"{team.url}/recurring", json={"description": "Rent", "amount": "100.5", "category_id": team.food, "day": 5, "start": "2026-04", **kw})
def run(team, by="editor"): return ok(getattr(team, by).post(f"{team.url}/recurring/run"))["created"]
def days(team): return sorted(e["spent_on"] for e in ok(team.viewer.get(f"{team.url}/expenses"))["items"])
def test_goal_create_and_list(team):
    a = ok(make(team), 201); b = ok(make(team, end="2026-12"), 201); items = ok(team.viewer.get(f"{team.url}/recurring"))["items"]
    assert [i["id"] for i in items] == [b["id"], a["id"]] and (a["amount"], a["day"], a["start"], items[0]["end"], items[1]["end"]) == ("100.50", 5, "2026-04", "2026-12", None)
def test_goal_run(team):
    ok(make(team), 201); assert run(team) == 3 and days(team) == ["2026-04-05", "2026-05-05", "2026-06-05"]; e = ok(team.viewer.get(f"{team.url}/expenses"))["items"][0]; assert (e["description"], e["amount"], e["category_id"], e["created_by"]) == ("Rent", "100.50", team.food, team.ids["editor"])
def test_goal_today_included(team): ok(make(team, day=15, start="2026-06"), 201); ok(make(team, day=16, start="2026-06"), 201); assert run(team) == 1 and days(team) == ["2026-06-15"]
def test_goal_local_today(team, clock): clock.set("2026-06-15T19:00"); ok(make(team, day=16, start="2026-06"), 201); assert run(team) == 1
def test_goal_short_month(team, clock): clock.set("2028-03-31T10:00"); ok(make(team, day=31, start="2028-01"), 201); run(team); assert days(team) == ["2028-01-31", "2028-02-29", "2028-03-31"]
def test_goal_end_included(team): ok(make(team, end="2026-05"), 201); assert run(team) == 2
def test_goal_no_repeat(team):
    ok(make(team), 201); run(team); a, b, c = ok(team.viewer.get(f"{team.url}/expenses"))["items"]
    ok(team.editor.patch(f"{team.url}/expenses/{a['id']}", json={"version": 1, "spent_on": "2026-01-01", "description": "x"})); ok(team.editor.delete(f"{team.url}/expenses/{b['id']}"), 204); assert run(team) == 0 and len(days(team)) == 2
def test_goal_closed_month(team):
    ok(team.owner.post(f"{team.url}/months/2026-05/close")); ok(make(team), 201); assert run(team) == 2 and run(team) == 0; ok(team.owner.post(f"{team.url}/months/2026-05/reopen")); assert run(team) == 1 and len(days(team)) == 3
def test_goal_deleted_category(team): c = team.category("Old"); ok(make(team, category_id=c), 201); ok(make(team), 201); ok(team.owner.delete(f"{team.url}/categories/{c}"), 204); assert run(team) == 3
def test_goal_delete(team):
    r = ok(make(team), 201)["id"]; run(team); ok(team.editor.delete(f"{team.url}/recurring/{r}"), 204); assert ok(team.viewer.get(f"{team.url}/recurring"))["items"] == [] and len(days(team)) == 3 and err(team.editor.delete(f"{team.url}/recurring/{r}")) == (404, "not_found")
def test_goal_invalid(team):
    assert fields(make(team, day=0, amount=1, start="x", category_id=99)) .items() >= {"day": "invalid_number", "amount": "invalid_amount", "start": "invalid_month"}.items()
    assert fields(make(team, end="2026-03")) == {"end": "invalid_month"} and fields(make(team, category_id=999)) == {"category_id": "not_found"}
def test_goal_roles(team):
    assert err(make(team, by="viewer")) == (403, "forbidden") and err(make(team, by="outsider")) == (404, "not_found") and err(team.viewer.post(f"{team.url}/recurring/run")) == (403, "forbidden")
def test_goal_audit_events(team, app):
    r = ok(make(team), 201)["id"]; run(team); team.editor.delete(f"{team.url}/recurring/{r}"); assert len(audits(app, "expense.create")) == len(events(app, "expense.create")) == 3 and len(audits(app, "recurring.create")) == len(audits(app, "recurring.delete")) == 1
def test_goal_idempotent(team):
    h = {"Idempotency-Key": "q"}; ok(make(team), 201); u = f"{team.url}/recurring/run"; assert [ok(team.editor.post(u, headers=h))["created"] for _ in "ab"] == [3, 3] and len(days(team)) == 3
