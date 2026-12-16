from kit import *

def imp(team, text, by="editor", headers=None, **extra):
    return getattr(team, by).post(f"{team.url}/expenses/import", json={"csv": text, **extra}, headers=headers)

H = "date,description,category,amount\n"

def lines(res):
    assert err(res) == (400, "import_failed"), res.data[:300]
    return res.json["error"]["lines"]

def items(team): return ok(team.viewer.get(f"{team.url}/expenses?limit=200"))["items"]

def test_goal_basic(team):
    assert ok(imp(team, H + "2026-06-01,Lunch,Food,12.5\n2026-06-02,Tea,food,1\n")) == {"created": 2, "skipped": 0}
    got = sorted((i["spent_on"], i["description"], i["amount"], i["category_id"], i["created_by"]) for i in items(team))
    assert got == [("2026-06-01", "Lunch", "12.50", team.food, team.ids["editor"]), ("2026-06-02", "Tea", "1.00", team.food, team.ids["editor"])]

def test_goal_header_order_case_bom_blank(team):
    assert ok(imp(team, "﻿Amount,DATE,Category,Description\r\n\r\n5,2026-06-01,Food,Tea\r\n\r\n")) == {"created": 1, "skipped": 0}

def test_goal_bad_header(team):
    for h in ("", "date,description,category\n", "date,description,category,amount,x\n", "date,date,category,amount\n"):
        assert fields(imp(team, h)) == {"csv": "invalid_header"}

def test_goal_body_checks(team):
    res = team.editor.post(f"{team.url}/expenses/import", json={"dry_run": "yes", "x": 1})
    assert set(fields(res)) == {"csv", "dry_run", "x"} and fields(res)["csv"] == "required" and fields(res)["x"] == "unknown"

def test_goal_quoted(team):
    ok(imp(team, H + '2026-06-01,"Chai, ""special""  चाय",Food,5\n')); assert items(team)[0]["description"] == 'Chai, "special" चाय'

def test_goal_all_errors(team):
    res = imp(team, H + "2026-06-01,ok,Food,5\nbad,,Nope,-1\n2026-06-16,x,Food,1.234\n")
    assert lines(res) == {"3": {"date": "invalid_date", "description": "invalid_text", "category": "not_found", "amount": "invalid_amount"},
                          "4": {"date": "in_future", "amount": "invalid_amount"}}
    assert items(team) == []

def test_goal_line_numbers(team):
    assert list(lines(imp(team, H + '\n2026-06-01,"two\nlines",Food,5\n\n2026-06-01,x,Food,0\n'))) == ["6"]

def test_goal_wrong_column_count(team):
    assert list(lines(imp(team, H + "2026-06-01,x,Food,5\n2026-06-01,x,Food\n"))) == ["3"]

def test_goal_closed_month(team):
    team.owner.post(f"{team.url}/months/2026-05/close")
    assert lines(imp(team, H + "2026-05-31,x,Food,5\n")) == {"2": {"date": "month_closed"}}

def test_goal_skips_existing_and_repeated(team):
    team.expense("5.00", "2026-06-01", "Tea")
    assert ok(imp(team, H + "2026-06-01,TEA,Food,5\n2026-06-01,Cake,Food,5\n2026-06-01, cake ,FOOD,5.00\n2026-06-02,Tea,Food,5\n")) == {"created": 2, "skipped": 2}

def test_goal_deleted_is_not_existing(team):
    e = team.expense("5.00", "2026-06-01", "Tea"); team.editor.delete(f"{team.url}/expenses/{e['id']}")
    assert ok(imp(team, H + "2026-06-01,Tea,Food,5\n")) == {"created": 1, "skipped": 0}

def test_goal_deleted_category(team):
    c = team.category("Old"); team.owner.delete(f"{team.url}/categories/{c}")
    assert lines(imp(team, H + "2026-06-01,Tea,Old,5\n")) == {"2": {"category": "not_found"}}

def test_goal_dry_run(team, app):
    before = footprint(app)
    assert ok(imp(team, H + "2026-06-01,Tea,Food,5\n2026-06-01,Tea,Food,5\n", dry_run=True)) == {"created": 1, "skipped": 1}
    assert footprint(app) == before and lines(imp(team, H + "x,Tea,Food,5\n", dry_run=True)) == {"2": {"date": "invalid_date"}}

def test_goal_audit_and_events(team, app):
    imp(team, H + "2026-06-01,Tea,Food,5\n2026-06-02,Tea,Food,5\n")
    assert len(audits(app, "expense.create")) == len(events(app, "expense.create")) == 2

def test_goal_roles(team):
    assert err(imp(team, H, by="viewer")) == (403, "forbidden") and err(imp(team, H, by="outsider")) == (404, "not_found")

def test_goal_idempotent(team):
    text = H + "2026-06-01,Tea,Food,5\n"; k = {"Idempotency-Key": "k"}
    assert ok(imp(team, text, headers=k)) == ok(imp(team, text, headers=k)) == {"created": 1, "skipped": 0}

def test_goal_limit(team):
    row = "2026-06-01,Tea,Food,{}\n"
    assert fields(imp(team, H + "".join(row.format(i) for i in range(1, 1002)))) == {"csv": "too_long"}
    assert ok(imp(team, H + "".join(row.format(i) for i in range(1, 1001))))["created"] == 1000

def test_goal_local_today(team, clock):
    clock.set("2026-06-15T19:00"); assert ok(imp(team, H + "2026-06-16,Tea,Food,5\n"))["created"] == 1
