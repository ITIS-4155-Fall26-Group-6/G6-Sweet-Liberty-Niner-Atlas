from datetime import date, datetime, time, timezone
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from notifications import (
    build_digest,
    calendar_items_for_day,
    decrypt_webhook,
    encrypt_webhook,
    get_or_create_preference,
    process_due_notifications,
    request_email_verification,
    verify_email_token,
)
from sql.database import Base, Local_session, engine
from sql.models import Accounts, Calendar_Object, NotificationDelivery
from sql.validation import CalendarObjectValidation, NotificationPreferenceUpdate


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def user_and_preference():
    with Local_session() as db:
        user = Accounts(username="student", email="student@example.com", password="salt$hash")
        db.add(user)
        db.commit()
        preference = get_or_create_preference(db, user.id)
        return user.id, preference.user_id


def test_webhook_is_validated_encrypted_and_never_exposed(monkeypatch):
    url = "https://discord.com/api/webhooks/123456/valid_token-value"
    encrypted = encrypt_webhook(url)
    assert encrypted != url
    assert decrypt_webhook(encrypted) == url

    valid = NotificationPreferenceUpdate(
        email_enabled=False,
        discord_enabled=True,
        digest_time="07:00",
        timezone="America/New_York",
        discord_webhook_url=url,
    )
    assert valid.discord_webhook_url == url

    with pytest.raises(ValueError):
        NotificationPreferenceUpdate(
            email_enabled=False,
            discord_enabled=True,
            digest_time="07:00",
            timezone="America/New_York",
            discord_webhook_url="https://example.com/api/webhooks/123/token",
        )


def test_calendar_timestamp_validation_rejects_mixed_timezone_formats():
    with pytest.raises(ValueError):
        CalendarObjectValidation(
            name="Mixed timestamps",
            start_time="2026-10-14T09:00:00",
            end_time="2026-10-14T10:00:00-04:00",
            info="Invalid input",
            type="Event",
        )


def test_email_verification_is_one_time_and_rate_limited(user_and_preference):
    sent = []
    now = datetime(2026, 10, 14, 12, 0)
    with Local_session() as db:
        user = db.get(Accounts, user_and_preference[0])
        request_email_verification(
            db,
            user,
            email_sender=lambda to, subject, text, html: sent.append((to, text)),
            now=now,
        )
        token = parse_qs(urlparse(sent[0][1].splitlines()[-1]).query)["verify_token"][0]

        with pytest.raises(HTTPException) as rate_error:
            request_email_verification(db, user, email_sender=lambda *args: None, now=now)
        assert rate_error.value.status_code == 429

        verify_email_token(db, token, now=now)
        preference = get_or_create_preference(db, user.id)
        assert preference.email_verified_at == now

        with pytest.raises(HTTPException):
            verify_email_token(db, token, now=now)


def test_digest_groups_sources_and_uses_local_day(user_and_preference):
    with Local_session() as db:
        user = db.get(Accounts, user_and_preference[0])
        db.add_all([
            Calendar_Object(
                owner_id=user.id,
                name="Canvas Homework",
                start_time=datetime(2026, 10, 15, 3, 59),
                end_time=datetime(2026, 10, 15, 3, 59),
                place=None,
                info="Submit chapter 4",
                type="Assignment",
                source_kind="canvas",
                source_id="canvas-1",
                source_url="https://canvas.example/assignments/1",
            ),
            Calendar_Object(
                owner_id=user.id,
                name="Campus Talk",
                start_time=datetime(2026, 10, 14, 16, 0),
                end_time=datetime(2026, 10, 14, 17, 0),
                place="Student Union",
                info="Guest speaker",
                type="Event",
                source_kind="campus",
                source_id="localist-1",
                source_url="https://campusevents.charlotte.edu/event/1",
            ),
        ])
        db.commit()

        items = calendar_items_for_day(db, user.id, date(2026, 10, 14), "America/New_York")
        assert [item.name for item in items] == ["Campus Talk", "Canvas Homework"]
        subject, text_body, html_body, content, embeds = build_digest(
            user, items, date(2026, 10, 14), "America/New_York"
        )
        assert "Wednesday, October 14, 2026" in subject
        assert "Assignments" in text_body
        assert "Campus Events" in text_body
        assert "View source" in html_body
        assert len(embeds) == 2


def test_empty_digest_is_sent_once_per_channel(user_and_preference):
    email_calls = []
    discord_calls = []
    now = datetime(2026, 10, 14, 12, 0)
    with Local_session() as db:
        preference = get_or_create_preference(db, user_and_preference[0])
        preference.email_enabled = True
        preference.email_verified_at = now
        preference.discord_enabled = True
        preference.discord_webhook_encrypted = encrypt_webhook(
            "https://discord.com/api/webhooks/123456/valid_token-value"
        )
        preference.digest_time = time(7, 0)
        preference.timezone = "America/New_York"
        db.commit()

    send_count = process_due_notifications(
        now=now,
        email_sender=lambda *args: email_calls.append(args),
        discord_sender=lambda *args: discord_calls.append(args),
    )
    assert send_count == 2
    assert "all clear" in email_calls[0][2].lower()
    assert "all clear" in discord_calls[0][1].lower()
    assert process_due_notifications(
        now=now,
        email_sender=lambda *args: email_calls.append(args),
        discord_sender=lambda *args: discord_calls.append(args),
    ) == 0

    with Local_session() as db:
        deliveries = list(db.execute(select(NotificationDelivery)).scalars())
        assert {(delivery.channel, delivery.status) for delivery in deliveries} == {
            ("email", "sent"),
            ("discord", "sent"),
        }


def test_failed_channel_retries_without_blocking_success(user_and_preference):
    now = datetime(2026, 10, 14, 12, 0)
    with Local_session() as db:
        preference = get_or_create_preference(db, user_and_preference[0])
        preference.email_enabled = True
        preference.email_verified_at = now
        preference.discord_enabled = True
        preference.discord_webhook_encrypted = encrypt_webhook(
            "https://discord.com/api/webhooks/123456/valid_token-value"
        )
        preference.digest_time = time(7, 0)
        db.commit()

    delivered = process_due_notifications(
        now=now,
        email_sender=lambda *args: None,
        discord_sender=lambda *args: (_ for _ in ()).throw(RuntimeError("secret details")),
    )
    assert delivered == 1
    with Local_session() as db:
        rows = {row.channel: row for row in db.execute(select(NotificationDelivery)).scalars()}
        assert rows["email"].status == "sent"
        assert rows["discord"].status == "retrying"
        assert rows["discord"].attempts == 1
        assert rows["discord"].next_attempt_at == datetime(2026, 10, 14, 12, 5)
        assert "secret details" not in rows["discord"].last_error


def test_dst_day_boundaries_include_the_full_local_day(user_and_preference):
    with Local_session() as db:
        user_id = user_and_preference[0]
        db.add(Calendar_Object(
            owner_id=user_id,
            name="Late DST event",
            start_time=datetime(2026, 11, 2, 4, 30),
            end_time=datetime(2026, 11, 2, 4, 45),
            place=None,
            info="After the clocks change",
            type="Event",
            source_kind="custom",
        ))
        db.commit()
        items = calendar_items_for_day(db, user_id, date(2026, 11, 1), "America/New_York")
        assert [item.name for item in items] == ["Late DST event"]
