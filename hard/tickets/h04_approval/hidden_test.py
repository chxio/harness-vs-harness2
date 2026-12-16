import pytest
from kit import *

@pytest.fixture
def t(team):
    ok(team.owner.patch(team.url, json={"version": 1, "approval_limit": "100"})); return team

def act(team, e, what, by="owner", version=None):
    return getattr(team, by).post(f"{team.url}/expenses/{e['id']}/{what}", json={"version": version or e["version"]})

def edit(team, e, **data): return ok(team.editor.patch(f"{team.url}/expenses/{e['id']}", json={"version": e["version"], **data}))

def second_owner(team): ok(team.owner.patch(f"{team.url}/members/{team.ids['viewer']}", json={"role": "owner"}))

def test_goal_setting(team, app):
    assert ok(team.viewer.get(team.url))["approval_limit"] is None
    res = ok(team.owner.patch(team.url, json={"version": 1, "approval_limit": "100"})); assert (res["approval_limit"], res["version"]) == ("100.00", 2)
    assert ok(team.owner.get("/api/workspaces"))["items"][0]["approval_limit"] == "100.00"
    before = footprint(app); assert ok(team.owner.patch(team.url, json={"version": 2, "approval_limit": "100.0"}))["version"] == 2 and footprint(app) == before
    assert ok(team.owner.patch(team.url, json={"version": 2, "approval_limit": None}))["approval_limit"] is None
    assert fields(team.owner.patch(team.url, json={"version": 3, "approval_limit": 5})) == {"approval_limit": "invalid_amount"}

def test_goal_new_status(t):
    assert [t.expense(a)["status"] for a in ("100.00", "100.01")] == ["approved", "pending"]

def test_goal_no_limit(team): assert team.expense("9999.00")["status"] == "approved"

def test_goal_limit_change_keeps_old(t):
    e = t.expense("50.00"); ok(t.owner.patch(t.url, json={"version": 2, "approval_limit": "10"})); assert ok(t.viewer.get(f"{t.url}/expenses/{e['id']}"))["status"] == "approved"

def test_goal_approve_and_reject(t, app):
    a, r = t.expense("200"), t.expense("200"); x, y = ok(act(t, a, "approve")), ok(act(t, r, "reject"))
    assert (x["status"], x["version"], y["status"], y["version"]) == ("approved", 2, "rejected", 2)
    assert audits(app, "expense.approve") == events(app, "expense.approve") == [(a["id"],)] and audits(app, "expense.reject") == events(app, "expense.reject") == [(r["id"],)]

def test_goal_not_pending(t):
    assert err(act(t, t.expense("5"), "approve")) == (409, "not_pending"); e = ok(act(t, t.expense("200"), "reject")); assert err(act(t, e, "approve")) == (409, "not_pending")

def test_goal_stale_version(t):
    e = t.expense("200"); edit(t, e, description="New"); assert err(act(t, e, "approve")) == (409, "conflict")

def test_goal_who_decides(t):
    e = t.expense("200"); assert err(act(t, e, "approve", by="editor")) == (403, "forbidden") and err(act(t, e, "approve", by="outsider")) == (404, "not_found")

def test_goal_own_expense(t):
    e = t.expense("200", by="owner"); second_owner(t)
    assert err(act(t, e, "approve")) == (403, "own_expense") and err(act(t, e, "reject")) == (403, "own_expense") and ok(act(t, e, "approve", by="viewer"))["status"] == "approved"

def test_goal_only_owner_may(t): assert ok(act(t, t.expense("200", by="owner"), "approve"))["status"] == "approved"

def test_goal_edits_of_approved(t):
    e = ok(act(t, t.expense("200"), "approve"))
    e = edit(t, e, description="Other"); assert e["status"] == "approved"
    e = edit(t, e, amount="150"); assert e["status"] == "approved"
    e = edit(t, e, amount="160"); assert e["status"] == "pending"

def test_goal_raise_below_limit(t): assert edit(t, t.expense("50"), amount="100")["status"] == "approved"

def test_goal_edits_of_pending_and_rejected(t):
    assert edit(t, t.expense("200"), amount="50")["status"] == "approved"
    r = ok(act(t, t.expense("200"), "reject")); r = edit(t, r, description="Please"); assert r["status"] == "pending"
    r = ok(act(t, r, "reject")); assert edit(t, r, amount="20")["status"] == "approved"

def test_goal_empty_edit_of_rejected(t, app):
    r = ok(act(t, t.expense("200"), "reject")); before = footprint(app); same = edit(t, r, description=r["description"])
    assert (same["status"], same["version"]) == ("rejected", r["version"]) and footprint(app) == before

def test_goal_summary(t):
    t.expense("10"); t.expense("200"); act(t, t.expense("300"), "reject"); act(t, t.expense("400"), "approve")
    res = ok(t.viewer.get(f"{t.url}/reports/summary?month=2026-06")); assert (res["total"], res["categories"][0]["count"]) == ("410.00", 2)

def test_goal_filter(t):
    t.expense("10"); p = t.expense("200"); url = f"{t.url}/expenses"
    assert [i["id"] for i in ok(t.viewer.get(f"{url}?status=pending"))["items"]] == [p["id"]] and fields(t.viewer.get(f"{url}?status=x")) == {"status": "invalid_choice"}

def test_goal_close_month(t):
    e = t.expense("200", "2026-05-31"); t.expense("200", "2026-06-01"); url = f"{t.url}/months/2026-05/close"
    assert err(t.owner.post(url)) == (409, "pending_expenses"); t.editor.delete(f"{t.url}/expenses/{e['id']}"); ok(t.owner.post(url))

def test_goal_rejected_in_closed_month(t):
    e = ok(act(t, t.expense("200", "2026-05-31"), "reject")); ok(t.owner.post(f"{t.url}/months/2026-05/close"))
    assert err(t.editor.patch(f"{t.url}/expenses/{e['id']}", json={"version": 2, "description": "x"})) == (409, "month_closed")

def test_goal_status_not_editable(t): e = t.expense("200"); assert e["status"] == "pending" and fields(t.editor.patch(f"{t.url}/expenses/{e['id']}", json={"version": 1, "status": "approved"})) == {"status": "unknown"}
