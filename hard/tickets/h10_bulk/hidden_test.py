from kit import *
def bulk(team, es, by="editor", headers=None, **kw): return getattr(team, by).post(f"{team.url}/expenses/bulk", json={"items": [{"id": e["id"], "version": e["version"]} for e in es], **kw}, headers=headers)
def get(team, e): return ok(team.viewer.get(f"{team.url}/expenses/{e['id']}"))
def test_goal_set_all(team):
    a, b, c = (team.expense() for _ in "abc"); k = team.category("Fun"); assert ok(bulk(team, [a, b], category_id=k, description=" New  name ", spent_on="2026-06-02")) == {"changed": 2}
    g = get(team, a); assert (g["category_id"], g["description"], g["spent_on"], g["version"], g["amount"]) == (k, "New name", "2026-06-02", 2, "10.00") and get(team, c)["version"] == 1
def test_goal_counts_real_changes(team, app):
    a, b = team.expense(description="Same"), team.expense(); assert ok(bulk(team, [a, b], description="Same")) == {"changed": 1} and get(team, a)["version"] == 1
    assert audits(app, "expense.update") == events(app, "expense.update") == [(b["id"],)]
def test_goal_all_failures(team, app):
    good, old, closed = team.expense(), team.expense(), team.expense(spent_on="2026-05-01"); gone = team.expense(); team.editor.delete(f"{team.url}/expenses/{gone['id']}")
    ok(team.editor.patch(f"{team.url}/expenses/{old['id']}", json={"version": 1, "amount": "2"})); ok(team.owner.post(f"{team.url}/months/2026-05/close")); n = footprint(app)
    res = bulk(team, [good, old, closed, gone], description="x"); assert res.status_code == 409 and res.json == {"error": {"code": "bulk_failed", "items": {str(old["id"]): "conflict", str(closed["id"]): "month_closed", str(gone["id"]): "not_found"}}}
    assert footprint(app) == n and get(team, good)["description"] == "Lunch"
def test_goal_conflict_before_closed(team):
    e = team.expense(spent_on="2026-05-01"); ok(team.owner.post(f"{team.url}/months/2026-05/close")); assert bulk(team, [{"id": e["id"], "version": 9}], description="x").json["error"]["items"] == {str(e["id"]): "conflict"}
def test_goal_move_into_closed(team):
    a, b = team.expense(), team.expense(); ok(team.owner.post(f"{team.url}/months/2026-05/close")); assert bulk(team, [a, b], spent_on="2026-05-05").json["error"]["items"] == {str(a["id"]): "month_closed", str(b["id"]): "month_closed"}
def test_goal_other_workspace(team):
    e = team.expense(); w = ok(team.editor.post("/api/workspaces", json={"name": "W"}), 201)["id"]; res = team.editor.post(f"/api/workspaces/{w}/expenses/bulk", json={"items": [{"id": e["id"], "version": 1}], "description": "x"}); assert res.status_code == 409 and res.json["error"]["items"] == {str(e["id"]): "not_found"}
def test_goal_bad_items(team):
    e = team.expense(); u = f"{team.url}/expenses/bulk"; i = {"id": e["id"], "version": 1}
    for bad in ([], [i, i], "x", [1], [{"id": 1}], [{**i, "x": 1}], [{"id": "1", "version": 1}], [{"id": n, "version": 1} for n in range(1, 102)]): assert fields(team.editor.post(u, json={"items": bad, "description": "x"})) == {"items": "invalid_items"}
def test_goal_hundred(team): es = [{"id": team.expense()["id"], "version": 1} for _ in range(100)]; assert ok(bulk(team, es, description="x")) == {"changed": 100}
def test_goal_nothing_to_set(team): assert err(bulk(team, [team.expense()])) == (400, "nothing_to_set")
def test_goal_bad_values(team):
    e = team.expense(); assert fields(bulk(team, [e], category_id=999, spent_on="2026-06-16")) == {"category_id": "not_found", "spent_on": "in_future"}; assert fields(bulk(team, [e], amount="5", description="")) == {"amount": "unknown", "description": "invalid_text"}
def test_goal_roles(team): e = team.expense(); assert err(bulk(team, [e], by="viewer", description="x")) == (403, "forbidden") and err(bulk(team, [e], by="outsider", description="x")) == (404, "not_found")
def test_goal_idempotent(team): e = team.expense(); h = {"Idempotency-Key": "b"}; assert ok(bulk(team, [e], headers=h, description="x")) == ok(bulk(team, [e], headers=h, description="x")) == {"changed": 1}
