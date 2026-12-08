from datetime import datetime

import pytest
from fastapi.testclient import TestClient

import main
from auth import create_token
from sql.database import Base, Local_session, engine
from sql.models import Accounts


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Local_session() as db:
        db.add(Accounts(username="api-user", email="api@example.com", password="salt$hash"))
        db.commit()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers():
    return {"Authorization": f"Bearer {create_token({'sub': 'api-user'})}"}


def test_preferences_are_private_and_default_off(client, auth_headers):
    response = client.get("/notifications/preferences", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {
        "email_enabled": False,
        "email_verified": False,
        "discord_enabled": False,
        "discord_configured": False,
        "digest_time": "07:00",
        "timezone": "America/New_York",
    }
    assert "webhook" not in response.text.lower()
    assert client.get("/notifications/preferences").status_code in {401, 403}


def test_preference_guards_and_webhook_redaction(client, auth_headers):
    unverified = client.put(
        "/notifications/preferences",
        headers=auth_headers,
        json={
            "email_enabled": True,
            "discord_enabled": False,
            "digest_time": "07:00",
            "timezone": "America/New_York",
        },
    )
    assert unverified.status_code == 409

    invalid_webhook = client.put(
        "/notifications/preferences",
        headers=auth_headers,
        json={
            "email_enabled": False,
            "discord_enabled": True,
            "digest_time": "08:30",
            "timezone": "America/New_York",
            "discord_webhook_url": "https://example.com/api/webhooks/1/token",
        },
    )
    assert invalid_webhook.status_code == 422

    webhook = "https://discord.com/api/webhooks/123456/valid_token-value"
    saved = client.put(
        "/notifications/preferences",
        headers=auth_headers,
        json={
            "email_enabled": False,
            "discord_enabled": True,
            "digest_time": "08:30",
            "timezone": "America/New_York",
            "discord_webhook_url": webhook,
        },
    )
    assert saved.status_code == 200
    assert saved.json()["discord_configured"] is True
    assert webhook not in saved.text


def test_calendar_payload_is_backward_compatible_and_deduplicates_imports(client, auth_headers):
    payload = {
        "name": "Campus Event",
        "start_time": "2026-10-14T13:00:00-04:00",
        "end_time": "2026-10-14T14:00:00-04:00",
        "place": "Union",
        "info": "Details",
        "type": "Event",
        "source_kind": "campus",
        "source_id": "localist-100",
        "source_url": "https://campusevents.charlotte.edu/event/100",
    }
    created = client.post("/calendar", headers=auth_headers, json=payload)
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == "Campus Event"
    assert body["start_time"] == "2026-10-14T17:00:00Z"
    assert body["source_kind"] == "campus"
    assert client.post("/calendar", headers=auth_headers, json=payload).status_code == 409

    listed = client.get("/calendar", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == body["id"]

    legacy_payload = {
        "name": "Custom Event",
        "start_time": "2026-10-14T09:00:00-04:00",
        "end_time": "2026-10-14T10:00:00-04:00",
        "place": None,
        "info": "Legacy-compatible fields",
        "type": "Event",
    }
    legacy = client.post("/calendar", headers=auth_headers, json=legacy_payload)
    assert legacy.status_code == 201
    assert legacy.json()["source_kind"] == "custom"
