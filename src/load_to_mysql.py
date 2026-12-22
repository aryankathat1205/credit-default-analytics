"""Safely upsert the cleaned CSV into credit_risk_db.credit_clients.

The schema is applied separately using sql/schema.sql. This loader never creates,
deletes, or truncates a database or table. All row changes are one transaction.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import MetaData, Table, create_engine, inspect, text
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.engine import URL


PROJECT_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = PROJECT_DIR / "data/processed/credit_clients_cleaned.csv"
TABLE_NAME = "credit_clients"
KEY = "customer_id"
TARGET = "default_payment_next_month"
OVERDUE = "any_overdue_payment"
BATCH_SIZE = 1_000


def database_url() -> URL:
    """Read connection details from local environment variables or an ignored .env."""
    load_dotenv(PROJECT_DIR / ".env")
    name = os.getenv("DB_NAME", "credit_risk_db")
    user = os.getenv("DB_USER", "")
    password = os.getenv("DB_PASSWORD", "")
    socket = os.getenv("DB_SOCKET", "/tmp/mysql.sock")
    if name != "credit_risk_db":
        raise ValueError("DB_NAME must be credit_risk_db for this project.")
    if not user or not password:
        raise ValueError("Set DB_USER and DB_PASSWORD in the environment or local .env file.")
    query = {"unix_socket": socket} if socket else {}
    return URL.create(
        "mysql+pymysql",
        username=user,
        password=password,
        host=None if socket else os.getenv("DB_HOST", "127.0.0.1"),
        port=None if socket else int(os.getenv("DB_PORT", "3306")),
        database=name,
        query=query,
    )


def read_and_validate_csv() -> pd.DataFrame:
    """Reject incomplete or unexpected inputs before touching MySQL."""
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Cleaned CSV not found: {CSV_PATH}")
    frame = pd.read_csv(CSV_PATH)
    if len(frame) != 30_000 or len(frame.columns) != 28:
        raise ValueError("Expected the verified UCI export: 30,000 rows and 28 columns.")
    if frame.columns.duplicated().any() or frame.isna().any().any():
        raise ValueError("CSV has duplicate column names or missing values.")
    if frame[KEY].duplicated().any() or (frame[KEY] <= 0).any():
        raise ValueError("Customer IDs must be positive and unique.")
    if not frame[TARGET].isin([0, 1]).all() or not frame[OVERDUE].isin([0, 1]).all():
        raise ValueError("Target and overdue indicator must contain only 0 and 1.")
    if int(frame[TARGET].sum()) != 6_636 or int(frame[OVERDUE].sum()) != 10_069:
        raise ValueError("CSV totals differ from the independently verified source export.")
    status_columns = [f"payment_status_{month}" for month in ("apr", "may", "jun", "jul", "aug", "sep")]
    if not frame[OVERDUE].eq(frame[status_columns].gt(0).any(axis=1).astype(int)).all():
        raise ValueError("CSV overdue indicator disagrees with the six repayment statuses.")
    return frame


def validate_table_structure(engine, csv_columns: list[str]) -> Table:
    """Require the project table with exactly the CSV's fields."""
    inspector = inspect(engine)
    if not inspector.has_table(TABLE_NAME):
        raise RuntimeError("credit_clients table is missing. Apply sql/schema.sql first.")
    engine_name = inspector.get_table_options(TABLE_NAME).get("mysql_engine", "").upper()
    if engine_name != "INNODB":
        raise RuntimeError("credit_clients must use InnoDB for transactional rollback.")
    metadata = MetaData()
    table = Table(TABLE_NAME, metadata, autoload_with=engine)
    if set(table.columns.keys()) != set(csv_columns):
        raise RuntimeError("credit_clients columns differ from the cleaned CSV. No rows were loaded.")
    if [column.name for column in table.primary_key.columns] != [KEY]:
        raise RuntimeError("credit_clients must have customer_id as its primary key.")
    return table


def load(frame: pd.DataFrame) -> None:
    engine = create_engine(database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 5})
    try:
        table = validate_table_structure(engine, frame.columns.tolist())
        records = frame.to_dict(orient="records")
        with engine.begin() as connection:
            for start in range(0, len(records), BATCH_SIZE):
                batch = records[start : start + BATCH_SIZE]
                statement = mysql_insert(table).values(batch)
                updates = {
                    column.name: statement.inserted[column.name]
                    for column in table.columns
                    if column.name != KEY
                }
                connection.execute(statement.on_duplicate_key_update(**updates))

            result = connection.execute(text(
                "SELECT COUNT(*) AS customers, COUNT(DISTINCT customer_id) AS unique_ids, "
                "SUM(default_payment_next_month) AS defaults, "
                "SUM(any_overdue_payment) AS overdue FROM credit_clients"
            )).one()
            expected = (len(frame), frame[KEY].nunique(), int(frame[TARGET].sum()), int(frame[OVERDUE].sum()))
            observed = tuple(int(value) for value in result)
            if observed != expected:
                raise RuntimeError(f"Database totals {observed} differ from CSV totals {expected}; transaction rolled back.")

            # Detect unexpected IDs even if their count happens to match.
            database_ids = {row[0] for row in connection.execute(text("SELECT customer_id FROM credit_clients"))}
            if database_ids != set(frame[KEY]):
                raise RuntimeError("Database customer IDs differ from the CSV; transaction rolled back.")
        print("Load committed: 30,000 customers, 6,636 defaults, 10,069 overdue; no duplicate IDs.")
    finally:
        engine.dispose()


def main() -> None:
    frame = read_and_validate_csv()
    load(frame)


if __name__ == "__main__":
    main()
