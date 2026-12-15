
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "output" / "crm_warehouse.db"
SQL_PATH = BASE_DIR / "sql" / "analytics.sql"
RESULT_PATH = BASE_DIR / "output" / "analytics_results.txt"

# Read the SQL file.
sql_text = SQL_PATH.read_text(encoding="utf-8")

# Split the file into separate queries.
sections = sql_text.split("-- QUERY:")

connection = sqlite3.connect(DB_PATH)

all_results = []

try:
    for section in sections:

        if not section.strip():
            continue

        lines = section.strip().splitlines()

        # First line contains the query title.
        title = lines[0].strip()

        # Remaining lines contain the SQL statement.
        query = "\n".join(lines[1:]).strip()

        if not query:
            continue

        print("\n" + "=" * 65)
        print(title)
        print("=" * 65)

        result = pd.read_sql_query(query, connection)

        if result.empty:
            print("No matching records found.")
        else:
            print(result.to_string(index=False))

        all_results.append(
            f"\n{'=' * 65}\n{title}\n{'=' * 65}\n"
            + result.to_string(index=False)
        )

    # Save all query results into one text file.
    RESULT_PATH.write_text(
        "\n".join(all_results),
        encoding="utf-8"
    )

    print("\nAll analytics queries executed successfully.")
    print("Results saved to:", RESULT_PATH)

finally:
    connection.close()
