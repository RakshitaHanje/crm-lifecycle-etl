
from pathlib import Path
import subprocess
import logging
import sqlite3
import sys
import uuid
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = BASE_DIR / "src"
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(exist_ok=True)

DB_PATH = OUTPUT_DIR / "crm_warehouse.db"
LOG_FILE = OUTPUT_DIR / "pipeline.log"

# Generate a unique ID for every pipeline execution.
RUN_ID = str(uuid.uuid4())


# Configure file logging.
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)


# ETL scripts in execution order.
pipeline_steps = [
    "clean_leads.py",
    "clean_child_records.py",
    "lead_scoring.py",
    "classify_leads.py",
    "generate_queues.py",
    "load_warehouse.py",
    "run_analytics.py"
]


def initialize_run_log():
    """Create the pipeline run tracking table."""

    connection = sqlite3.connect(DB_PATH)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_run_log (
                run_id TEXT PRIMARY KEY,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT NOT NULL,
                error_message TEXT
            )
        """)

        connection.execute("""
            INSERT INTO pipeline_run_log (
                run_id, start_time, status
            )
            VALUES (?, ?, ?)
        """, (
            RUN_ID,
            datetime.now().isoformat(timespec="seconds"),
            "Running"
        ))

        connection.commit()

    finally:
        connection.close()


def update_run_log(status, error_message=None):
    """Update the final status of a pipeline execution."""

    connection = sqlite3.connect(DB_PATH)

    try:
        connection.execute("""
            UPDATE pipeline_run_log
            SET end_time = ?,
                status = ?,
                error_message = ?
            WHERE run_id = ?
        """, (
            datetime.now().isoformat(timespec="seconds"),
            status,
            error_message,
            RUN_ID
        ))

        connection.commit()

    finally:
        connection.close()


logging.info("=" * 60)
logging.info("CRM ETL PIPELINE STARTED")
logging.info("Run ID: %s", RUN_ID)

print("CRM ETL PIPELINE STARTED")
print("Run ID:", RUN_ID)


try:
    # Record the run before starting ETL steps.
    initialize_run_log()

    logging.info("Pipeline run tracking initialized")

    for script in pipeline_steps:

        script_path = SRC_DIR / script

        if not script_path.exists():
            raise FileNotFoundError(
                f"Pipeline script not found: {script_path}"
            )

        print(f"\nRunning: {script}")
        logging.info("Starting step: %s", script)

        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True
        )

        if result.stdout:
            logging.info(
                "Output from %s:\n%s",
                script,
                result.stdout
            )
            print(result.stdout)

        if result.stderr:
            logging.warning(
                "Errors/warnings from %s:\n%s",
                script,
                result.stderr
            )
            print(result.stderr)

        if result.returncode != 0:
            raise RuntimeError(
                f"Pipeline failed at {script}. "
                f"Exit code: {result.returncode}"
            )

        logging.info("Completed successfully: %s", script)
        print(f"Completed: {script}")

    # All steps completed.
    update_run_log("Success")

    logging.info("CRM ETL PIPELINE COMPLETED SUCCESSFULLY")
    print("\nCRM ETL PIPELINE COMPLETED SUCCESSFULLY")


except Exception as error:

    error_message = str(error)

    logging.exception("CRM ETL PIPELINE FAILED")

    print("\nCRM ETL PIPELINE FAILED:", error_message)

    # Save failure information in the database.
    try:
        update_run_log("Failed", error_message)
    except Exception:
        logging.exception("Could not update pipeline run log")

    sys.exit(1)


finally:
    logging.info("Pipeline execution finished")
