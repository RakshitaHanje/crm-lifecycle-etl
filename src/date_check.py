
import pandas as pd
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"

TODAY = pd.Timestamp("2026-11-16")


def parse_date(value):

    if pd.isna(value) or str(value).strip() == "":
        return pd.NaT

    value = str(value).strip()

    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%b-%Y"
    ]

    for date_format in formats:

        try:
            return pd.Timestamp(
                datetime.strptime(value, date_format)
            )

        except ValueError:
            continue

    return pd.NaT


# Read activities
activities = pd.read_csv(
    DATA_DIR / "activities.csv",
    dtype=str
)

# Parse dates correctly
activities["parsed_date"] = activities["activity_date"].apply(
    parse_date
)

# Identify invalid dates
invalid = activities[
    activities["parsed_date"].isna()
]

# Identify future dates
future = activities[
    activities["parsed_date"] > TODAY
]

print("Total activities:", len(activities))
print("Invalid dates:", len(invalid))
print("Future activities:", len(future))

print("\nFuture activity records:")
print(
    future[
        ["activity_id", "lead_id", "activity_date", "parsed_date"]
    ].to_string(index=False)
)

print("\nDate validation completed!")
