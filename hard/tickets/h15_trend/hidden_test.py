import pytest
from kit import *
def trend(team, a, b, by, who="viewer"): return getattr(team, who).get(f"{team.url}/reports/trend", query_string={"from": a, "to": b, "by": by})
def rows(team, *a): return [(i["start"], i["end"], i["total"], i["count"], i["change"]) for i in ok(trend(team, *a))["items"]]
def spans(team, *a): return [r[:2] for r in rows(team, *a)]
def test_goal_weeks(team): assert spans(team, "2026-06-03", "2026-06-15", "week") == [("2026-06-03", "2026-06-07"), ("2026-06-08", "2026-06-14"), ("2026-06-15", "2026-06-15")]
def test_goal_months(team): assert spans(team, "2025-12-31", "2026-03-01", "month") == [("2025-12-31", "2025-12-31"), ("2026-01-01", "2026-01-31"), ("2026-02-01", "2026-02-28"), ("2026-03-01", "2026-03-01")]
def test_goal_quarters(team): assert spans(team, "2025-11-15", "2026-07-02", "quarter") == [("2025-11-15", "2025-12-31"), ("2026-01-01", "2026-03-31"), ("2026-04-01", "2026-06-30"), ("2026-07-01", "2026-07-02")]
def test_goal_one_day(team): team.expense("5", "2026-06-07"); assert rows(team, "2026-06-07", "2026-06-07", "week") == [("2026-06-07", "2026-06-07", "5.00", 1, None)]
def test_goal_totals(team):
    for a, d in (("10", "2026-04-30"), ("20", "2026-05-01"), ("2.5", "2026-05-31"), ("99", "2026-06-02")): team.expense(a, d)
    gone = team.expense("7", "2026-05-05"); team.editor.delete(f"{team.url}/expenses/{gone['id']}"); assert rows(team, "2026-04-01", "2026-06-01", "month") == [("2026-04-01", "2026-04-30", "10.00", 1, None), ("2026-05-01", "2026-05-31", "22.50", 2, "125.0"), ("2026-06-01", "2026-06-01", "0.00", 0, "-100.0")]
def test_goal_change_after_empty(team): team.expense("5", "2026-06-01"); assert [r[4] for r in rows(team, "2026-04-01", "2026-06-30", "month")] == [None, None, None]
@pytest.mark.parametrize("a,b,want", [("3", "4", "33.3"), ("3", "5", "66.7"), ("80", "80.04", "0.1"), ("80", "79.96", "-0.1"), ("80", "80.03", "0.0"), ("5", "5", "0.0"), ("80", "79.97", "0.0")])
def test_goal_change_rounding(team, a, b, want): team.expense(a, "2026-05-01"); team.expense(b, "2026-06-01"); assert rows(team, "2026-05-01", "2026-06-30", "month")[1][4] == want
def test_goal_future_allowed(team): assert len(rows(team, "2026-01-01", "2026-12-31", "month")) == 12
def test_goal_limit(team): assert len(rows(team, "2016-01-01", "2025-12-31", "month")) == 120 and fields(trend(team, "2016-01-01", "2026-01-01", "month")) == {"to": "too_long"}
def test_goal_errors(team):
    assert fields(trend(team, "2026-06-02", "2026-06-01", "week")) == {"to": "invalid_date"} and fields(trend(team, "x", "y", "day")) == {"from": "invalid_date", "to": "invalid_date", "by": "invalid_choice"}
    assert fields(team.viewer.get(f"{team.url}/reports/trend?z=1")) == {"from": "required", "to": "required", "by": "required", "z": "unknown"}
def test_goal_private(team): assert err(trend(team, "2026-06-01", "2026-06-02", "week", "outsider")) == (404, "not_found")
def test_goal_new_year_week(team): assert spans(team, "2025-12-28", "2026-01-06", "week") == [("2025-12-28", "2025-12-28"), ("2025-12-29", "2026-01-04"), ("2026-01-05", "2026-01-06")]
