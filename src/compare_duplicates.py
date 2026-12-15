
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

leads = pd.read_csv(
    BASE_DIR / "data" / "raw" / "leads.csv",
    dtype=str
)

# Normalize email
leads["email_clean"] = (
    leads["email"]
    .fillna("")
    .str.strip()
    .str.lower()
)

# Find duplicate email groups
duplicates = leads[
    (leads["email_clean"] != "") &
    (leads["email_clean"].duplicated(keep=False))
]

# Display all columns for comparison
for email, group in duplicates.groupby("email_clean"):

    print("\n================================")
    print("EMAIL:", email)
    print("================================")

    print(
        group.drop(columns=["email_clean"]).to_string(index=False)
    )

print("\nComparison completed!")
