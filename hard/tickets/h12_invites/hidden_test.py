from kit import *
def invite(team, email="outsider@x.com", role="editor", by="owner"): return getattr(team, by).post(f"{team.url}/invites", json={"email": email, "role": role})
def accept(client, token): return client.post("/api/invites/accept", json={"token": token})
def opened(team): return ok(team.owner.get(f"{team.url}/invites"))["items"]
def test_goal_create(team):
    r = ok(invite(team, " Outsider@X.com "), 201); assert (r["email"], r["role"], r["expires_at"]) == ("outsider@x.com", "editor", "2026-06-22T10:00:00Z") and isinstance(r["token"], str) and len(r["token"]) >= 20
def test_goal_accept(team):
    w = ok(accept(team.outsider, ok(invite(team), 201)["token"])); assert w["id"] == int(team.url.split("/")[-1]) and w["role"] == "editor"; team.expense(by="outsider"); assert opened(team) == []
def test_goal_token_not_stored(team, app):
    t = ok(invite(team), 201)["token"]
    with sqlite3.connect(app.config["DATABASE"]) as c: assert t not in "\n".join(c.iterdump())
def test_goal_list(team):
    a, b = ok(invite(team), 201), ok(invite(team, "new@x.com", "viewer"), 201); got = opened(team); assert [i["id"] for i in got] == [b["id"], a["id"]] and "token" not in got[0] and got[0]["email"] == "new@x.com"
def test_goal_single_use(team): t = ok(invite(team), 201)["token"]; ok(accept(team.outsider, t)); ok(team.owner.delete(f"{team.url}/members/{team.ids['outsider']}"), 204); assert err(accept(team.outsider, t)) == (404, "invalid_invite")
def test_goal_wrong_person(team): t = ok(invite(team), 201)["token"]; assert err(accept(team.viewer, t)) == (404, "invalid_invite") and err(accept(team.outsider, "nope")) == (404, "invalid_invite"); ok(accept(team.outsider, t))
def test_goal_withdraw(team): i = ok(invite(team), 201); ok(team.owner.delete(f"{team.url}/invites/{i['id']}"), 204); assert err(accept(team.outsider, i["token"])) == (404, "invalid_invite") and opened(team) == [] and err(team.owner.delete(f"{team.url}/invites/{i['id']}")) == (404, "not_found")
def test_goal_expiry(team, clock):
    t = ok(invite(team), 201)["token"]; clock.set("2026-06-22T10:00"); assert err(accept(team.outsider, t)) == (404, "invalid_invite") and opened(team) == []; clock.set("2026-06-22T09:59:59"); ok(accept(team.outsider, t))
def test_goal_replaces(team): a, b = ok(invite(team), 201), ok(invite(team, "OUTSIDER@x.com", "viewer"), 201); assert [i["id"] for i in opened(team)] == [b["id"]] and err(accept(team.outsider, a["token"])) == (404, "invalid_invite") and ok(accept(team.outsider, b["token"]))["role"] == "viewer"
def test_goal_already_member(team):
    assert err(invite(team, "viewer@x.com")) == (409, "already_member"); t = ok(invite(team), 201)["token"]; ok(team.owner.post(f"{team.url}/members", json={"email": "outsider@x.com", "role": "viewer"}), 201); r = accept(team.outsider, t); assert r.status_code in (404, 409) and ok(team.outsider.get(team.url))["role"] == "viewer"
def test_goal_new_account(team, app): t = ok(invite(team, "new@x.com"), 201)["token"]; c = app.test_client(); assert err(accept(c, t)) == (401, "login_required"); c.post("/api/auth/register", json={"email": "new@x.com", "password": "password1"}); assert ok(accept(c, t))["role"] == "editor"
def test_goal_owners_only(team):
    for by in ("editor", "viewer"): assert err(invite(team, by=by)) == (403, "forbidden") and err(getattr(team, by).get(f"{team.url}/invites")) == (403, "forbidden")
    assert err(invite(team, by="outsider")) == (404, "not_found")
def test_goal_invalid(team): assert fields(invite(team, "x", "boss")) == {"email": "invalid_email", "role": "invalid_choice"} and fields(team.owner.post("/api/invites/accept", json={"z": 1})) == {"token": "required", "z": "unknown"}
def test_goal_audit(team, app): ok(accept(team.outsider, ok(invite(team), 201)["token"])); i = ok(invite(team, "n@x.com"), 201); team.owner.delete(f"{team.url}/invites/{i['id']}"); assert len(audits(app, "invite.create")) == 2 and len(audits(app, "invite.delete")) >= 1 and (team.ids["outsider"],) in audits(app, "member.create")
