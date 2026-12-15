
import pandas as pd
from pathlib import Path
from datetime import datetime
import re

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(exist_ok=True)

TODAY = pd.Timestamp("2026-11-16")

# -----------------------------------
# 1. DATE CLEANING
# -----------------------------------

def parse_date(value):

    if pd.isna(value) or str(value).strip() == "":
        return pd.NaT

    value = str(value).strip()

    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%b-%Y"
    ]

    for fmt in formats:
        try:
            return pd.Timestamp(
                datetime.strptime(value, fmt)
            )
        except ValueError:
            continue

    return pd.NaT


# -----------------------------------
# 2. AMOUNT CLEANING
# -----------------------------------

def parse_amount(value):

    if pd.isna(value):
        return None

    value = str(value).strip()

    value = value.replace("$", "").replace(",", "")

    try:
        amount = float(value)

        if amount < 0:
            return None

        return amount

    except ValueError:
        return None


# -----------------------------------
# 3. LOAD CLEANED LEADS AND MAPPING
# -----------------------------------

leads = pd.read_csv(
    OUTPUT_DIR / "cleaned_leads.csv",
    dtype=str
)

mapping = pd.read_csv(
    OUTPUT_DIR / "lead_id_mapping.csv",
    dtype=str
)

# Normalize column names to support
# different header naming conventions.
mapping.columns = [
    re.sub(r"[^a-z]", "", col.lower())
    for col in mapping.columns
]

old_col = next(
    (c for c in mapping.columns
     if c in ["oldid", "oldleadid", "duplicateleadid"]),
    None
)

new_col = next(
    (c for c in mapping.columns
     if c in ["canonicalid", "canonicalleadid", "newid"]),
    None
)

if old_col is None or new_col is None:
    raise ValueError(
        "Could not identify mapping columns. "
        "Check lead_id_mapping.csv headers."
    )

lead_mapping = dict(
    zip(mapping[old_col], mapping[new_col])
)

valid_lead_ids = set(leads["lead_id"].astype(str))


# -----------------------------------
# 4. REJECT HANDLING
# -----------------------------------

all_rejects = []


def add_rejects(df, file_name, reason):

    if df.empty:
        return

    rejected = df.copy()

    rejected["source_file"] = file_name
    rejected["reject_reason"] = reason

    all_rejects.append(rejected)


# -----------------------------------
# 5. GENERIC CHILD RECORD CLEANING
# -----------------------------------

def process_child_file(
    file_name,
    id_column,
    date_columns=None,
    amount_columns=None,
    deduplicate=True
):

    print("\nProcessing:", file_name)

    df = pd.read_csv(
        RAW_DIR / file_name,
        dtype=str
    )

    original_count = len(df)

    # Remove surrounding spaces
    for col in df.columns:
        df[col] = df[col].str.strip()

    # Map duplicate lead IDs
    df["lead_id"] = df["lead_id"].replace(
        lead_mapping
    )

    # Check for missing IDs
    invalid_id = (
        df[id_column].isna() |
        (df[id_column] == "")
    )

    add_rejects(
        df[invalid_id],
        file_name,
        "MISSING_RECORD_ID"
    )

    df = df[~invalid_id].copy()

    # Check lead relationships
    orphan_mask = ~df["lead_id"].isin(
        valid_lead_ids
    )

    add_rejects(
        df[orphan_mask],
        file_name,
        "ORPHAN_LEAD_ID"
    )

    df = df[~orphan_mask].copy()

    # Check duplicate record IDs
    if deduplicate:

        duplicate_mask = df[id_column].duplicated(
            keep="first"
        )

        add_rejects(
            df[duplicate_mask],
            file_name,
            "DUPLICATE_RECORD_ID"
        )

        df = df[~duplicate_mask].copy()

    # Parse date fields
    for col in date_columns or []:

        df[col] = df[col].apply(parse_date)

        invalid_dates = df[col].isna()

        add_rejects(
            df[invalid_dates],
            file_name,
            "INVALID_" + col.upper()
        )

        df = df[~invalid_dates].copy()

    # Parse currency fields
    for col in amount_columns or []:

        df[col] = df[col].apply(parse_amount)

        invalid_amounts = df[col].isna()

        add_rejects(
            df[invalid_amounts],
            file_name,
            "INVALID_" + col.upper()
        )

        df = df[~invalid_amounts].copy()

    # Future activity handling
    if file_name == "activities.csv":

        df["is_future"] = df["activity_date"] > TODAY

        print(
            "Future activities:",
            df["is_future"].sum()
        )

    output_name = file_name.replace(
        ".csv", "_cleaned.csv"
    )

    df.to_csv(
        OUTPUT_DIR / output_name,
        index=False
    )

    print("Original records:", original_count)
    print("Clean records:", len(df))
    print("Rejected records:", original_count - len(df))

    return df


# -----------------------------------
# 6. PROCESS ALL FOUR DATASETS
# -----------------------------------

activities = process_child_file(
    "activities.csv",
    "activity_id",
    date_columns=["activity_date"]
)

opportunities = process_child_file(
    "opportunities.csv",
    "opp_id",
    date_columns=["close_date"],
    amount_columns=["amount"]
)

orders = process_child_file(
    "orders.csv",
    "order_id",
    date_columns=[
        "order_date",
        "contract_end_date"
    ],
    amount_columns=["amount"]
)

tickets = process_child_file(
    "tickets.csv",
    "ticket_id",
    date_columns=["opened_date"]
)


# -----------------------------------
# 7. SAVE REJECTED RECORDS
# -----------------------------------

if all_rejects:

    rejects_df = pd.concat(
        all_rejects,
        ignore_index=True
    )

    rejects_df.to_csv(
        OUTPUT_DIR / "child_rejects.csv",
        index=False
    )

else:

    pd.DataFrame().to_csv(
        OUTPUT_DIR / "child_rejects.csv",
        index=False
    )


print("\n================================")
print("CHILD RECORD CLEANING COMPLETED")
print("================================")

print("Clean activities:", len(activities))
print("Clean opportunities:", len(opportunities))
print("Clean orders:", len(orders))
print("Clean tickets:", len(tickets))

print("\nOutput files saved in:", OUTPUT_DIR)
