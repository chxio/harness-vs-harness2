import pytest
from kit import *

def find(team, q, by="viewer", **more):
    return getattr(team, by).get(f"{team.url}/expenses/search", query_string={"q": q, **more})

def names(team, q, **more): return [i["description"] for i in ok(find(team, q, **more))["items"]]

@pytest.fixture
def data(team):
    eat, fun = team.category("Eating out"), team.category("Fun")
    team.expense("100.00", "2026-05-01", "Team Lunch", eat)
    team.expense("250.00", "2026-05-31", "Cinema 50% off", fun, by="owner")
    team.expense("99.50", "2026-06-01", "Lunch with team", team.food)
    team.expense("12.00", "2026-06-10", "Tea_time", team.food, by="owner")
    return team

@pytest.mark.parametrize("q,want", [
    ("lunch", ["Lunch with team", "Team Lunch"]), ("team lunch", ["Lunch with team", "Team Lunch"]), ('"team lunch"', ["Team Lunch"]), ("LUNCH", ["Lunch with team", "Team Lunch"]),
    ("-lunch", ["Tea_time", "Cinema 50% off"]), ('lunch -"team lunch"', ["Lunch with team"]), ("%", ["Cinema 50% off"]), ("_", ["Tea_time"])])
def test_goal_words(data, q, want): assert names(data, q) == want

@pytest.mark.parametrize("q,want", [
    ("cat:FOOD", ["Tea_time", "Lunch with team"]), ('cat:"eating out"', ["Team Lunch"]), ("cat:food cat:fun", ["Tea_time", "Lunch with team", "Cinema 50% off"]),
    ("-cat:food -cat:fun", ["Team Lunch"]), ("cat:food cat:fun -cat:food", ["Cinema 50% off"]), ("cat:nope", []), ("-cat:nope tea", ["Tea_time", "Lunch with team", "Team Lunch"])])
def test_goal_categories(data, q, want): assert names(data, q) == want

@pytest.mark.parametrize("q,want", [
    ("amount:100", ["Team Lunch"]), ("amount:>100", ["Cinema 50% off"]), ("amount:>=100", ["Cinema 50% off", "Team Lunch"]), ("amount:<99.5", ["Tea_time"]), ("amount:<=99.50", ["Tea_time", "Lunch with team"]),
    ("amount:99.50..100", ["Lunch with team", "Team Lunch"]), ("-amount:99.50..100", ["Tea_time", "Cinema 50% off"])])
def test_goal_amounts(data, q, want): assert names(data, q) == want

@pytest.mark.parametrize("q,want", [
    ("on:2026-06-01", ["Lunch with team"]), ("on:2026-05", ["Cinema 50% off", "Team Lunch"]), ("on:2026-05-31..2026-06", ["Tea_time", "Lunch with team", "Cinema 50% off"]),
    ("on:2026-05..2026-06-01", ["Lunch with team", "Cinema 50% off", "Team Lunch"]), ("on:..2026-05", ["Cinema 50% off", "Team Lunch"]), ("on:2026-06-02..", ["Tea_time"]), ("-on:2026-05", ["Tea_time", "Lunch with team"])])
def test_goal_dates(data, q, want): assert names(data, q) == want

def test_goal_by(data):
    assert names(data, "by:me", by="owner") == ["Tea_time", "Cinema 50% off"]
    assert names(data, "by:Editor@x.com") == ["Lunch with team", "Team Lunch"] and names(data, "-by:editor@x.com") == ["Tea_time", "Cinema 50% off"]
    assert names(data, "by:no@x.com") == []

@pytest.mark.parametrize("q", ["", "   ", '"open', 'cat:"open', "foo:bar", "amount:", "amount:x", "amount:1..", "amount:>1..2", "on:2026", "on:..", "on:2026-13", "on:2026-02-30", "by:", "cat:", "-", '""'])
def test_goal_bad_query(data, q): assert fields(find(data, q)) == {"q": "invalid_query"}

def test_goal_q_is_required_and_unknown_rejected(data):
    assert "q" in fields(data.viewer.get(f"{data.url}/expenses/search")) and fields(find(data, "tea", x="1")) == {"x": "unknown"}

def test_goal_pages(data):
    page = ok(find(data, "lunch", limit=1)); assert [i["description"] for i in page["items"]] == ["Lunch with team"]
    assert names(data, "lunch", limit=1, after=page["next"]) == ["Team Lunch"]

def test_goal_private_and_deleted(data):
    assert err(find(data, "lunch", by="outsider")) == (404, "not_found")
    top = ok(find(data, "tea_time"))["items"][0]; data.owner.delete(f"{data.url}/expenses/{top['id']}")
    assert names(data, "tea_time") == []

def test_goal_unicode_case(team):
    team.expense(description="ÉCLAIR"); assert names(team, "éclair") == ["ÉCLAIR"]

def test_goal_empty_range_backwards(data): assert names(data, "on:2026-06..2026-05") == []
