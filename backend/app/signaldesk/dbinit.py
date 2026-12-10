"""Local-SQLite bootstrap for SignalDesk tables.

Why not `alembic upgrade head` locally: the template's legacy migrations
contain Postgres-only ALTERs that SQLite cannot execute (verified
2026-12-10). For a fresh local SQLite file we create only the SignalDesk
tables via metadata; Postgres deployments use the Alembic chain, where
c1signaldesk01 applies normally. Idempotent.
"""

from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlmodel import SQLModel

import app.models  # noqa: F401  (registers all tables on the metadata)

_SIGNALDESK_TABLES = {
    "signaldesk_report",
    "signaldesk_evidence",
    "signaldesk_portfolio",
    "signaldesk_position",
    "signaldesk_paper_order",
}

_done: set[int] = set()


def ensure_signaldesk_tables(engine: Engine) -> None:
    key = id(engine)
    if key in _done:
        return
    existing = set(inspect(engine).get_table_names())
    if _SIGNALDESK_TABLES.issubset(existing):
        _done.add(key)
        return
    tables = [
        t
        for name, t in SQLModel.metadata.tables.items()
        if name in _SIGNALDESK_TABLES
    ]
    SQLModel.metadata.create_all(engine, tables=tables)
    _done.add(key)
