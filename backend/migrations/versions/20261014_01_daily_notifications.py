"""Add daily calendar notifications and event source metadata."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from alembic import op
import sqlalchemy as sa


revision = "20261014_01"
down_revision = None
branch_labels = None
depends_on = None


def _table_names():
    return set(sa.inspect(op.get_bind()).get_table_names())


def _column_names(table_name):
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table_name)}


def _index_names(table_name):
    return {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table_name)}


def _parse_sqlite_datetime(value):
    if value is None or isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def _convert_existing_calendar_times(to_utc):
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, start_time, end_time FROM calendar_objects")).mappings()
    eastern = ZoneInfo("America/New_York")
    for row in rows:
        values = {}
        for column in ("start_time", "end_time"):
            parsed = _parse_sqlite_datetime(row[column])
            if parsed is None:
                values[column] = None
            elif to_utc:
                values[column] = parsed.replace(tzinfo=eastern).astimezone(timezone.utc).replace(tzinfo=None)
            else:
                values[column] = parsed.replace(tzinfo=timezone.utc).astimezone(eastern).replace(tzinfo=None)
        connection.execute(
            sa.text("UPDATE calendar_objects SET start_time=:start_time, end_time=:end_time WHERE id=:id"),
            {"id": row["id"], **values},
        )


def upgrade():
    tables = _table_names()
    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("username", sa.String(50), nullable=True),
            sa.Column("email", sa.String(50), nullable=True),
            sa.Column("password", sa.String(255), nullable=False),
            sa.UniqueConstraint("username"),
            sa.UniqueConstraint("email"),
        )
        op.create_index("ix_users_id", "users", ["id"])

    if "calendar_objects" not in tables:
        op.create_table(
            "calendar_objects",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(50)),
            sa.Column("start_time", sa.DateTime()),
            sa.Column("end_time", sa.DateTime()),
            sa.Column("place", sa.String(50), nullable=True),
            sa.Column("info", sa.String(255), nullable=False),
            sa.Column("type", sa.String(25)),
            sa.Column("source_kind", sa.String(25), nullable=False, server_default="custom"),
            sa.Column("source_id", sa.String(255), nullable=True),
            sa.Column("source_url", sa.String(1000), nullable=True),
            sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id")),
        )
    else:
        columns = _column_names("calendar_objects")
        if "source_kind" not in columns:
            op.add_column("calendar_objects", sa.Column("source_kind", sa.String(25), nullable=False, server_default="custom"))
        if "source_id" not in columns:
            op.add_column("calendar_objects", sa.Column("source_id", sa.String(255), nullable=True))
        if "source_url" not in columns:
            op.add_column("calendar_objects", sa.Column("source_url", sa.String(1000), nullable=True))
        _convert_existing_calendar_times(to_utc=True)

    if "uq_calendar_owner_source" not in _index_names("calendar_objects"):
        op.create_index(
            "uq_calendar_owner_source",
            "calendar_objects",
            ["owner_id", "source_kind", "source_id"],
            unique=True,
        )

    tables = _table_names()
    if "notification_preferences" not in tables:
        op.create_table(
            "notification_preferences",
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
            sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("discord_enabled", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("discord_webhook_encrypted", sa.Text(), nullable=True),
            sa.Column("digest_time", sa.Time(), nullable=False, server_default="07:00:00"),
            sa.Column("timezone", sa.String(64), nullable=False, server_default="America/New_York"),
            sa.Column("email_verified_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        )
    if "email_verification_tokens" not in tables:
        op.create_table(
            "email_verification_tokens",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("consumed_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_email_verification_tokens_user_id", "email_verification_tokens", ["user_id"])
        op.create_index("ix_email_verification_tokens_expires_at", "email_verification_tokens", ["expires_at"])
    if "notification_deliveries" not in tables:
        op.create_table(
            "notification_deliveries",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("channel", sa.String(16), nullable=False),
            sa.Column("local_date", sa.Date(), nullable=False),
            sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_attempt_at", sa.DateTime(), nullable=True),
            sa.Column("sent_at", sa.DateTime(), nullable=True),
            sa.Column("last_error", sa.String(255), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        )
        op.create_index("ix_notification_deliveries_user_id", "notification_deliveries", ["user_id"])
        op.create_index("ix_notification_deliveries_next_attempt_at", "notification_deliveries", ["next_attempt_at"])
        op.create_index(
            "uq_notification_delivery_day",
            "notification_deliveries",
            ["user_id", "channel", "local_date"],
            unique=True,
        )


def downgrade():
    tables = _table_names()
    if "notification_deliveries" in tables:
        op.drop_table("notification_deliveries")
    if "email_verification_tokens" in tables:
        op.drop_table("email_verification_tokens")
    if "notification_preferences" in tables:
        op.drop_table("notification_preferences")
    if "calendar_objects" in _table_names():
        _convert_existing_calendar_times(to_utc=False)
        if "uq_calendar_owner_source" in _index_names("calendar_objects"):
            op.drop_index("uq_calendar_owner_source", table_name="calendar_objects")
        columns = _column_names("calendar_objects")
        for column in ("source_url", "source_id", "source_kind"):
            if column in columns:
                op.drop_column("calendar_objects", column)
