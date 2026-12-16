import pytest
from kit import *

def make(team, name, parent=None, status=201, **kw):
    res = team.editor.post(f"{team.url}/categories", json={"name": name, "parent_id": parent, **kw}); return ok(res, status) if status == 201 else res

def move(team, c, parent, **kw):
    v = next(x["version"] for x in ok(team.viewer.get(f"{team.url}/categories?limit=200"))["items"] if x["id"] == c["id"])
    return team.editor.patch(f"{team.url}/categories/{c['id']}", json={"version": v, "parent_id": parent, **kw})

@pytest.fixture
def t(team):
    team.a = make(team, "Home"); team.b = make(team, "Kitchen", team.a["id"]); team.c = make(team, "Pans", team.b["id"]); return team

def test_goal_create_and_read(t):
    assert t.a["parent_id"] is None and t.b["parent_id"] == t.a["id"]
    assert {x["name"]: x["parent_id"] for x in ok(t.viewer.get(f"{t.url}/categories"))["items"]} == {"Food": None, "Home": None, "Kitchen": t.a["id"], "Pans": t.b["id"]}

def test_goal_depth(t): assert fields(make(t, "X", t.c["id"], 400)) == {"parent_id": "too_deep"}

def test_goal_cycle(t):
    assert fields(move(t, t.a, t.a["id"])) == {"parent_id": "cycle"} and fields(move(t, t.a, t.c["id"])) == {"parent_id": "cycle"} and fields(move(t, t.a, t.b["id"])) == {"parent_id": "cycle"}

def test_goal_move_checks_whole_subtree(t):
    d = make(t, "D"); assert fields(move(t, t.a, d["id"])) == {"parent_id": "too_deep"}
    res = ok(move(t, t.b, d["id"])); assert (res["parent_id"], res["version"]) == (d["id"], 2)

def test_goal_move_to_top(t): assert ok(move(t, t.b, None))["parent_id"] is None

def test_goal_edit_name_keeps_parent(t): assert ok(t.editor.patch(f"{t.url}/categories/{t.b['id']}", json={"version": 1, "name": "Cooking"}))["parent_id"] == t.a["id"]

def test_goal_bad_parent(t):
    w = ok(t.owner.post("/api/workspaces", json={"name": "W"}), 201)["id"]; other = ok(t.owner.post(f"/api/workspaces/{w}/categories", json={"name": "o"}), 201)["id"]
    d = make(t, "D"); t.editor.delete(f"{t.url}/categories/{d['id']}")
    for p in (other, d["id"], 9999): assert fields(make(t, "X", p, 400)) == {"parent_id": "not_found"} and fields(move(t, t.b, p)) == {"parent_id": "not_found"}
    assert "parent_id" in fields(make(t, "X", "1", 400))

def test_goal_names_per_parent(t):
    x = make(t, "pans", t.a["id"]); assert err(make(t, "PANS", t.b["id"], 409)) == (409, "name_taken")
    assert err(move(t, x, t.b["id"])) == (409, "name_taken") and ok(move(t, x, t.b["id"], name="Pots"))["name"] == "Pots"

def test_goal_top_names_still_unique(t): assert t.a["parent_id"] is None and err(make(t, "home", None, 409)) == (409, "name_taken")

def test_goal_delete(t):
    u = f"{t.url}/categories/"; assert err(t.editor.delete(u + str(t.b["id"]))) == (409, "has_children")
    ok(t.editor.delete(u + str(t.c["id"])), 204); ok(t.editor.delete(u + str(t.b["id"])), 204)

def test_goal_no_change(t, app):
    before = footprint(app); assert ok(move(t, t.b, t.a["id"]))["version"] == 1 and footprint(app) == before

def test_goal_one_audit_per_edit(t, app): ok(move(t, t.b, None, name="K")); assert audits(app, "category.update") == [(t.b["id"],)]

def test_goal_summary(t):
    t.expense("5", category_id=t.c["id"]); t.expense("2", category_id=t.b["id"]); t.expense("1")
    res = ok(t.viewer.get(f"{t.url}/reports/summary?month=2026-06")); assert res["total"] == "8.00"
    assert res["categories"] == [
        {"category_id": t.food, "name": "Food", "parent_id": None, "total": "1.00", "count": 1, "total_with_children": "1.00"},
        {"category_id": t.a["id"], "name": "Home", "parent_id": None, "total": "0.00", "count": 0, "total_with_children": "7.00"},
        {"category_id": t.b["id"], "name": "Kitchen", "parent_id": t.a["id"], "total": "2.00", "count": 1, "total_with_children": "7.00"},
        {"category_id": t.c["id"], "name": "Pans", "parent_id": t.b["id"], "total": "5.00", "count": 1, "total_with_children": "5.00"}]

def test_goal_filter(t):
    x, y = t.expense(category_id=t.c["id"]), t.expense(category_id=t.a["id"]); t.expense(); f = lambda c: [i["id"] for i in ok(t.viewer.get(f"{t.url}/expenses?category_id={c}"))["items"]]
    assert f(t.a["id"]) == [y["id"], x["id"]] and f(t.b["id"]) == [x["id"]]

def test_goal_stale_version(t): ok(move(t, t.b, None)); assert err(t.editor.patch(f"{t.url}/categories/{t.b['id']}", json={"version": 1, "parent_id": None})) == (409, "conflict")

def test_goal_all_errors_together(t): assert set(fields(t.editor.post(f"{t.url}/categories", json={"name": "", "parent_id": "x", "z": 1}))) == {"name", "parent_id", "z"} and fields(make(t, "X", 9999, 400)) == {"parent_id": "not_found"}
