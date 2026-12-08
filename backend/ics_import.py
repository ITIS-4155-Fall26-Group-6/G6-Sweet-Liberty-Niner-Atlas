"""Fetch public Canvas ICS feeds and convert VEVENTs to calendar model fields.

Keep network access and ICS parsing separate so each can be debugged and tested
without requiring a live Canvas feed.
"""

import ipaddress
import socket
from datetime import date, datetime, time, timezone
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from fastapi import HTTPException


MAX_ICS_BYTES = 2 * 1024 * 1024
MAX_ICS_EVENTS = 1000


def _validate_public_https_url(url: str) -> None:
    """Reject non-HTTPS and non-public hosts before each outbound request."""
    try:
        parsed_url = urlsplit(url)
        port = parsed_url.port
    except ValueError:
        raise HTTPException(status_code=422, detail="Enter a valid calendar URL.")
    if (
        parsed_url.scheme.lower() != "https"
        or not parsed_url.hostname
        or parsed_url.username
        or parsed_url.password
        or port not in (None, 443)
        or parsed_url.fragment
    ):
        raise HTTPException(
            status_code=422,
            detail="The calendar URL must be a public HTTPS URL.",
        )

    hostname = parsed_url.hostname
    try:
        addresses = {
            ipaddress.ip_address(result[4][0])
            for result in socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
        }
    except (OSError, ValueError):
        raise HTTPException(status_code=422, detail="The calendar URL host could not be resolved.")

    if not addresses or any(not address.is_global for address in addresses):
        raise HTTPException(
            status_code=422,
            detail="The calendar URL must resolve only to public IP addresses.",
        )


def fetch_ics(url: str) -> str:
    """Download a bounded ICS feed, validating every redirect destination."""
    session = requests.Session()
    session.trust_env = False
    current_url = url

    for redirect_count in range(4):
        # Redirects are checked individually; do not let a public feed redirect
        # the backend to a private network or an untrusted non-HTTPS URL.
        _validate_public_https_url(current_url)
        try:
            response = session.get(
                current_url,
                allow_redirects=False,
                stream=True,
                timeout=(5, 15),
                headers={"User-Agent": "NinerAtlasCalendar/1.0"},
            )
        except requests.RequestException as error:
            raise HTTPException(status_code=502, detail="Could not download the Canvas calendar.") from error

        with response:
            if response.is_redirect:
                location = response.headers.get("Location")
                if not location or redirect_count == 3:
                    raise HTTPException(status_code=502, detail="The calendar URL redirected too many times.")
                current_url = urljoin(current_url, location)
                continue

            if response.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail=f"The calendar server returned HTTP {response.status_code}.",
                )

            content = bytearray()
            try:
                for chunk in response.iter_content(chunk_size=16 * 1024):
                    content.extend(chunk)
                    if len(content) > MAX_ICS_BYTES:
                        raise HTTPException(status_code=413, detail="The calendar feed is too large.")
            except requests.RequestException as error:
                raise HTTPException(status_code=502, detail="Could not read the Canvas calendar feed.") from error

            return bytes(content).decode("utf-8-sig", errors="replace")

    raise HTTPException(status_code=502, detail="Could not download the Canvas calendar.")


def _unescape_ics_text(value: str) -> str:
    return (
        value.replace("\\N", "\n")
        .replace("\\n", "\n")
        .replace("\\,", ",")
        .replace("\\;", ";")
        .replace("\\\\", "\\")
    )


def _parse_content_line(line: str) -> tuple[str, dict[str, str], str] | None:
    """Split an ICS property into its name, parameters, and raw value."""
    header, separator, value = line.partition(":")
    if not separator:
        return None

    parts = header.split(";")
    parameters = {}
    for part in parts[1:]:
        key, separator, parameter_value = part.partition("=")
        if separator:
            parameters[key.upper()] = parameter_value.strip('"')
    return parts[0].upper(), parameters, value


def _parse_ics_datetime(value: str, tzid: str | None, client_zone: ZoneInfo) -> datetime:
    """Convert timed values to the browser timezone; preserve all-day dates."""
    if len(value) == 8 and "T" not in value:
        return datetime.combine(date.fromisoformat(f"{value[:4]}-{value[4:6]}-{value[6:8]}"), time.min)

    if value.endswith("Z"):
        value = value[:-1]
        source_zone = timezone.utc
    elif tzid:
        try:
            source_zone = ZoneInfo(tzid)
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise HTTPException(status_code=422, detail=f"Unsupported calendar timezone: {tzid}.") from error
    else:
        source_zone = client_zone

    parsed_value = None
    for value_format in ("%Y%m%dT%H%M%S", "%Y%m%dT%H%M"):
        try:
            parsed_value = datetime.strptime(value, value_format)
            break
        except ValueError:
            continue
    if parsed_value is None:
        raise HTTPException(status_code=422, detail="The calendar contains an invalid event date.")

    return parsed_value.replace(tzinfo=source_zone).astimezone(client_zone).replace(tzinfo=None)


def parse_ics_events(content: str, client_timezone: str) -> list[dict[str, object]]:
    """Parse VEVENTs into fields accepted by Calendar_Object.

    ICS line folding is removed before properties are parsed. Naive values are
    interpreted in the supplied client timezone; the model stores naive local
    datetimes, matching the existing manually-created calendar events.
    """
    try:
        client_zone = ZoneInfo(client_timezone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise HTTPException(status_code=422, detail="Choose a valid timezone in your browser.") from error

    unfolded_lines: list[str] = []
    for line in content.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        # RFC 5545 folds long properties by starting continuation lines with
        # whitespace; remove only that first continuation character.
        if line.startswith((" ", "\t")) and unfolded_lines:
            unfolded_lines[-1] += line[1:]
        else:
            unfolded_lines.append(line)

    if "BEGIN:VCALENDAR" not in unfolded_lines or "END:VCALENDAR" not in unfolded_lines:
        raise HTTPException(status_code=422, detail="The URL did not return a valid ICS calendar.")

    events: list[dict[str, object]] = []
    current_event: dict[str, tuple[dict[str, str], str]] | None = None
    for line in unfolded_lines:
        if line.upper() == "BEGIN:VEVENT":
            current_event = {}
        elif line.upper() == "END:VEVENT":
            if current_event is None:
                continue
            summary = _unescape_ics_text(current_event.get("SUMMARY", ({}, ""))[1]).strip()
            start_entry = current_event.get("DTSTART")
            if not summary or start_entry is None:
                current_event = None
                continue

            start_parameters, start_value = start_entry
            start_time = _parse_ics_datetime(
                start_value, start_parameters.get("TZID"), client_zone
            )
            end_entry = current_event.get("DTEND")
            # All-day events commonly use an exclusive DTEND; retaining it
            # makes the calendar show the full date range.
            end_time = start_time
            if end_entry:
                end_parameters, end_value = end_entry
                end_time = _parse_ics_datetime(
                    end_value, end_parameters.get("TZID"), client_zone
                )

            description = _unescape_ics_text(current_event.get("DESCRIPTION", ({}, ""))[1]).strip()
            location = _unescape_ics_text(current_event.get("LOCATION", ({}, ""))[1]).strip()
            events.append(
                {
                    "name": summary[:50],
                    "start_time": start_time,
                    "end_time": end_time,
                    "place": location[:50] or None,
                    "info": (description or "Imported from Canvas")[:255],
                    "type": "Assignment" if "assignment" in summary.lower() else "Course",
                }
            )
            if len(events) > MAX_ICS_EVENTS:
                raise HTTPException(status_code=413, detail="The calendar contains too many events.")
            current_event = None
        elif current_event is not None:
            property_value = _parse_content_line(line)
            if property_value:
                key, parameters, value = property_value
                current_event[key] = (parameters, value)

    if not events:
        raise HTTPException(status_code=422, detail="No importable events were found in this calendar.")
    return events
