import pytest
from kit import *
@pytest.fixture
def t(team): team.e = team.expense(); team.c = f"{team.url}/expenses/{team.e['id']}/comments"; return team
def say(t, text="Hi", by="viewer"): return ok(getattr(t, by).post(t.c, json={"text": text}), 201)
def edit(t, c, by="viewer", version=None, **kw): return getattr(t, by).patch(f"{t.c}/{c['id']}", json={"version": version or c["version"], **kw})
def test_goal_create(t): assert say(t, "  Nice  one ") == {"id": 1, "text": "Nice one", "author_id": t.ids["viewer"], "created_at": "2026-06-15T10:00:00Z", "edited": False, "version": 1}
def test_goal_list(t):
    ids = [say(t)["id"] for _ in range(3)]; res = ok(t.viewer.get(t.c + "?limit=2")); assert [c["id"] for c in res["items"]] == [ids[2], ids[1]] and res["next"] == ids[1]
def test_goal_text_limits(t):
    say(t, "x" * 1000); assert fields(t.viewer.post(t.c, json={"text": "x" * 1001})) == {"text": "invalid_text"} and fields(t.viewer.post(t.c, json={"text": " "})) == {"text": "invalid_text"}
def test_goal_edit(t): res = ok(edit(t, say(t), text="New")); assert (res["text"], res["edited"], res["version"]) == ("New", True, 2)
def test_goal_edit_same_text(t, app): c = say(t); n = footprint(app); res = ok(edit(t, c, text="Hi")); assert (res["edited"], res["version"]) == (False, 1) and footprint(app) == n
def test_goal_edit_needs_version(t): c = say(t); ok(edit(t, c, text="a")); assert err(edit(t, c, text="b")) == (409, "conflict")
def test_goal_only_author_edits(t): c = say(t); assert err(edit(t, c, by="owner", text="x")) == (403, "forbidden") and err(edit(t, c, by="editor", text="x")) == (403, "forbidden") and err(edit(t, c, by="outsider", text="x")) == (404, "not_found")
def test_goal_time_limit(t, clock):
    c = say(t); clock.set("2026-06-15T10:15"); c = ok(edit(t, c, text="b")); clock.set("2026-06-15T10:15:01"); assert err(edit(t, c, text="c")) == (409, "too_late")
def test_goal_delete(t, clock):
    a, b, c = say(t), say(t), say(t); clock.set("2026-07-01T10:00"); assert err(t.editor.delete(f"{t.c}/{a['id']}")) == (403, "forbidden")
    ok(t.viewer.delete(f"{t.c}/{a['id']}"), 204); ok(t.owner.delete(f"{t.c}/{b['id']}"), 204); assert [x["id"] for x in ok(t.viewer.get(t.c))["items"]] == [c["id"]] and err(t.owner.delete(f"{t.c}/{a['id']}")) == (404, "not_found")
def test_goal_count(t):
    a = say(t); say(t); u = f"{t.url}/expenses"; t.viewer.delete(f"{t.c}/{a['id']}"); assert t.e["comment_count"] == 0 and ok(t.viewer.get(u))["items"][0]["comment_count"] == 1 == ok(t.viewer.get(f"{u}/{t.e['id']}"))["comment_count"]
def test_goal_closed_month(team):
    e = team.expense(spent_on="2026-05-01"); ok(team.owner.post(f"{team.url}/months/2026-05/close")); ok(team.viewer.post(f"{team.url}/expenses/{e['id']}/comments", json={"text": "x"}), 201)
def test_goal_comment_of_other_expense(t):
    c = say(t); e = t.expense(); u = f"{t.url}/expenses/{e['id']}/comments/{c['id']}"; assert err(t.viewer.delete(u)) == (404, "not_found") and err(t.viewer.patch(u, json={"version": 1, "text": "x"})) == (404, "not_found")
def test_goal_deleted_expense(t): say(t); ok(t.editor.delete(f"{t.url}/expenses/{t.e['id']}"), 204); assert err(t.viewer.get(t.c)) == (404, "not_found") and err(t.viewer.post(t.c, json={"text": "x"})) == (404, "not_found")
def test_goal_audit(t, app):
    c = say(t); ok(edit(t, c, text="b")); t.viewer.delete(f"{t.c}/{c['id']}"); assert [len(audits(app, f"comment.{v}")) for v in ("create", "update", "delete")] == [1, 1, 1]
def test_goal_expense_version_untouched(t): say(t); e = ok(t.viewer.get(f"{t.url}/expenses/{t.e['id']}")); assert (e["version"], e["comment_count"]) == (1, 1)
