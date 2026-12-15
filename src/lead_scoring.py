
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

TODAY = pd.Timestamp("2026-11-16")
START_DATE = TODAY - pd.Timedelta(days=30)

# Assign points based on the importance of each activity.
activity_weights = {
    "web_visit": 1,
    "email_open": 2,
    "form_submit": 10,
    "call": 8,
    "meeting": 15,
    "demo_request": 20
}

# Load cleaned data.
leads = pd.read_csv(OUTPUT_DIR / "cleaned_leads.csv")
activities = pd.read_csv(OUTPUT_DIR / "activities_cleaned.csv")

# Standardize activity names.
activities["activity_type"] = (
    activities["activity_type"].astype(str).str.strip().str.lower()
)

# Convert activity dates into proper date values.
activities["activity_date"] = pd.to_datetime(
    activities["activity_date"], errors="coerce"
)

# Keep only activities within the last 30 days,
# up to and including the fixed assessment date.
recent_activities = activities[
    (activities["activity_date"] >= START_DATE) &
    (activities["activity_date"] <= TODAY)
].copy()

# Assign points to each activity.
recent_activities["points"] = (
    recent_activities["activity_type"].map(activity_weights).fillna(0)
)

# Calculate total score and activity details for each lead.
scores = recent_activities.groupby("lead_id").agg(
    lead_score=("points", "sum"),
    recent_activity_count=("activity_id", "count"),
    last_activity_date=("activity_date", "max")
).reset_index()

# Include every cleaned lead, even leads with no recent activities.
lead_scores = leads[["lead_id"]].merge(
    scores, on="lead_id", how="left"
)

lead_scores["lead_score"] = (
    lead_scores["lead_score"].fillna(0).clip(upper=100).astype(int)
)

lead_scores["recent_activity_count"] = (
    lead_scores["recent_activity_count"].fillna(0).astype(int)
)

# Save the final scoring output.
lead_scores.to_csv(
    OUTPUT_DIR / "lead_scores.csv", index=False
)

print("================================")
print("LEAD SCORING COMPLETED")
print("================================")
print("Total leads:", len(lead_scores))
print("Leads with recent activities:",
      (lead_scores["recent_activity_count"] > 0).sum())
print("Leads without recent activities:",
      (lead_scores["recent_activity_count"] == 0).sum())

print("\nTop 10 leads by score:")
print(
    lead_scores.sort_values(
        "lead_score", ascending=False
    ).head(10).to_string(index=False)
)

print("\nFile saved:", OUTPUT_DIR / "lead_scores.csv")
