from kit import *

def put(team, e, shares, by="editor", version=None):
    return getattr(team, by).put(f"{team.url}/expenses/{e['id']}/split", json={"version": version or e["version"],
        "shares": [{"user_id": team.ids.get(u, u), "weight": w} for u, w in shares]})

def amounts(x): return [s["amount"] for s in x["split"]]

def test_goal_split_and_rounding(team):
    res = ok(put(team, team.expense("10.00"), [("owner", 1), ("viewer", 1), ("editor", 1)]))
    assert res["split"] == [{"user_id": team.ids["owner"], "amount": "3.34"}, {"user_id": team.ids["viewer"], "amount": "3.33"}, {"user_id": team.ids["editor"], "amount": "3.33"}]
    assert res["version"] == 2

def test_goal_leftover_goes_to_first(team):
    assert amounts(ok(put(team, team.expense("0.05"), [("owner", 1), ("viewer", 5), ("editor", 5)]))) == ["0.01", "0.02", "0.02"]
    assert amounts(ok(put(team, team.expense("1.00"), [("owner", 1), ("viewer", 1000), ("editor", 1000)]))) == ["0.01", "0.50", "0.49"]

def test_goal_field_everywhere(team):
    e = team.expense(); assert e["split"] is None
    put(team, e, [("owner", 1)])
    url = f"{team.url}/expenses"
    assert ok(team.viewer.get(url))["items"][0]["split"] == ok(team.viewer.get(f"{url}/{e['id']}"))["split"] == [{"user_id": team.ids["owner"], "amount": "10.00"}]

def test_goal_amount_change_keeps_weights(team):
    e = ok(put(team, team.expense("9.00"), [("owner", 2), ("viewer", 1)]))
    assert amounts(ok(team.editor.patch(f"{team.url}/expenses/{e['id']}", json={"version": 2, "amount": "1.00"}))) == ["0.67", "0.33"]

def test_goal_remove(team):
    e = ok(put(team, team.expense(), [("owner", 2)]))
    res = ok(put(team, e, [])); assert res["split"] is None and res["version"] == 3

def test_goal_bad_shares(team):
    e = team.expense()
    for bad in ([("owner", 0)], [("owner", 1001)], [("owner", True)], [("owner", "1")], [("owner", 1), ("owner", 2)]):
        assert fields(put(team, e, bad)) == {"shares": "invalid_shares"}
    for bad in ("x", [1], [{"user_id": team.ids["owner"]}], [{"user_id": team.ids["owner"], "weight": 1, "x": 1}]):
        assert fields(team.editor.put(f"{team.url}/expenses/{e['id']}/split", json={"version": 1, "shares": bad})) == {"shares": "invalid_shares"}

def test_goal_outsider_is_not_found(team):
    assert fields(put(team, team.expense(), [("owner", 1), ("outsider", 1)])) == {"shares": "not_found"}

def test_goal_version(team):
    e = team.expense(); put(team, e, [("owner", 1)])
    assert err(put(team, e, [("viewer", 1)])) == (409, "conflict")

def test_goal_roles(team):
    e = team.expense()
    assert err(put(team, e, [("owner", 1)], by="viewer")) == (403, "forbidden")
    assert err(put(team, e, [("owner", 1)], by="outsider")) == (404, "not_found")
    assert team.viewer.get(f"{team.url}/balances").status_code == 200 and err(team.outsider.get(f"{team.url}/balances")) == (404, "not_found")

def test_goal_closed_month(team):
    e = team.expense(spent_on="2026-05-02"); team.owner.post(f"{team.url}/months/2026-05/close")
    assert err(put(team, e, [("owner", 1)])) == (409, "month_closed")

def test_goal_audit_and_event(team, app):
    e = ok(put(team, team.expense(), [("owner", 1)]))
    assert audits(app, "expense.update") == events(app, "expense.update") == [(e["id"],)]

def test_goal_same_split_is_no_change(team, app):
    e = ok(put(team, team.expense(), [("owner", 1), ("viewer", 2)])); before = footprint(app)
    assert ok(put(team, e, [("owner", 1), ("viewer", 2)]))["version"] == 2 and footprint(app) == before

def test_goal_balances(team):
    put(team, team.expense("9.00"), [("owner", 2), ("viewer", 1)]); team.expense("4.00", by="owner")
    gone = team.expense("50.00"); team.editor.delete(f"{team.url}/expenses/{gone['id']}")
    ids = team.ids
    assert ok(team.viewer.get(f"{team.url}/balances"))["items"] == [
        {"user_id": ids["owner"], "paid": "4.00", "owed": "10.00", "net": "-6.00"},
        {"user_id": ids["editor"], "paid": "9.00", "owed": "0.00", "net": "9.00"},
        {"user_id": ids["viewer"], "paid": "0.00", "owed": "3.00", "net": "-3.00"}]

def test_goal_balances_people_who_left(team):
    put(team, team.expense("9.00"), [("viewer", 1)])
    for who in ("viewer", "editor"): team.owner.delete(f"{team.url}/members/{team.ids[who]}")
    assert [(i["user_id"], i["net"]) for i in ok(team.owner.get(f"{team.url}/balances"))["items"]] == [(team.ids["owner"], "0.00"), (team.ids["editor"], "9.00"), (team.ids["viewer"], "-9.00")]

def test_goal_balances_left_and_settled(team):
    team.expense("5.00"); team.owner.delete(f"{team.url}/members/{team.ids['editor']}")
    assert [i["user_id"] for i in ok(team.owner.get(f"{team.url}/balances"))["items"]] == [team.ids["owner"], team.ids["viewer"]]

def test_goal_edit_after_member_left(team):
    e = ok(put(team, team.expense("9.00"), [("viewer", 1), ("owner", 1)])); team.owner.delete(f"{team.url}/members/{team.ids['viewer']}")
    assert amounts(ok(team.editor.patch(f"{team.url}/expenses/{e['id']}", json={"version": 2, "amount": "3.00"}))) == ["1.50", "1.50"]
