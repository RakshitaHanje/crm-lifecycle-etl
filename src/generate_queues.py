
from pathlib import Path
import pandas as pd
import re

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
QUEUE_DIR = OUTPUT_DIR / "queues"

QUEUE_DIR.mkdir(parents=True, exist_ok=True)

# Load classified leads and cleaned lead details.
classified = pd.read_csv(OUTPUT_DIR / "classified_leads.csv")
leads = pd.read_csv(OUTPUT_DIR / "cleaned_leads.csv")

# Add lead information such as name, email, company and phone.
queue_data = classified.merge(
    leads,
    on="lead_id",
    how="left"
)

# Define all teams that should receive queues.
teams = [
    "Marketing Nurture",
    "Inside Sales",
    "Sales",
    "Account Management",
    "Onboarding",
    "Renewals",
    "Service",
    "Reactivation"
]

# Set priority order for sorting.
priority_order = {
    "High": 1,
    "Medium": 2,
    "Low": 3
}

queue_data["priority_order"] = (
    queue_data["priority"].map(priority_order)
)

# Columns that each team needs.
columns = [
    "lead_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "company",
    "lead_status",
    "lead_score",
    "lifecycle_stage",
    "priority",
    "routing_reason"
]

print("================================")
print("GENERATING TEAM QUEUES")
print("================================")

total_queued = 0

for team in teams:

    # Select leads belonging to this team.
    team_data = queue_data[
        queue_data["assigned_team"] == team
    ].copy()

    # Sort high priority leads first.
    team_data = team_data.sort_values(
        by=["priority_order", "lead_score"],
        ascending=[True, False]
    )

    # Keep only required columns.
    team_data = team_data[columns]

    # Convert team name into a safe filename.
    filename = re.sub(
        r"[^a-z0-9]+",
        "_",
        team.lower()
    ).strip("_")

    file_path = QUEUE_DIR / f"{filename}_queue.csv"

    # Save team queue.
    team_data.to_csv(file_path, index=False)

    total_queued += len(team_data)

    print(f"{team}: {len(team_data)} leads")
    print(f"Saved: {file_path.name}")

# Verify that every lead was assigned to exactly one queue.
assert total_queued == len(classified)

print("\n================================")
print("TEAM QUEUES GENERATED")
print("================================")
print("Total leads:", total_queued)
print("Total team files:", len(teams))
print("Queue folder:", QUEUE_DIR)
