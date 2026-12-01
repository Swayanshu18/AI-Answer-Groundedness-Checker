"""HTTP API tests for the local web UI."""

from __future__ import annotations

import pytest

pytest.importorskip("flask")

from web_server import app  # noqa: E402


@pytest.fixture()
def client():
    return app.test_client()


def test_examples_endpoint(client) -> None:
    res = client.get("/api/examples")
    assert res.status_code == 200
    data = res.get_json()
    assert "reference" in data and "answer" in data


def test_check_endpoint(client) -> None:
    res = client.post(
        "/api/check",
        json={
            "reference": "Customers may return items within 30 days.",
            "answer": "Customers may return items within 30 days.",
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["results"][0]["verdict"] == "SUPPORTED"


def test_check_empty_reference(client) -> None:
    res = client.post("/api/check", json={"reference": "", "answer": "Hi."})
    assert res.status_code == 400
    assert "error" in res.get_json()