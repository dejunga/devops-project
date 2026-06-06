"""Shared test setup.

Point the app at a throwaway SQLite database BEFORE importing it, so tests
need no MySQL server. The app module creates tables at import time.
"""
import os
import tempfile

_db_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.environ.pop("DB_HOST", None)  # force the sqlite fallback in app.py
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ.setdefault("STUDENT", "Test Student")
os.environ.setdefault("COLLEGE", "Test College")

import pytest
from app import app as flask_app, db, Temperature


@pytest.fixture
def client():
    flask_app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with flask_app.app_context():
        db.create_all()
        Temperature.query.delete()
        db.session.commit()
    return flask_app.test_client()
