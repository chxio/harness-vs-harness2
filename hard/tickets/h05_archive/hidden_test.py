import pytest
from kit import *

@pytest.fixture
def old(team):
    team.e = team.expense(); ok(team.owner.post(f"{team.url}/archive")); return team

def test_goal_archive(team, app):
    assert ok(team.owner.get(team.url))["archived"] is False
    res = ok(team.owner.post(f"{team.url}/archive")); assert res["archived"] is True and res["version"] == 2 and len(audits(app, "workspace.archive")) == 1
    res = ok(team.owner.post(f"{team.url}/unarchive")); assert res["archived"] is False and res["version"] == 3 and len(audits(app, "workspace.unarchive")) == 1

def test_goal_twice_is_no_change(old, app):
    before = footprint(app); assert ok(old.owner.post(f"{old.url}/archive"))["version"] == 2 and footprint(app) == before
    old.owner.post(f"{old.url}/unarchive"); before = footprint(app); assert ok(old.owner.post(f"{old.url}/unarchive"))["version"] == 3 and footprint(app) == before

def test_goal_roles(team):
    for what in ("archive", "unarchive"):
        assert err(team.editor.post(f"{team.url}/{what}")) == (403, "forbidden") and err(team.outsider.post(f"{team.url}/{what}")) == (404, "not_found")

def test_goal_expenses_locked(old, app):
    before = footprint(app); u = f"{old.url}/expenses"
    body = {"amount": "1", "spent_on": "2026-06-01", "description": "x", "category_id": old.food}
    assert err(old.editor.post(u, json=body)) == (409, "archived")
    assert err(old.editor.patch(f"{u}/{old.e['id']}", json={"version": 1, "amount": "2"})) == (409, "archived")
    assert err(old.editor.delete(f"{u}/{old.e['id']}")) == (409, "archived") and footprint(app) == before

def test_goal_categories_locked(old):
    u = f"{old.url}/categories"
    for r in (old.editor.post(u, json={"name": "x"}), old.editor.patch(f"{u}/{old.food}", json={"version": 1, "name": "y"}), old.editor.delete(f"{u}/{old.food}")): assert err(r) == (409, "archived")

def test_goal_members_locked(old):
    u = f"{old.url}/members"; v = old.ids["viewer"]
    for r in (old.owner.post(u, json={"email": "outsider@x.com", "role": "viewer"}), old.owner.patch(f"{u}/{v}", json={"role": "editor"}), old.owner.delete(f"{u}/{v}")): assert err(r) == (409, "archived")

def test_goal_months_and_settings_locked(old):
    for r in (old.owner.post(f"{old.url}/months/2026-05/close"), old.owner.post(f"{old.url}/months/2026-05/reopen"), old.owner.patch(old.url, json={"version": 2, "name": "x"})): assert err(r) == (409, "archived")

def test_goal_low_role_still_forbidden(old):
    assert err(old.viewer.delete(f"{old.url}/expenses/{old.e['id']}")) == (403, "forbidden") and err(old.editor.post(f"{old.url}/months/2026-05/close")) == (403, "forbidden")
    assert err(old.outsider.delete(f"{old.url}/expenses/{old.e['id']}")) == (404, "not_found") and err(old.editor.post(f"{old.url}/categories", json={"name": "x"})) == (409, "archived")

def test_goal_archived_before_bad_input(old): assert err(old.editor.post(f"{old.url}/expenses", json={})) == (409, "archived")

def test_goal_reading_works(old):
    assert ok(old.viewer.get(old.url))["archived"] is True
    for p in ("/expenses", f"/expenses/{old.e['id']}", "/categories", "/members", "/months", "/reports/summary"): ok(old.viewer.get(old.url + p))

def test_goal_list(old):
    new = ok(old.owner.post("/api/workspaces", json={"name": "New"}), 201); u = "/api/workspaces"
    ids = lambda q: [w["id"] for w in ok(old.owner.get(u + q))["items"]]
    assert new["archived"] is False and ids("") == [new["id"]] == ids("?archived=false") and ids("?archived=true") == [int(old.url.split("/")[-1])]
    assert "archived" in fields(old.owner.get(u + "?archived=maybe"))

def test_goal_works_again(old): ok(old.owner.post(f"{old.url}/unarchive")); ok(old.editor.delete(f"{old.url}/expenses/{old.e['id']}"), 204)

def test_goal_other_workspace_unaffected(old):
    w = ok(old.owner.post("/api/workspaces", json={"name": "New"}), 201); assert w["archived"] is False; ok(old.owner.post(f"/api/workspaces/{w['id']}/categories", json={"name": "x"}), 201)

def test_goal_replay_after_archive(team):
    k = {"Idempotency-Key": "k"}; body = {"name": "Once"}; first = team.editor.post(f"{team.url}/categories", json=body, headers=k)
    ok(team.owner.post(f"{team.url}/archive")); again = team.editor.post(f"{team.url}/categories", json=body, headers=k); assert again.status_code == 201 and again.json == first.json
