
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

DB_PATH = OUTPUT_DIR / "crm_warehouse.db"

ASSESSMENT_DATE = "2026-11-16"
RULE_VERSION = "v1"


# Read cleaned CSV files.
leads = pd.read_csv(OUTPUT_DIR / "cleaned_leads.csv")
activities = pd.read_csv(OUTPUT_DIR / "activities_cleaned.csv")
opportunities = pd.read_csv(OUTPUT_DIR / "opportunities_cleaned.csv")
orders = pd.read_csv(OUTPUT_DIR / "orders_cleaned.csv")
tickets = pd.read_csv(OUTPUT_DIR / "tickets_cleaned.csv")
scores = pd.read_csv(OUTPUT_DIR / "lead_scores.csv")
classifications = pd.read_csv(OUTPUT_DIR / "classified_leads.csv")


def clean_dataframe(dataframe):
    """Convert pandas missing values into SQL NULL values."""
    return dataframe.astype(object).where(
        pd.notna(dataframe), None
    )


def insert_dataframe(connection, table_name, dataframe):
    """Insert records into a SQLite table."""

    dataframe = clean_dataframe(dataframe)

    columns = list(dataframe.columns)
    column_names = ", ".join(columns)
    placeholders = ", ".join(["?"] * len(columns))

    query = (
        f"INSERT INTO {table_name} "
        f"({column_names}) VALUES ({placeholders})"
    )

    rows = list(dataframe.itertuples(index=False, name=None))
    connection.executemany(query, rows)

    return len(rows)


def upsert_leads(connection, dataframe):
    """
    Insert new leads or update existing leads.
    Existing lead IDs are not deleted, so history remains connected.
    """

    dataframe = clean_dataframe(dataframe)

    columns = list(dataframe.columns)
    column_names = ", ".join(columns)
    placeholders = ", ".join(["?"] * len(columns))

    update_columns = [
        column for column in columns if column != "lead_id"
    ]

    updates = ", ".join(
        f"{column}=excluded.{column}"
        for column in update_columns
    )

    query = f"""
        INSERT INTO leads ({column_names})
        VALUES ({placeholders})
        ON CONFLICT(lead_id) DO UPDATE SET
        {updates}
    """

    rows = list(dataframe.itertuples(index=False, name=None))
    connection.executemany(query, rows)

    return len(rows)


connection = sqlite3.connect(DB_PATH)

try:
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()

    # Create tables if they do not already exist.
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS leads (
            lead_id TEXT PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            email TEXT,
            phone TEXT,
            company TEXT,
            company_size TEXT,
            industry TEXT,
            country TEXT,
            source TEXT,
            lead_status TEXT,
            created_date TEXT,
            owner TEXT
        );

        CREATE TABLE IF NOT EXISTS activities (
            activity_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            activity_type TEXT,
            activity_date TEXT,
            is_future INTEGER,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS opportunities (
            opp_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            stage TEXT,
            amount REAL,
            close_date TEXT,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            order_date TEXT,
            amount REAL,
            contract_end_date TEXT,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            opened_date TEXT,
            status TEXT,
            severity TEXT,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS lead_scores (
            lead_id TEXT PRIMARY KEY,
            lead_score INTEGER,
            recent_activity_count INTEGER,
            last_activity_date TEXT,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS lead_classifications (
            lead_id TEXT PRIMARY KEY,
            lead_score INTEGER,
            lifecycle_stage TEXT NOT NULL,
            assigned_team TEXT NOT NULL,
            priority TEXT NOT NULL,
            routing_reason TEXT NOT NULL,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS lifecycle_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id TEXT NOT NULL,
            lifecycle_stage TEXT NOT NULL,
            assigned_team TEXT NOT NULL,
            priority TEXT NOT NULL,
            routing_reason TEXT NOT NULL,
            rule_version TEXT NOT NULL,
            effective_date TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id) REFERENCES leads(lead_id)
        );
    """)

    # Start a transaction for the warehouse refresh.
    connection.execute("BEGIN")

    # Refresh current tables, but do not delete leads or history.
    # Delete child tables first to respect foreign keys.
    for table in [
        "lead_classifications",
        "lead_scores",
        "tickets",
        "orders",
        "opportunities",
        "activities"
    ]:
        cursor.execute(f"DELETE FROM {table}")

    row_counts = {}

    # Load parent records first.
    row_counts["leads"] = upsert_leads(connection, leads)

    # Load child records.
    row_counts["activities"] = insert_dataframe(
        connection, "activities", activities
    )

    row_counts["opportunities"] = insert_dataframe(
        connection, "opportunities", opportunities
    )

    row_counts["orders"] = insert_dataframe(
        connection, "orders", orders
    )

    row_counts["tickets"] = insert_dataframe(
        connection, "tickets", tickets
    )

    row_counts["lead_scores"] = insert_dataframe(
        connection, "lead_scores", scores
    )

    row_counts["lead_classifications"] = insert_dataframe(
        connection, "lead_classifications", classifications
    )

    # Add an index to prevent duplicate history entries
    # for the same lead, rule version, and effective date.
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        ux_lifecycle_history_decision
        ON lifecycle_history(
            lead_id, rule_version, effective_date
        )
    """)

    # Prepare lifecycle decisions for historical storage.
    history = classifications[
        [
            "lead_id",
            "lifecycle_stage",
            "assigned_team",
            "priority",
            "routing_reason"
        ]
    ].copy()

    history["rule_version"] = RULE_VERSION
    history["effective_date"] = ASSESSMENT_DATE

    history = history[
        [
            "lead_id",
            "lifecycle_stage",
            "assigned_team",
            "priority",
            "routing_reason",
            "rule_version",
            "effective_date"
        ]
    ]

    # INSERT OR IGNORE prevents duplicate history entries
    # when the same pipeline version runs again.
    history = clean_dataframe(history)

    history_query = """
        INSERT OR IGNORE INTO lifecycle_history (
            lead_id,
            lifecycle_stage,
            assigned_team,
            priority,
            routing_reason,
            rule_version,
            effective_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    history_rows = list(
        history.itertuples(index=False, name=None)
    )

    cursor.executemany(history_query, history_rows)

    row_counts["lifecycle_history_new"] = cursor.rowcount

    # Create indexes for faster queries.
    cursor.executescript("""
        CREATE INDEX IF NOT EXISTS idx_activities_lead
        ON activities(lead_id);

        CREATE INDEX IF NOT EXISTS idx_opportunities_lead
        ON opportunities(lead_id);

        CREATE INDEX IF NOT EXISTS idx_orders_lead
        ON orders(lead_id);

        CREATE INDEX IF NOT EXISTS idx_tickets_lead
        ON tickets(lead_id);

        CREATE INDEX IF NOT EXISTS idx_classifications_team
        ON lead_classifications(assigned_team);

        CREATE INDEX IF NOT EXISTS idx_classifications_stage
        ON lead_classifications(lifecycle_stage);
    """)

    # Validate foreign key relationships.
    for table in [
        "activities",
        "opportunities",
        "orders",
        "tickets",
        "lead_scores",
        "lead_classifications",
        "lifecycle_history"
    ]:
        errors = cursor.execute(
            f"PRAGMA foreign_key_check({table})"
        ).fetchall()

        if errors:
            raise ValueError(
                f"Foreign key errors in {table}: {errors}"
            )

    connection.commit()

    print("================================")
    print("WAREHOUSE LOADING COMPLETED")
    print("================================")

    for table, count in row_counts.items():
        print(f"{table}: {count} rows processed")

    history_total = cursor.execute(
        "SELECT COUNT(*) FROM lifecycle_history"
    ).fetchone()[0]

    print(f"Total lifecycle history records: {history_total}")

    print("\nDatabase saved at:")
    print(DB_PATH)

except Exception as error:
    connection.rollback()
    print("Warehouse loading failed:", error)
    raise

finally:
    connection.close()
