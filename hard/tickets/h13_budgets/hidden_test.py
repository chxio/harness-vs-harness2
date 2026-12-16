import pytest
from kit import *
def put(team, amount, month="2026-04", cat=None, by="editor"): return getattr(team, by).put(f"{team.url}/budgets", json={"category_id": cat or team.food, "month": month, "amount": amount})
def show(team, month="2026-06"): return ok(team.viewer.get(f"{team.url}/budgets?month={month}"))["items"]
def row(team, month="2026-06"): (r,) = show(team, month); return r["budget"], r["carried"], r["spent"], r["left"]
def test_goal_set(team): assert ok(put(team, "100")) == {"category_id": team.food, "month": "2026-04", "amount": "100.00"}
def test_goal_simple(team): ok(put(team, "100", "2026-06")); team.expense("30"); assert show(team) == [{"category_id": team.food, "budget": "100.00", "carried": "0.00", "spent": "30.00", "left": "70.00"}]
def test_goal_not_before(team): ok(put(team, "100", "2026-05")); assert show(team, "2026-04") == []
def test_goal_carry_adds_up(team): ok(put(team, "100")); team.expense("30", "2026-04-30"); team.expense("50", "2026-05-01"); assert row(team) == ("100.00", "120.00", "0.00", "220.00") and row(team, "2026-05") == ("100.00", "70.00", "50.00", "120.00")
def test_goal_overspending(team): ok(put(team, "100")); team.expense("250", "2026-04-10"); assert row(team, "2026-04")[3] == "-150.00" and row(team, "2026-05") == ("100.00", "0.00", "0.00", "100.00")
def test_goal_overspend_uses_carry(team): ok(put(team, "100")); team.expense("150", "2026-05-10"); assert row(team) == ("100.00", "50.00", "0.00", "150.00")
def test_goal_change_amount(team): ok(put(team, "100")); ok(put(team, "10", "2026-06")); assert row(team) == ("10.00", "200.00", "0.00", "210.00")
def test_goal_replace_same_month(team): ok(put(team, "100")); ok(put(team, "40")); assert row(team, "2026-04")[0] == "40.00"
def test_goal_break(team): ok(put(team, "100", "2026-03")); ok(put(team, None, "2026-04")); ok(put(team, "10", "2026-05")); assert show(team, "2026-04") == [] and row(team) == ("10.00", "10.00", "0.00", "20.00")
def test_goal_spent_before_budget_ignored(team): team.expense("70", "2026-03-31"); ok(put(team, "100")); assert row(team, "2026-04") == ("100.00", "0.00", "0.00", "100.00")
def test_goal_deleted_expense(team): ok(put(team, "100", "2026-06")); e = team.expense("30"); team.editor.delete(f"{team.url}/expenses/{e['id']}"); assert row(team)[2] == "0.00"
def test_goal_year_end(team): ok(put(team, "10", "2025-11")); assert row(team, "2026-02") == ("10.00", "30.00", "0.00", "40.00")
def test_goal_current_month_is_local(team, clock): clock.set("2026-06-30T19:00"); ok(put(team, "10", "2026-06")); assert ok(team.viewer.get(f"{team.url}/budgets"))["items"][0]["carried"] == "10.00"
def test_goal_order_and_deleted_category(team): b, a = team.category("Books"), team.category("Aid"); [ok(put(team, "1", cat=c)) for c in (b, team.food, a)]; ok(team.owner.delete(f"{team.url}/categories/{b}"), 204); assert [i["category_id"] for i in show(team)] == [a, team.food]
def test_goal_errors(team): assert fields(put(team, 5, "x", 999)) .items() >= {"amount": "invalid_amount", "month": "invalid_month"}.items() and fields(put(team, "5", cat=999)) == {"category_id": "not_found"} and fields(team.viewer.get(f"{team.url}/budgets?month=x")) == {"month": "invalid_month"}
def test_goal_roles(team): assert err(put(team, "5", by="viewer")) == (403, "forbidden") and err(put(team, "5", by="outsider")) == (404, "not_found") and err(team.outsider.get(f"{team.url}/budgets")) == (404, "not_found")
def test_goal_nothing_left_behind_on_same_value(team, app): ok(put(team, "5")); n = footprint(app); ok(put(team, "5.00")); assert footprint(app) == n
