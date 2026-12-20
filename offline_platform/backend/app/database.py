"""SQLite engine, session factory and schema bootstrap."""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from . import config


class Base(DeclarativeBase):
    pass


config.ensure_data_dir()

engine = create_engine(
    config.DATABASE_URL,
    connect_args={'check_same_thread': False, 'timeout': 60},
    future=True,
    # Headroom for bursts of parallel API traffic (e.g. the Android app's
    # full-speed LAN sync). Long-lived sessions are never held while large
    # files stream — the media file endpoint closes its session first —
    # so a modest pool with generous overflow absorbs spikes cleanly.
    pool_size=10,
    max_overflow=20,
    pool_timeout=10,
)


@event.listens_for(engine, 'connect')
def _sqlite_pragmas(dbapi_connection, _record):
    cursor = dbapi_connection.cursor()
    cursor.execute('PRAGMA foreign_keys=ON')
    cursor.execute('PRAGMA journal_mode=WAL')
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def _table_columns(connection, table: str) -> set[str]:
    return {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(%s)' % table)}


def _migrate_schema() -> None:
    """Add columns introduced after the first release without dropping user data."""
    with engine.begin() as connection:
        columns = _table_columns(connection, 'lessons')
        if 'group_title' not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE lessons ADD COLUMN group_title VARCHAR(700) "
                "NOT NULL DEFAULT ''"
            )

        course_columns = _table_columns(connection, 'courses')
        if 'provider' not in course_columns:
            connection.exec_driver_sql(
                "ALTER TABLE courses ADD COLUMN provider VARCHAR(300) "
                "NOT NULL DEFAULT ''"
            )

        state_columns = _table_columns(connection, 'course_state')
        added_learning_status = 'learning_status' not in state_columns
        for column, definition in (
            ('learning_status', "VARCHAR(24) NOT NULL DEFAULT 'not_started'"),
            ('started_at', 'DATETIME'),
            ('last_studied_at', 'DATETIME'),
            ('paused_at', 'DATETIME'),
        ):
            if column not in state_columns:
                connection.exec_driver_sql(
                    'ALTER TABLE course_state ADD COLUMN %s %s' % (column, definition)
                )
        if added_learning_status:
            # Existing databases recorded activity through last_lesson_id/last_accessed.
            # Preserve that history as in-progress learning after the schema upgrade.
            connection.exec_driver_sql(
                "UPDATE course_state SET learning_status = 'in_progress', "
                "started_at = COALESCE(started_at, last_accessed), "
                "last_studied_at = COALESCE(last_studied_at, last_accessed) "
                "WHERE last_lesson_id IS NOT NULL OR last_accessed IS NOT NULL"
            )


def init_db() -> None:
    from . import models  # noqa: F401  (register mappings before create_all)

    Base.metadata.create_all(bind=engine)
    _migrate_schema()
    with SessionLocal() as session:
        from .services.settings import seed_defaults

        seed_defaults(session)


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
