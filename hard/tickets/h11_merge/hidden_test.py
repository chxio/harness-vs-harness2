from kit import *
def merge(team, c, into, by="editor", version=1, headers=None): return getattr(team, by).post(f"{team.url}/categories/{c}/merge", json={"version": version, "into": into}, headers=headers)
def test_goal_merge(team):
    c = team.category("Meals"); a, b = team.expense(category_id=c), team.expense(); res = ok(merge(team, c, team.food)); assert res == {"id": team.food, "name": "Food", "version": 1}
    got = {i["id"]: (i["category_id"], i["version"]) for i in ok(team.viewer.get(f"{team.url}/expenses"))["items"]}; assert got == {a["id"]: (team.food, 2), b["id"]: (team.food, 1)} and [x["id"] for x in ok(team.viewer.get(f"{team.url}/categories"))["items"]] == [team.food]
def test_goal_logs(team, app):
    c = team.category("Meals"); a, b = team.expense(category_id=c), team.expense(category_id=c); ok(merge(team, c, team.food)); assert sorted(audits(app, "expense.update")) == sorted(events(app, "expense.update")) == [(a["id"],), (b["id"],)] and audits(app, "category.delete") == [(c,)]
def test_goal_deleted_move_quietly(team, app):
    c = team.category("Meals"); e = team.expense(category_id=c); team.editor.delete(f"{team.url}/expenses/{e['id']}"); ok(merge(team, c, team.food)); assert query(app, "SELECT category_id, version FROM expenses WHERE id = ?", e["id"]) == [(team.food, 2)] and audits(app, "expense.update") == events(app, "expense.update") == []
def test_goal_closed_month(team, app):
    c = team.category("Meals"); team.expense(category_id=c); team.expense(category_id=c, spent_on="2026-05-01"); ok(team.owner.post(f"{team.url}/months/2026-05/close")); n = footprint(app); assert err(merge(team, c, team.food)) == (409, "month_closed") and footprint(app) == n and ok(team.viewer.get(f"{team.url}/expenses?category_id={c}"))["items"].__len__() == 2
def test_goal_deleted_in_closed_month_is_fine(team):
    c = team.category("Meals"); e = team.expense(category_id=c, spent_on="2026-05-01"); team.editor.delete(f"{team.url}/expenses/{e['id']}"); ok(team.owner.post(f"{team.url}/months/2026-05/close")); ok(merge(team, c, team.food))
def test_goal_target_errors(team):
    c, d = team.category("Meals"), team.category("D"); team.editor.delete(f"{team.url}/categories/{d}"); assert fields(merge(team, c, c)) == {"into": "same_category"}
    for bad in (d, 999): assert fields(merge(team, c, bad)) == {"into": "not_found"}
def test_goal_target_elsewhere(team):
    c = team.category("Meals"); w = ok(team.editor.post("/api/workspaces", json={"name": "W"}), 201)["id"]; o = ok(team.editor.post(f"/api/workspaces/{w}/categories", json={"name": "o"}), 201)["id"]; assert fields(merge(team, c, o)) == {"into": "not_found"}
def test_goal_version(team): c = team.category("Meals"); ok(team.editor.patch(f"{team.url}/categories/{c}", json={"version": 1, "name": "M"})); assert err(merge(team, c, team.food)) == (409, "conflict"); ok(merge(team, c, team.food, version=2))
def test_goal_roles(team): c = team.category("Meals"); assert err(merge(team, c, team.food, by="viewer")) == (403, "forbidden") and err(merge(team, c, team.food, by="outsider")) == (404, "not_found")
def test_goal_gone_after(team): c = team.category("Meals"); ok(merge(team, c, team.food)); r = merge(team, c, team.food); assert err(r) == (404, "not_found"); assert ok(team.editor.post(f"{team.url}/categories", json={"name": "Meals"}), 201)
def test_goal_idempotent(team): c = team.category("Meals"); h = {"Idempotency-Key": "m"}; assert ok(merge(team, c, team.food, headers=h)) == ok(merge(team, c, team.food, headers=h))
def test_goal_audit_shows_move(team, app):
    import json
    c = team.category("Meals"); team.expense(category_id=c); ok(merge(team, c, team.food)); assert json.loads(query(app, "SELECT changes FROM audit_log WHERE action = 'expense.update'")[0][0]) == {"category_id": [c, team.food]}
