import pytest
from kit import *
@pytest.fixture
def t(team, clock):
    team.e = team.expense("10"); team.x = f"{team.url}/expenses/{team.e['id']}"; team.fun = team.category("Fun")
    clock.set("2026-06-15T11:00"); ok(team.owner.patch(team.x, json={"version": 1, "amount": "20"}))
    clock.set("2026-06-15T12:00"); ok(team.editor.patch(team.x, json={"version": 2, "description": "Dinner", "category_id": team.fun}))
    clock.set("2026-06-15T13:00"); ok(team.editor.delete(team.x), 204); return team
def at(t, time, by="viewer"): return getattr(t, by).get(t.x, query_string={"at": f"2026-06-15T{time}Z"})
def test_goal_history(t):
    items = ok(t.viewer.get(t.x + "/history"))["items"]; assert [(i["action"], i["at"], i["user_id"]) for i in items] == [("expense.delete", "2026-06-15T13:00:00Z", t.ids["editor"]), ("expense.update", "2026-06-15T12:00:00Z", t.ids["editor"]), ("expense.update", "2026-06-15T11:00:00Z", t.ids["owner"]), ("expense.create", "2026-06-15T10:00:00Z", t.ids["editor"])]
    assert items[2]["changes"] == {"amount": ["10.00", "20.00"]}
def test_goal_history_pages(t): p = ok(t.viewer.get(t.x + "/history?limit=3")); assert len(p["items"]) == 3 and [i["action"] for i in ok(t.viewer.get(f"{t.x}/history?after={p['next']}"))["items"]] == ["expense.create"]
def test_goal_history_only_this(t): e = t.expense(); assert len(ok(t.viewer.get(f"{t.url}/expenses/{e['id']}/history"))["items"]) == 1 and t.fun != t.e["id"]
def test_goal_history_ids_do_not_mix(team): e = team.expense(); assert e["id"] == team.food and [i["action"] for i in ok(team.viewer.get(f"{team.url}/expenses/{e['id']}/history"))["items"]] == ["expense.create"]
def test_goal_history_private(t): assert err(t.outsider.get(t.x + "/history")) == (404, "not_found") and err(t.viewer.get(f"{t.url}/expenses/999/history")) == (404, "not_found")
def test_goal_other_workspace(t):
    w = ok(t.viewer.post("/api/workspaces", json={"name": "W"}), 201)["id"]; u = f"/api/workspaces/{w}/expenses/{t.e['id']}"; assert err(t.viewer.get(u + "/history")) == (404, "not_found") and err(t.viewer.get(u + "?at=2026-06-15T10:30:00Z")) == (404, "not_found")
def test_goal_first_state(t): assert ok(at(t, "10:59:59")) == {**t.e}
def test_goal_same_second(t): r = ok(at(t, "11:00:00")); assert (r["amount"], r["version"], r["description"], r["category_id"]) == ("20.00", 2, "Lunch", t.food)
def test_goal_last_state(t): r = ok(at(t, "12:59:59")); assert (r["amount"], r["version"], r["description"], r["category_id"], r["created_by"], r["spent_on"]) == ("20.00", 3, "Dinner", t.fun, t.ids["editor"], "2026-06-01")
def test_goal_outside_life(t): assert err(at(t, "09:59:59")) == (404, "not_found") and err(at(t, "13:00:00")) == (404, "not_found") and err(at(t, "23:00:00")) == (404, "not_found"); ok(at(t, "10:00:00"))
def test_goal_future_is_now(team): e = team.expense(); assert ok(team.viewer.get(f"{team.url}/expenses/{e['id']}?at=2030-01-01T00:00:00Z")) == e and fields(team.viewer.get(f"{team.url}/expenses/{e['id']}?at=2030")) == {"at": "invalid_time"}
@pytest.mark.parametrize("bad", ["2026-06-15", "2026-06-15T10:00:00", "2026-06-15 10:00:00Z", "2026-13-15T10:00:00Z", "x", ""])
def test_goal_bad_time(t, bad): assert fields(t.viewer.get(t.x, query_string={"at": bad})) == {"at": "invalid_time"}
def test_goal_unknown_parameter(team): e = team.expense(); assert fields(team.viewer.get(f"{team.url}/expenses/{e['id']}?when=x")) == {"when": "unknown"} and ok(team.viewer.get(f"{team.url}/expenses/{e['id']}?at=2026-06-15T10:00:00Z"))
def test_keep_at_private(t): assert err(at(t, "10:30:00", "outsider")) == (404, "not_found")
