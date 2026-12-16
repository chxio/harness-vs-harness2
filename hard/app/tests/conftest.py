import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ledger import create_app  # noqa: E402


class Clock:
    """Tests set the time with clock.set('2026-06-15T10:00')."""

    def __init__(self):
        self.set("2026-06-15T10:00")

    def set(self, value):
        self.value = datetime.fromisoformat(value).replace(tzinfo=timezone.utc)

    def __call__(self):
        return self.value


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def app(tmp_path, clock):
    return create_app({"DATABASE": str(tmp_path / "test.db"), "SECRET_KEY": "test", "TESTING": True,
                       "HASH_METHOD": "pbkdf2:sha256:1", "CLOCK": clock})


class Team:
    """A workspace with an owner, an editor, a viewer and an outsider, plus the category Food."""

    def __init__(self, app):
        self.app, self.ids = app, {}
        for name in ("owner", "editor", "viewer", "outsider"):
            client = app.test_client()
            res = client.post("/api/auth/register", json={"email": f"{name}@x.com", "password": "password1"})
            self.ids[name] = res.json["id"]
            setattr(self, name, client)
        self.url = f"/api/workspaces/{self.owner.post('/api/workspaces', json={'name': 'Home'}).json['id']}"
        for role in ("editor", "viewer"):
            self.owner.post(f"{self.url}/members", json={"email": f"{role}@x.com", "role": role})
        self.food = self.category("Food")

    def category(self, name):
        return self.owner.post(f"{self.url}/categories", json={"name": name}).json["id"]

    def expense(self, amount="10.00", spent_on="2026-06-01", description="Lunch", category_id=None, by="editor"):
        res = getattr(self, by).post(f"{self.url}/expenses", json={
            "amount": amount, "spent_on": spent_on, "description": description,
            "category_id": category_id or self.food})
        assert res.status_code == 201, res.json
        return res.json


@pytest.fixture
def team(app):
    return Team(app)
