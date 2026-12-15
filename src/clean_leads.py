
import pandas as pd
from pathlib import Path

# Project folders
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(exist_ok=True)

TODAY = pd.Timestamp("2026-11-16")


# Convert different date formats into one format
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
            return pd.to_datetime(value, format=fmt)
        except ValueError:
            continue

    return pd.NaT


# Standardize country names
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


# Load leads
leads = pd.read_csv(
    DATA_DIR / "leads.csv",
    dtype=str
)

print("Original leads:", len(leads))


# Clean text fields
text_columns = [
    "first_name",
    "last_name",
    "company",
    "industry",
    "source",
    "owner"
]

for column in text_columns:
    leads[column] = leads[column].str.strip()


# Normalize email
leads["email"] = (
    leads["email"]
    .fillna("")
    .str.strip()
    .str.lower()
)

# Normalize country
leads["country"] = (
    leads["country"]
    .fillna("")
    .str.strip()
    .str.lower()
    .map(country_mapping)
    .fillna("UNKNOWN")
)

# Standardize lead status
leads["lead_status"] = (
    leads["lead_status"]
    .str.strip()
    .str.lower()
)

# Standardize dates
leads["created_date"] = leads["created_date"].apply(parse_date)


# Create a mapping of duplicate IDs to canonical IDs
lead_id_mapping = {}

cleaned_leads = []
merge_log = []


# Separate records with and without emails
with_email = leads[leads["email"] != ""]
without_email = leads[leads["email"] == ""]

# Group records with the same normalized email
for email, group in with_email.groupby("email", sort=False):

    # Earliest created lead becomes canonical
    group = group.sort_values(
        "created_date",
        na_position="last"
    )

    canonical = group.iloc[0].copy()

    canonical_id = canonical["lead_id"]

    # Fill missing fields from duplicate records
    for _, duplicate in group.iloc[1:].iterrows():

        for column in leads.columns:

            current = canonical[column]

            missing = (
                pd.isna(current) or
                str(current).strip() == ""
            )

            if missing and pd.notna(duplicate[column]):
                canonical[column] = duplicate[column]

        duplicate_id = duplicate["lead_id"]

        lead_id_mapping[duplicate_id] = canonical_id

        merge_log.append({
            "duplicate_lead_id": duplicate_id,
            "canonical_lead_id": canonical_id,
            "email": email,
            "reason": "Duplicate normalized email; merged into earliest record"
        })

    cleaned_leads.append(canonical)


# Keep leads without email separately
for _, lead in without_email.iterrows():
    cleaned_leads.append(lead)


# Create cleaned DataFrame
cleaned_df = pd.DataFrame(cleaned_leads)

# Preserve original lead IDs for canonical records
cleaned_df = cleaned_df.drop_duplicates(
    subset=["lead_id"],
    keep="first"
)

# Save outputs
cleaned_df.to_csv(
    OUTPUT_DIR / "cleaned_leads.csv",
    index=False
)

pd.DataFrame(
    list(lead_id_mapping.items()),
    columns=["old_lead_id", "canonical_lead_id"]
).to_csv(
    OUTPUT_DIR / "lead_id_mapping.csv",
    index=False
)

pd.DataFrame(merge_log).to_csv(
    OUTPUT_DIR / "lead_merge_log.csv",
    index=False
)


print("\n========== CLEANING RESULTS ==========")

print("Original leads:", len(leads))
print("Cleaned leads:", len(cleaned_df))
print("Merged duplicate leads:", len(lead_id_mapping))

print("\nLead ID mapping:")
print(pd.DataFrame(
    list(lead_id_mapping.items()),
    columns=["Old ID", "Canonical ID"]
).to_string(index=False))

print("\nFiles generated:")
print("1. cleaned_leads.csv")
print("2. lead_id_mapping.csv")
print("3. lead_merge_log.csv")

print("\nLead cleaning completed!")
