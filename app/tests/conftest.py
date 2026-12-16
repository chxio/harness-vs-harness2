import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from expenses_app import create_app  # noqa: E402


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "test.db"), "SECRET_KEY": "test", "TESTING": True})


@pytest.fixture
def login(app):
    """login('a@x.com') returns a browser-like client signed in as that new user."""
    def make(email="asha@example.com"):
        client = app.test_client()
        res = client.post("/api/auth/register", json={"email": email, "password": "password1"})
        assert res.status_code == 201
        return client
    return make


@pytest.fixture
def add():
    def make(client, amount="10.00", category="food", spent_on="2026-01-15", description="Lunch"):
        res = client.post("/api/expenses", json={
            "amount": amount, "category": category, "spent_on": spent_on, "description": description})
        assert res.status_code == 201, res.json
        return res.json["id"]
    return make
