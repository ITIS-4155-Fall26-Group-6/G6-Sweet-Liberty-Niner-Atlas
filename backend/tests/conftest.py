import os
import tempfile
from pathlib import Path


TEST_DATABASE_PATH = Path(tempfile.gettempdir()) / "niner_atlas_notifications_test.db"
if TEST_DATABASE_PATH.exists():
    TEST_DATABASE_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE_PATH.as_posix()}"
os.environ["KEY"] = "test-auth-key-that-is-long-enough-for-tests"
os.environ["NOTIFICATION_ENCRYPTION_KEY"] = "test-notification-encryption-key-32-chars"
os.environ["NOTIFICATIONS_ENABLED"] = "false"


def pytest_sessionfinish(session, exitstatus):
    try:
        from sql.database import engine
        engine.dispose()
    except ImportError:
        pass
    if TEST_DATABASE_PATH.exists():
        TEST_DATABASE_PATH.unlink()
