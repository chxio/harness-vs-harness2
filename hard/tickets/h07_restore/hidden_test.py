import pytest
from kit import *
def gone(team, **kw):
    e = team.expense(**kw); ok(team.editor.delete(f"{team.url}/expenses/{e['id']}"), 204); return e
def restore(team, e, by="editor", **body): return getattr(team, by).post(f"{team.url}/expenses/{e['id'] if isinstance(e, dict) else e}/restore", json=body)
def trash(team, q=""): return ok(team.viewer.get(f"{team.url}/trash{q}"))
def test_goal_trash(team):
    team.expense(); a, b = gone(team), gone(team); res = trash(team)
    assert [i["id"] for i in res["items"]] == [b["id"], a["id"]] and res["items"][0]["deleted_at"] == "2026-06-15T10:00:00Z" and res["items"][0]["amount"] == "10.00"
    assert [i["id"] for i in trash(team, f"?limit=1&after={b['id']}")["items"]] == [a["id"]]
def test_goal_restore(team, app):
    e = gone(team); res = ok(restore(team, e)); assert res["version"] == 3 and res["description"] == "Lunch"
    assert ok(team.viewer.get(f"{team.url}/expenses/{e['id']}"))["id"] == e["id"] and trash(team)["items"] == []
    assert audits(app, "expense.restore") == events(app, "expense.restore") == [(e["id"],)]
def test_goal_not_deleted(team): assert err(restore(team, team.expense())) == (409, "not_deleted") and err(restore(team, 999)) == (404, "not_found") and trash(team)["items"] == []
def test_goal_thirty_days(team, clock):
    e = gone(team); clock.set("2026-07-15T10:00"); assert len(trash(team)["items"]) == 1; ok(restore(team, e))
def test_goal_too_old(team, clock):
    e = gone(team); clock.set("2026-07-15T10:00:01"); assert trash(team)["items"] == [] and err(restore(team, e)) == (409, "too_old")
def test_goal_category_gone(team):
    c = team.category("Old"); e = gone(team, category_id=c); ok(team.owner.delete(f"{team.url}/categories/{c}"), 204)
    assert err(restore(team, e)) == (409, "category_gone") and ok(restore(team, e, category_id=team.food))["category_id"] == team.food
def test_goal_other_category(team):
    c = team.category("New"); e = gone(team); assert fields(restore(team, e, category_id=999)) == {"category_id": "not_found"} and ok(restore(team, e, category_id=c))["category_id"] == c
def test_goal_closed_month(team, app):
    e = gone(team, spent_on="2026-05-02"); ok(team.owner.post(f"{team.url}/months/2026-05/close")); n = footprint(app); assert err(restore(team, e)) == (409, "month_closed") and footprint(app) == n
def test_goal_roles(team):
    e = gone(team); assert err(restore(team, e, by="viewer")) == (403, "forbidden") and err(restore(team, e, by="outsider")) == (404, "not_found") and err(team.outsider.get(f"{team.url}/trash")) == (404, "not_found")
def test_goal_unknown_field(team): assert fields(restore(team, gone(team), amount="1")) == {"amount": "unknown"}
def test_goal_idempotent(team):
    u = f"{team.url}/expenses/{gone(team)['id']}/restore"; h = {"Idempotency-Key": "r"}; assert ok(team.editor.post(u, json={}, headers=h)) == ok(team.editor.post(u, json={}, headers=h))
def test_goal_summary_counts_again(team):
    e = gone(team); ok(restore(team, e)); assert ok(team.viewer.get(f"{team.url}/reports/summary"))["total"] == "10.00"
