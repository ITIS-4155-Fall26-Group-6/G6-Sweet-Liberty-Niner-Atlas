"""Add a weekly calendar email after a successful login, without replacing any routes.

Install once after the existing FastAPI routes have been declared:

    from signin_email_hook import install_signin_email
    install_signin_email(app)
"""

import logging
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from starlette.background import BackgroundTask, BackgroundTasks

logger = logging.getLogger(__name__)

# Calendar_Object stores local, timezone-naive datetimes in this project.
CALENDAR_TIMEZONE = ZoneInfo("America/New_York")


async def send_week_ahead_login_email(username: str) -> None:
    """Email the user's events dated today through the same date next week.

    A new DB session is used because request-scoped sessions are closed after
    the login request. The existing HTML email template and SMTP sender are reused.
    """
    from sqlalchemy import select

    from notifications import sendEmail
    from sql.database import Local_session
    from sql.models import Accounts, Calendar_Object

    today = datetime.now(CALENDAR_TIMEZONE).date()
    range_start = datetime.combine(today, time.min)
    range_end = range_start + timedelta(days=8)  # exclusive: includes all of day 7

    with Local_session() as db:
        user = db.execute(
            select(Accounts).where(Accounts.username == username)
        ).scalar_one_or_none()
        if user is None or not user.email:
            return

        events = db.execute(
            select(Calendar_Object)
            .where(
                Calendar_Object.owner_id == user.id,
                Calendar_Object.start_time >= range_start,
                Calendar_Object.start_time < range_end,
            )
            .order_by(Calendar_Object.start_time.asc())
        ).scalars().all()

        await sendEmail(user, events)


async def _send_safely(username: str) -> None:
    try:
        await send_week_ahead_login_email(username)
    except Exception:
        # A mail-server error should not affect a successfully authenticated user.
        logger.exception("Unable to send sign-in events email for %s", username)


def install_signin_email(app) -> None:
    """Register an additive middleware; existing login logic remains untouched."""

    @app.middleware("http")
    async def email_after_successful_login(request, call_next):
        if request.method != "POST" or request.url.path != "/login":
            return await call_next(request)

        # Read only the username, never log or retain the password.
        username = None
        try:
            data = await request.json()
            if isinstance(data, dict):
                username = data.get("username")
        except (ValueError, UnicodeError):
            pass  # Let the existing login handler validate the request.

        response = await call_next(request)
        if response.status_code == 200 and isinstance(username, str) and username:
            existing_background = getattr(response, "background", None)
            if existing_background is None:
                response.background = BackgroundTask(_send_safely, username)
            else:
                # Keep any existing background tasks intact.
                tasks = BackgroundTasks()
                tasks.add_task(existing_background)
                tasks.add_task(_send_safely, username)
                response.background = tasks

        return response
