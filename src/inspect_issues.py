
import pandas as pd
from pathlib import Path

# Project location
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"

TODAY = pd.Timestamp("2026-11-16")


def load_file(name):
    return pd.read_csv(DATA_DIR / name, dtype=str)


leads = load_file("leads.csv")
activities = load_file("activities.csv")
orders = load_file("orders.csv")
tickets = load_file("tickets.csv")


# ----------------------------------
# 1. DUPLICATE EMAIL INVESTIGATION
# ----------------------------------

print("\n===== DUPLICATE EMAILS =====")

leads["email_clean"] = (
    leads["email"]
    .fillna("")
    .str.strip()
    .str.lower()
)

duplicate_emails = leads[
    (leads["email_clean"] != "") &
    (leads["email_clean"].duplicated(keep=False))
]

print(
    duplicate_emails[
        ["lead_id", "first_name", "last_name", "email_clean"]
    ].sort_values("email_clean").to_string(index=False)
)


# ----------------------------------
# 2. DUPLICATE ACTIVITY INVESTIGATION
# ----------------------------------

print("\n===== DUPLICATE ACTIVITY IDS =====")

duplicate_activities = activities[
    activities["activity_id"].duplicated(keep=False)
]

print(
    duplicate_activities.sort_values("activity_id").to_string(index=False)
)


# ----------------------------------
# 3. ORPHAN CHILD RECORDS
# ----------------------------------

print("\n===== ORPHAN RECORDS =====")

valid_lead_ids = set(leads["lead_id"].dropna().str.strip())

datasets = {
    "Activities": activities,
    "Orders": orders,
    "Tickets": tickets
}

for name, df in datasets.items():

    orphan_records = df[
        ~df["lead_id"].str.strip().isin(valid_lead_ids)
    ]

    print("\n", name)
    print("Orphan record count:", len(orphan_records))

    if not orphan_records.empty:
        print(orphan_records.to_string(index=False))


# ----------------------------------
# 4. FUTURE ACTIVITY INVESTIGATION
# ----------------------------------

print("\n===== FUTURE ACTIVITIES =====")

activities["parsed_date"] = pd.to_datetime(
    activities["activity_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

future_activities = activities[
    activities["parsed_date"] > TODAY
]

print("Future activity count:", len(future_activities))

print(future_activities.to_string(index=False))


# ----------------------------------
# 5. COUNTRY NORMALIZATION
# ----------------------------------

print("\n===== COUNTRY STANDARDIZATION =====")

country_mapping = {
    "india": "India",
    "in": "India",
    "usa": "United States",
    "us": "United States",
    "united states": "United States",
    "uk": "United Kingdom",
    "united kingdom": "United Kingdom",
    "germany": "Germany",
    "uae": "United Arab Emirates"
}

leads["country_clean"] = (
    leads["country"]
    .fillna("")
    .str.strip()
    .str.lower()
    .map(country_mapping)
    .fillna("UNKNOWN")
)

print(leads["country_clean"].value_counts().to_string())


print("\n===== INVESTIGATION FINISHED =====")
