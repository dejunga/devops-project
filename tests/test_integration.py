"""Integration tests: full request path through Flask + SQLAlchemy (SQLite)."""
from app import app as flask_app, Temperature

UA = {"User-Agent": "pytest-client"}


def test_index_loads(client):
    resp = client.get("/", headers=UA)
    assert resp.status_code == 200
    assert b"TempConverter" in resp.data
    assert b"Test Student" in resp.data
    assert b"Test College" in resp.data


def test_conversion_is_persisted(client):
    resp = client.post(
        "/", data={"celsius": "100", "submit": "Convert"},
        headers=UA, follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"212" in resp.data

    with flask_app.app_context():
        rows = Temperature.query.all()
        assert len(rows) == 1
        assert rows[0].celsius == 100.0
        assert rows[0].fahrenheit == 212.0
