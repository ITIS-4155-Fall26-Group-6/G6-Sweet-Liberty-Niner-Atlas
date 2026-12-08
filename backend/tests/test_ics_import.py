from datetime import datetime

import pytest
from fastapi import HTTPException

from ics_import import parse_ics_events


def test_parse_ics_unfolds_text_and_converts_timezone():
    content = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
SUMMARY:Assignment: Read the chapter
DTSTART;TZID=America/New_York:20261102T090000
DTEND;TZID=America/New_York:20261102T100000
LOCATION:Atkins Library
DESCRIPTION:Read chapter one\\nand take notes 
 on the lecture.
END:VEVENT
END:VCALENDAR
"""

    events = parse_ics_events(content, "America/Los_Angeles")

    assert events == [
        {
            "name": "Assignment: Read the chapter",
            "start_time": datetime(2026, 11, 2, 6, 0),
            "end_time": datetime(2026, 11, 2, 7, 0),
            "place": "Atkins Library",
            "info": "Read chapter one\nand take notes on the lecture.",
            "type": "Assignment",
        }
    ]


def test_parse_ics_supports_all_day_and_utc_events():
    content = """BEGIN:VCALENDAR
BEGIN:VEVENT
SUMMARY:Course Meeting
DTSTART:20261022T140000Z
DTEND:20261022T150000Z
END:VEVENT
BEGIN:VEVENT
SUMMARY:Fall Break
DTSTART;VALUE=DATE:20261023
DTEND;VALUE=DATE:20261024
END:VEVENT
END:VCALENDAR
"""

    events = parse_ics_events(content, "America/New_York")

    assert events[0]["start_time"] == datetime(2026, 10, 22, 10, 0)
    assert events[1]["start_time"] == datetime(2026, 10, 23, 0, 0)
    assert events[1]["end_time"] == datetime(2026, 10, 24, 0, 0)


@pytest.mark.parametrize(
    ("content", "timezone"),
    [
        ("not an ICS file", "UTC"),
        ("BEGIN:VCALENDAR\nEND:VCALENDAR", "Invalid/Timezone"),
    ],
)
def test_parse_ics_rejects_invalid_calendar_data(content, timezone):
    with pytest.raises(HTTPException):
        parse_ics_events(content, timezone)


def test_rejects_calendar_urls_that_resolve_to_private_addresses(monkeypatch):
    import ics_import

    monkeypatch.setattr(
        ics_import.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(None, None, None, None, ("10.0.0.5", 443))],
    )

    with pytest.raises(HTTPException, match="public IP"):
        ics_import._validate_public_https_url("https://canvas.example.edu/calendar.ics")


@pytest.mark.parametrize("url", ["http://canvas.example.edu/calendar.ics", "https://user@canvas.example.edu/calendar.ics"])
def test_rejects_non_https_or_credentialed_calendar_urls(url):
    import ics_import

    with pytest.raises(HTTPException):
        ics_import._validate_public_https_url(url)
