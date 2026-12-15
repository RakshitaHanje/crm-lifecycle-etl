
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

TODAY = pd.Timestamp("2026-11-16")
RENEWAL_WINDOW = TODAY + pd.Timedelta(days=90)
RECENT_WINDOW = TODAY - pd.Timedelta(days=30)

# Load cleaned data.
leads = pd.read_csv(OUTPUT_DIR / "cleaned_leads.csv")
scores = pd.read_csv(OUTPUT_DIR / "lead_scores.csv")
opportunities = pd.read_csv(OUTPUT_DIR / "opportunities_cleaned.csv")
orders = pd.read_csv(OUTPUT_DIR / "orders_cleaned.csv")
tickets = pd.read_csv(OUTPUT_DIR / "tickets_cleaned.csv")

# Convert date columns safely.
for df, columns in [
    (opportunities, ["close_date"]),
    (orders, ["order_date", "contract_end_date"]),
    (tickets, ["opened_date"])
]:
    for column in columns:
        df[column] = pd.to_datetime(df[column], errors="coerce")

# Normalize text fields.
for df, columns in [
    (leads, ["lead_status"]),
    (opportunities, ["stage"]),
    (tickets, ["status", "severity"])
]:
    for column in columns:
        df[column] = df[column].fillna("").astype(str).str.strip().str.lower()

# Add score to each lead.
leads = leads.merge(scores, on="lead_id", how="left")
leads["lead_score"] = leads["lead_score"].fillna(0).astype(int)

# Group related records by lead.
orders_by_lead = {
    lead_id: group
    for lead_id, group in orders.groupby("lead_id")
}

opportunities_by_lead = {
    lead_id: group
    for lead_id, group in opportunities.groupby("lead_id")
}

tickets_by_lead = {
    lead_id: group
    for lead_id, group in tickets.groupby("lead_id")
}

results = []

for _, lead in leads.iterrows():

    lead_id = lead["lead_id"]
    status = lead["lead_status"]
    score = lead["lead_score"]

    stage = ""
    team = ""
    priority = ""
    reason = ""

    lead_orders = orders_by_lead.get(lead_id, pd.DataFrame())
    lead_opps = opportunities_by_lead.get(lead_id, pd.DataFrame())
    lead_tickets = tickets_by_lead.get(lead_id, pd.DataFrame())

    # Rule 1: High-severity support ticket.
    if not lead_tickets.empty:
        urgent_ticket = lead_tickets[
            (lead_tickets["severity"] == "high") &
            (lead_tickets["status"].isin(["open", "pending", "escalated"]))
        ]

        if not urgent_ticket.empty:
            stage = "Support Escalation"
            team = "Service"
            priority = "High"
            reason = "High-severity support ticket is not closed"

    # Rule 2-5: Customer lifecycle.
    if not stage and not lead_orders.empty:

        contract_dates = lead_orders["contract_end_date"].dropna()
        order_dates = lead_orders["order_date"].dropna()

        future_contracts = contract_dates[
            contract_dates >= TODAY
        ]

        if not future_contracts.empty:
            nearest_contract_end = future_contracts.min()

            if nearest_contract_end <= RENEWAL_WINDOW:
                stage = "Renewal"
                team = "Renewals"
                priority = "High"
                reason = "Customer contract ends within 90 days"

        if not stage and not contract_dates.empty:
            if contract_dates.max() < TODAY:
                stage = "Win-back"
                team = "Reactivation"
                priority = "Medium"
                reason = "Customer contract has expired"

        if not stage and not order_dates.empty:
            latest_order = order_dates.max()

            if RECENT_WINDOW <= latest_order <= TODAY:
                stage = "Customer Onboarding"
                team = "Onboarding"
                priority = "High"
                reason = "Customer placed an order within the last 30 days"

        if not stage:
            stage = "Existing Customer"
            team = "Account Management"
            priority = "Medium"
            reason = "Lead has at least one order"

    # Rule 6: Open opportunity.
    if not stage and not lead_opps.empty:
        open_opps = lead_opps[
            lead_opps["stage"].isin(
                ["qualification", "proposal", "negotiation"]
            )
        ]

        if not open_opps.empty:
            stage = "Opportunity"
            team = "Sales"
            priority = "High"
            reason = "Lead has an open sales opportunity"

    # Rule 7: Closed Won opportunity without an order.
    if not stage and not lead_opps.empty:
        won_opps = lead_opps[
            lead_opps["stage"] == "closed won"
        ]

        if not won_opps.empty:
            stage = "Closed Won - Pending Order"
            team = "Sales"
            priority = "High"
            reason = "Opportunity is won but no order is recorded"

    # Rule 8: Lost lead or closed lost opportunity.
    if not stage:
        lost_opps = (
            not lead_opps.empty and
            (lead_opps["stage"] == "closed lost").any()
        )

        if status == "lost" or lost_opps:
            stage = "Reactivation"
            team = "Reactivation"
            priority = "Medium"
            reason = "Lead or opportunity was previously lost"

    # Rule 9: Disqualified lead.
    if not stage and status == "disqualified":
        stage = "Disqualified"
        team = "Marketing Nurture"
        priority = "Low"
        reason = "Lead is marked as disqualified"

    # Rule 10: Sales Qualified Lead.
    if not stage and (status == "qualified" or score >= 60):
        stage = "Sales Qualified Lead (SQL)"
        team = "Inside Sales"
        priority = "High"
        reason = "Lead is qualified or has a score of at least 60"

    # Rule 11: Marketing Qualified Lead.
    if not stage and score >= 30:
        stage = "Marketing Qualified Lead (MQL)"
        team = "Marketing Nurture"
        priority = "Medium"
        reason = "Lead score is between 30 and 59"

    # Rule 12: Remaining leads.
    if not stage:
        stage = "Lead Nurture"
        team = "Marketing Nurture"
        priority = "Low"
        reason = "Lead does not currently meet higher qualification criteria"

    results.append({
        "lead_id": lead_id,
        "lead_score": score,
        "lifecycle_stage": stage,
        "assigned_team": team,
        "priority": priority,
        "routing_reason": reason
    })

# Create final classification.
classified = pd.DataFrame(results)

# Validate: every lead must have exactly one classification.
assert len(classified) == len(leads)
assert classified["lead_id"].is_unique
assert classified["lifecycle_stage"].notna().all()
assert classified["assigned_team"].notna().all()
assert classified["priority"].notna().all()
assert classified["routing_reason"].notna().all()

# Save output.
classified.to_csv(
    OUTPUT_DIR / "classified_leads.csv",
    index=False
)

print("================================")
print("LIFECYCLE CLASSIFICATION DONE")
print("================================")

print("\nTotal classified leads:", len(classified))

print("\nLeads by lifecycle stage:")
print(classified["lifecycle_stage"].value_counts().to_string())

print("\nWorkload by assigned team:")
print(classified["assigned_team"].value_counts().to_string())

print("\nPriority distribution:")
print(classified["priority"].value_counts().to_string())

print("\nFile saved:", OUTPUT_DIR / "classified_leads.csv")
