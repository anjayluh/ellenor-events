from types import SimpleNamespace

import pytest

from app.db import session


@pytest.mark.parametrize(
    ("database_url", "expected_args"),
    [
        ("postgresql+psycopg://example/database", {"prepare_threshold": None}),
        ("sqlite:///test.db", {}),
    ],
)
def test_engine_connection_options(monkeypatch, database_url, expected_args):
    calls = []
    monkeypatch.setattr(session, "engine", None)
    monkeypatch.setattr(session, "settings", SimpleNamespace(sqlalchemy_database_url=database_url))
    monkeypatch.setattr(session, "create_engine", lambda url, **options: calls.append((url, options)))

    session.get_engine()

    assert calls == [(database_url, {"pool_pre_ping": True, "connect_args": expected_args})]
