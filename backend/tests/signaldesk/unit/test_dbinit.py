"""SQLite bootstrap for SignalDesk tables (idempotent, no Alembic)."""

from sqlalchemy import create_engine, inspect
from sqlmodel import SQLModel

from app.signaldesk import dbinit


def test_creates_missing_tables_and_caches_engine(tmp_path):
    dbinit._done.clear()
    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")

    dbinit.ensure_signaldesk_tables(engine)

    assert dbinit._SIGNALDESK_TABLES <= set(inspect(engine).get_table_names())
    assert id(engine) in dbinit._done
    # Second call hits the in-process engine cache and returns immediately.
    dbinit.ensure_signaldesk_tables(engine)
    dbinit._done.clear()


def test_existing_tables_are_marked_done(tmp_path):
    dbinit._done.clear()
    engine = create_engine(f"sqlite:///{tmp_path / 'exists.db'}")
    SQLModel.metadata.create_all(engine)

    dbinit.ensure_signaldesk_tables(engine)

    assert id(engine) in dbinit._done
    dbinit._done.clear()
