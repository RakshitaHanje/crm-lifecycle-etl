# CRM Lifecycle ETL Pipeline

## 1. Project Overview

This project implements an end-to-end CRM Lifecycle ETL Pipeline using Python, Pandas, and SQLite.

The objective is to extract CRM data from multiple CSV files, clean and validate records, identify duplicate leads, calculate lead engagement scores, classify leads into lifecycle stages, and assign them to appropriate business teams.

The pipeline also generates team-specific CSV queues and loads processed data into a SQLite database for analytical reporting.

## 2. Technologies Used

- Python
- Pandas
- SQLite
- SQL
- Pytest
- CSV

## 3. ETL Workflow

The pipeline performs the following steps:

1. Extracts data from five CRM CSV files.
2. Cleans lead records and merges duplicate leads.
3. Validates activities, opportunities, orders, and tickets.
4. Separates rejected and orphan records with rejection reasons.
5. Calculates lead engagement scores using recent activities.
6. Classifies leads into lifecycle stages.
7. Assigns teams, priorities, and routing reasons.
8. Generates separate CSV queues for each team.
9. Loads cleaned data into a SQLite warehouse.
10. Executes SQL analytics queries.
11. Logs pipeline execution status and errors.

## 4. Lifecycle Stages

The pipeline supports the following lifecycle stages:

- Lead Nurture
- Marketing Qualified Lead (MQL)
- Sales Qualified Lead (SQL)
- Opportunity
- Closed Won - Pending Order
- Existing Customer
- Customer Onboarding
- Renewal
- Win-back
- Reactivation
- Support Escalation
- Disqualified

Each valid lead receives exactly one lifecycle classification.

## 5. Project Structure

```text
crm-lifecycle-etl-solution/
├── data/
│   └── raw/
├── docs/
│   ├── lifecycle_design.md
│   └── decisions.md
├── output/
│   └── queues/
├── src/
│   ├── clean_leads.py
│   ├── clean_child_records.py
│   ├── lead_scoring.py
│   ├── classify_leads.py
│   ├── generate_queues.py
│   ├── load_warehouse.py
│   ├── run_analytics.py
│   └── run_pipeline.py
├── sql/
│   └── analytics.sql
├── tests/
│   └── test_pipeline.py
├── .gitignore
└── README.md
```

## 6. Setup Instructions

### Prerequisites

- Python 3.10 or later
- pip

### Create a virtual environment

```powershell
python -m venv venv
```

### Activate the environment

```powershell
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
pip install pandas pytest
```

## 7. Run the Pipeline

From the project root directory, execute:

```powershell
python src/run_pipeline.py
```

The pipeline executes the ETL scripts in sequence and stops if a required step fails.

## 8. Run Tests

Execute:

```powershell
python -m pytest tests/ -v
```

The tests validate data cleaning, lifecycle routing, lead scoring, warehouse consistency, and team queue generation.

## 9. Database and Analytics

Processed data is stored in:

`output/crm_warehouse.db`

The warehouse contains:

- Leads
- Activities
- Opportunities
- Orders
- Tickets
- Lead Scores
- Lead Classifications
- Lifecycle History
- Pipeline Run Log

SQL analytics are maintained in:

`sql/analytics.sql`

The analytics cover lifecycle stage counts, team workload, customer lifetime value, lead source performance, and high-severity unresolved support tickets.

## 10. Key Features

- Duplicate lead identification and merging.
- Data validation and cleaning.
- Rejected-record tracking.
- Activity-based lead scoring.
- Rule-based lifecycle classification.
- Team-specific queue generation.
- SQLite warehouse integration.
- Idempotent current-state loading.
- Versioned lifecycle history.
- Pipeline execution monitoring.
- Automated tests and SQL analytics.

## 11. Reproducibility

The assessment date is fixed at `2026-11-16` to ensure consistent lead scoring, renewal calculations, and lifecycle classification.

## 12. Future Improvements

- PostgreSQL integration.
- Automated nightly scheduling.
- Alerts for pipeline failures.
- Incremental data processing.
- Advanced data-quality monitoring.
- Configurable lifecycle rules.
- Dashboard-based CRM analytics.
