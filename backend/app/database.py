
from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import (
    DeclarativeBase,
    Session,
    sessionmaker,
)

from .config import settings


is_sqlite = settings.database_url.startswith("sqlite")

connect_args = (
    {"check_same_thread": False}
    if is_sqlite
    else {}
)

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_timeout=20,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


PRODUCT_COMPAT_COLUMNS = {
    "brand": "VARCHAR(120)",
    "model": "VARCHAR(160)",
    "specifications": "JSON",
    "features": "JSON",
    "highlights": "JSON",
    "compatibility": "JSON",
    "warranty": "VARCHAR(240)",
    "advantages": "JSON",
    "limitations": "JSON",
    "metadata": "JSON",
    "availability": "VARCHAR(40)",
    "low_stock_threshold": "INTEGER",
}

ORDER_COMPAT_COLUMNS = {
    "user_id": "INTEGER",
    "idempotency_key": "VARCHAR(120)",
}

CONVERSATION_MESSAGE_COMPAT_COLUMNS = {
    "product_ids": "JSON",
}

CONVERSATION_COMPAT_COLUMNS = {
    "user_id": "INTEGER",
}


def ensure_compatible_schema() -> None:
    """Add only new columns to an existing catalog.

    This keeps existing local data usable while a reviewed migration system is
    introduced. No columns or rows are removed.
    """
    inspector = inspect(engine)
    if "products" not in inspector.get_table_names():
        return

    existing = {column["name"] for column in inspector.get_columns("products")}
    with engine.begin() as connection:
        for name, definition in PRODUCT_COMPAT_COLUMNS.items():
            if name not in existing:
                connection.execute(
                    text(f'ALTER TABLE products ADD COLUMN "{name}" {definition}')
                )
        connection.execute(
            text(
                "UPDATE products SET low_stock_threshold = 5 "
                "WHERE low_stock_threshold IS NULL"
            )
        )
        if "orders" in inspector.get_table_names():
            order_columns = {column["name"] for column in inspector.get_columns("orders")}
            for name, definition in ORDER_COMPAT_COLUMNS.items():
                if name not in order_columns:
                    connection.execute(
                        text(f'ALTER TABLE orders ADD COLUMN "{name}" {definition}')
                    )
        if "conversation_messages" in inspector.get_table_names():
            message_columns = {
                column["name"] for column in inspector.get_columns("conversation_messages")
            }
            for name, definition in CONVERSATION_MESSAGE_COMPAT_COLUMNS.items():
                if name not in message_columns:
                    connection.execute(
                        text(
                            f'ALTER TABLE conversation_messages '
                            f'ADD COLUMN "{name}" {definition}'
                        )
                    )
        if "conversations" in inspector.get_table_names():
            conversation_columns = {
                column["name"] for column in inspector.get_columns("conversations")
            }
            for name, definition in CONVERSATION_COMPAT_COLUMNS.items():
                if name not in conversation_columns:
                    connection.execute(
                        text(f'ALTER TABLE conversations ADD COLUMN "{name}" {definition}')
                    )
        connection.execute(
            text(
                "UPDATE products SET availability = CASE "
                "WHEN stock <= 0 THEN 'out_of_stock' "
                "WHEN stock <= low_stock_threshold THEN 'low_stock' "
                "ELSE 'in_stock' END "
                "WHERE availability IS NULL"
            )
        )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
