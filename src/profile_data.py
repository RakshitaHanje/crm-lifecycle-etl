
import pandas as pd
from pathlib import Path

# Project location
project_folder = Path(__file__).resolve().parent.parent
data_folder = project_folder / "data" / "raw"

# Fixed assessment date
TODAY = pd.Timestamp("2026-11-16")


def load_file(file_name):
    """Read a CSV file as text."""
    return pd.read_csv(data_folder / file_name, dtype=str)


# Load all datasets
leads = load_file("leads.csv")
activities = load_file("activities.csv")
opportunities = load_file("opportunities.csv")
orders = load_file("orders.csv")
tickets = load_file("tickets.csv")


print("\n========== DATA QUALITY INVESTIGATION ==========")


# 1. Investigate email addresses
print("\n1. EMAIL INVESTIGATION")

email = leads["email"].fillna("").str.strip().str.lower()

valid_email = email.str.match(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)

print("Missing emails:", (email == "").sum())
print("Invalid emails:", ((email != "") & (~valid_email)).sum())
print("Duplicate email records:", email[email != ""].duplicated().sum())


# 2. Investigate duplicate activity IDs
print("\n2. ACTIVITY DUPLICATES")

duplicate_activities = activities[
    activities["activity_id"].duplicated(keep=False)
]

print("Duplicate activity ID records:", len(duplicate_activities))
print("Unique duplicated activity IDs:",
      duplicate_activities["activity_id"].nunique())


# 3. Investigate future activity dates
print("\n3. FUTURE ACTIVITY DATES")

activity_dates = pd.to_datetime(
    activities["activity_date"],
    format="mixed",
    dayfirst=True,
    errors="coerce"
)

print("Invalid activity dates:", activity_dates.isna().sum())
print("Future activity records:",
      (activity_dates > TODAY).sum())


# 4. Investigate lead relationships
print("\n4. CHILD RECORD RELATIONSHIPS")

lead_ids = set(leads["lead_id"].dropna().str.strip())

datasets = {
    "Activities": activities,
    "Opportunities": opportunities,
    "Orders": orders,
    "Tickets": tickets
}

for name, df in datasets.items():

    child_ids = set(df["lead_id"].dropna().str.strip())

    unmatched = child_ids - lead_ids

    print(name, "unmatched lead IDs:", len(unmatched))


# 5. Investigate country values
print("\n5. COUNTRY VALUES")

print(leads["country"].fillna("MISSING").str.strip().value_counts().to_string())


# 6. Investigate lead statuses
print("\n6. LEAD STATUS VALUES")

print(leads["lead_status"].fillna("MISSING").str.strip().str.lower().value_counts().to_string())


# 7. Investigate activity types
print("\n7. ACTIVITY TYPES")

print(activities["activity_type"].value_counts().to_string())


# 8. Investigate opportunity stages
print("\n8. OPPORTUNITY STAGES")

print(opportunities["stage"].value_counts().to_string())


# 9. Investigate ticket statuses and severity
print("\n9. TICKET STATUS")

print(tickets["status"].value_counts().to_string())

print("\nTICKET SEVERITY")

print(tickets["severity"].value_counts().to_string())


print("\n========== INVESTIGATION COMPLETED ==========")
