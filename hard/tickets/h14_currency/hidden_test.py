import pytest
from kit import *
def rate(team, value, day="2026-06-01", cur="USD", by="owner"): return getattr(team, by).put(f"{team.url}/rates/{cur}/{day}", json={"rate": value})
def add(team, amount="10", cur="USD", day="2026-06-10"): return team.editor.post(f"{team.url}/expenses", json={"amount": amount, "currency": cur, "spent_on": day, "description": "x", "category_id": team.food})
def edit(team, e, **kw): return team.editor.patch(f"{team.url}/expenses/{e['id']}", json={"version": e["version"], **kw})
def test_goal_rate(team): assert ok(rate(team, "83.125")) == {"currency": "USD", "date": "2026-06-01", "rate": "83.125000"}
def test_goal_rate_errors(team):
    for bad in (83, "0", "0.0000001", "-1", "1e3", "", "0.000000"): assert list(fields(rate(team, bad))) == ["rate"]
    assert fields(rate(team, "1", day="x", cur="INR")) == {"currency": "invalid_currency", "date": "invalid_date"} and fields(rate(team, "1", cur="usd")) == {"currency": "invalid_currency"}
def test_goal_default_inr(team): e = team.expense("12.5"); assert (e["currency"], e["amount"], e["rupees"]) == ("INR", "12.50", "12.50")
def test_goal_convert(team): ok(rate(team, "83.125")); e = ok(add(team, "10.01"), 201); assert (e["currency"], e["amount"], e["rupees"]) == ("USD", "10.01", "832.08")
def test_goal_half_up(team): ok(rate(team, "0.5")); assert [ok(add(team, a), 201)["rupees"] for a in ("0.01", "0.03", "0.05")] == ["0.01", "0.02", "0.03"]
def test_goal_exact(team): ok(rate(team, "1.005")); assert ok(add(team, "1.00"), 201)["rupees"] == "1.01"; ok(rate(team, "1.004999", cur="EUR")); assert ok(add(team, "1.00", "EUR"), 201)["rupees"] == "1.00"
def test_goal_newest_rate(team):
    ok(rate(team, "80", "2026-06-01")); ok(rate(team, "90", "2026-06-10")); assert [ok(add(team, "1", day=d), 201)["rupees"] for d in ("2026-06-09", "2026-06-10", "2026-06-12")] == ["80.00", "90.00", "90.00"] and fields(add(team, day="2026-05-31")) == {"currency": "no_rate"} and fields(add(team, cur="EUR")) == {"currency": "no_rate"}
def test_goal_bad_currency(team): assert fields(add(team, cur="usd")) == {"currency": "invalid_currency"} and fields(add(team, cur=5)) == {"currency": "invalid_currency"}
def test_goal_fixed(team): ok(rate(team, "80")); e = ok(add(team), 201); ok(rate(team, "90")); assert ok(team.viewer.get(f"{team.url}/expenses/{e['id']}"))["rupees"] == "800.00" == ok(edit(team, e, description="y"))["rupees"]
def test_goal_recompute(team):
    ok(rate(team, "80")); e = ok(add(team), 201); ok(rate(team, "90")); e = ok(edit(team, e, amount="20")); assert (e["rupees"], e["currency"]) == ("1800.00", "USD")
    ok(rate(team, "50", "2026-05-01")); e = ok(edit(team, e, spent_on="2026-05-02")); assert e["rupees"] == "1000.00"; e = ok(edit(team, e, currency="INR")); assert (e["rupees"], e["amount"], e["currency"]) == ("20.00", "20.00", "INR")
def test_goal_edit_no_rate(team): ok(rate(team, "80")); e = ok(add(team), 201); assert fields(edit(team, e, spent_on="2026-05-01")) == {"currency": "no_rate"}
def test_goal_same_values(team, app): ok(rate(team, "80")); e = ok(add(team), 201); ok(rate(team, "90")); n = footprint(app); s = ok(edit(team, e, amount="10.00", currency="USD")); assert (s["version"], s["rupees"]) == (1, "800.00") and footprint(app) == n
def test_goal_summary(team): ok(rate(team, "80")); ok(add(team, "1"), 201); team.expense("5"); r = ok(team.viewer.get(f"{team.url}/reports/summary?month=2026-06")); assert r["total"] == "85.00" == r["categories"][0]["total"]
def test_goal_roles(team): assert err(rate(team, "1", by="editor")) == (403, "forbidden") and err(rate(team, "1", by="outsider")) == (404, "not_found")
def test_goal_rates_are_per_workspace(team): ok(rate(team, "80")); w = ok(team.owner.post("/api/workspaces", json={"name": "W"}), 201)["id"]; c = ok(team.owner.post(f"/api/workspaces/{w}/categories", json={"name": "c"}), 201)["id"]; assert fields(team.owner.post(f"/api/workspaces/{w}/expenses", json={"amount": "1", "currency": "USD", "spent_on": "2026-06-10", "description": "x", "category_id": c})) == {"currency": "no_rate"}
