
from pathlib import Path
import unittest
import pandas as pd
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
QUEUE_DIR = OUTPUT_DIR / "queues"

class TestCRMPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.leads = pd.read_csv(OUTPUT_DIR / "cleaned_leads.csv")
        cls.activities = pd.read_csv(OUTPUT_DIR / "activities_cleaned.csv")
        cls.opportunities = pd.read_csv(OUTPUT_DIR / "opportunities_cleaned.csv")
        cls.orders = pd.read_csv(OUTPUT_DIR / "orders_cleaned.csv")
        cls.tickets = pd.read_csv(OUTPUT_DIR / "tickets_cleaned.csv")
        cls.scores = pd.read_csv(OUTPUT_DIR / "lead_scores.csv")
        cls.classifications = pd.read_csv(
            OUTPUT_DIR / "classified_leads.csv"
        )

    def test_lead_ids_are_unique(self):
        self.assertEqual(
            self.leads["lead_id"].nunique(),
            len(self.leads)
        )

    def test_child_records_have_valid_leads(self):
        valid_ids = set(self.leads["lead_id"])

        for dataframe in [
            self.activities,
            self.opportunities,
            self.orders,
            self.tickets
        ]:
            self.assertTrue(
                set(dataframe["lead_id"]).issubset(valid_ids)
            )

    def test_every_lead_has_one_classification(self):
        self.assertEqual(
            len(self.classifications),
            len(self.leads)
        )

        self.assertEqual(
            self.classifications["lead_id"].nunique(),
            len(self.leads)
        )

        self.assertTrue(
            self.classifications[
                ["lifecycle_stage", "assigned_team",
                 "priority", "routing_reason"]
            ].notna().all().all()
        )

    def test_scores_are_valid(self):
        self.assertEqual(len(self.scores), len(self.leads))

        self.assertTrue(
            self.scores["lead_score"].between(0, 100).all()
        )

    def test_team_queues_match_classifications(self):
        queue_files = {
            "Marketing Nurture": "marketing_nurture_queue.csv",
            "Inside Sales": "inside_sales_queue.csv",
            "Sales": "sales_queue.csv",
            "Account Management": "account_management_queue.csv",
            "Onboarding": "onboarding_queue.csv",
            "Renewals": "renewals_queue.csv",
            "Service": "service_queue.csv",
            "Reactivation": "reactivation_queue.csv"
        }

        all_queued_ids = []

        for team, filename in queue_files.items():
            queue = pd.read_csv(QUEUE_DIR / filename)

            expected_ids = set(
                self.classifications.loc[
                    self.classifications["assigned_team"] == team,
                    "lead_id"
                ]
            )

            actual_ids = set(queue["lead_id"])

            self.assertEqual(actual_ids, expected_ids)
            all_queued_ids.extend(queue["lead_id"].tolist())

        self.assertEqual(len(all_queued_ids), len(self.leads))
        self.assertEqual(
            len(set(all_queued_ids)),
            len(self.leads)
        )

    def test_high_severity_unresolved_tickets_route_to_service(self):
        unresolved = self.tickets[
            (self.tickets["severity"].str.lower() == "high") &
            (self.tickets["status"].str.lower().isin(
                ["open", "pending", "escalated"]
            ))
        ]

        assigned_teams = self.classifications.set_index(
            "lead_id"
        )["assigned_team"]

        for lead_id in unresolved["lead_id"].unique():
            self.assertEqual(
                assigned_teams.loc[lead_id],
                "Service"
            )

    def test_customers_have_customer_lifecycle_stages(self):
        customer_ids = set(self.orders["lead_id"])

        customer_stages = {
            "Support Escalation",
            "Renewal",
            "Win-back",
            "Customer Onboarding",
            "Existing Customer"
        }

        classifications = self.classifications.set_index("lead_id")

        for lead_id in customer_ids:
            self.assertIn(
                classifications.loc[lead_id, "lifecycle_stage"],
                customer_stages
            )

    def test_database_row_counts(self):
        connection = sqlite3.connect(
            OUTPUT_DIR / "crm_warehouse.db"
        )

        try:
            for table in [
                "leads", "activities", "opportunities",
                "orders", "tickets", "lead_scores",
                "lead_classifications"
            ]:
                database_count = pd.read_sql_query(
                    f"SELECT COUNT(*) AS total FROM {table}",
                    connection
                ).iloc[0]["total"]

                csv_count = {
                    "leads": len(self.leads),
                    "activities": len(self.activities),
                    "opportunities": len(self.opportunities),
                    "orders": len(self.orders),
                    "tickets": len(self.tickets),
                    "lead_scores": len(self.scores),
                    "lead_classifications": len(self.classifications)
                }[table]

                self.assertEqual(database_count, csv_count)

        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
