
# Technical Decisions and Assumptions

## 1. Database Selection

**Decision:** SQLite was selected as the data warehouse.

**Reason:**
- Easy to configure and use.
- Does not require a separate database server.
- Supports relational tables, SQL queries, constraints, and indexes.
- Suitable for this assessment and its dataset.

**Future improvement:** PostgreSQL can be used when the system needs multiple concurrent users, larger data volumes, and centralized database access.

## 2. Data Processing

**Decision:** Python and Pandas were used for ETL processing.

**Reason:**
- Pandas simplifies CSV reading and data cleaning.
- Python makes it easy to implement validation, transformation, scoring, and routing rules.
- Separate scripts make the pipeline easier to maintain and debug.

## 3. Fixed Assessment Date

**Decision:** The assessment date is fixed at 2026-11-16.

**Reason:**
- Produces consistent lead scores and lifecycle classifications.
- Prevents results from changing depending on the date the pipeline runs.
- Makes testing and verification reproducible.

For production, the assessment date should be configurable and supplied by the scheduled pipeline run.

## 4. Lead Deduplication

**Decision:** Duplicate leads are identified using normalized email addresses and matching identity fields.

**Reason:**
- Email addresses may contain uppercase letters or surrounding spaces.
- Duplicate CRM records can create multiple assignments for the same person.
- Matching names and company information helps avoid unsafe merges.

The earlier canonical lead ID is retained. Missing information from duplicate records is preserved where possible.

A lead ID mapping file is generated to maintain relationships with child records.

## 5. Handling Invalid Records

**Decision:** Invalid and orphan child records are rejected and stored separately.

**Reason:**
- Invalid records should not corrupt warehouse data.
- Orphan records refer to lead IDs that do not exist in the cleaned lead dataset.
- Keeping rejected records with reasons supports investigation and correction.

Rejected records are not silently discarded.

## 6. Lead Scoring

**Decision:** Activity-based weighted scoring is used.

**Reason:**
- Different activities indicate different levels of customer interest.
- A demo request or meeting generally indicates stronger intent than a web visit.
- A 30-day activity window focuses on recent engagement.
- The maximum score is capped at 100 to keep scores within a consistent range.

The scoring weights are configurable business assumptions and should be reviewed using actual conversion data.

## 7. Lifecycle Routing

**Decision:** A fixed precedence order is used to classify leads.

**Reason:**
A lead can satisfy multiple conditions. For example, an existing customer may also have an unresolved support ticket.

Precedence ensures that every lead receives exactly one lifecycle stage, team, and priority.

High-severity unresolved support issues receive priority over ordinary sales and marketing activities.

## 8. Idempotency

**Decision:** Current warehouse tables are refreshed during each pipeline execution, while lead records are upserted.

**Reason:**
- Re-running the pipeline should not create duplicate current-state records.
- Existing lead records are updated rather than blindly inserted again.
- Child tables are refreshed from the cleaned source data.
- Lifecycle history is preserved separately.

This approach is suitable for repeatable processing of the supplied assessment extracts.

## 9. Lifecycle History

**Decision:** Lifecycle decisions are stored in an append-only history table.

Each history record includes:
- Lead ID
- Lifecycle stage
- Assigned team
- Priority
- Routing reason
- Rule version
- Effective date
- Creation timestamp

A unique constraint on lead ID, rule version, and effective date prevents duplicate history entries during repeated runs.

When business rules change, the rule version should be increased. This allows new decisions to be recorded without overwriting earlier decisions.

## 10. Pipeline Monitoring and Error Handling

**Decision:** Every pipeline execution receives a unique run ID.

The pipeline run log stores:
- Run ID
- Start time
- End time
- Execution status
- Error message

If a required script is missing or a processing step fails, the pipeline records the failure and stops execution.

This makes failures easier to identify and investigate.

## 11. Testing Strategy

The test suite checks:
- Lead ID uniqueness.
- Exactly one classification per lead.
- Valid lifecycle routing for high-severity unresolved tickets.
- Valid lead scores.
- Valid child-to-lead relationships.
- Customer lifecycle classification.
- Warehouse row counts.
- Team queue consistency.

## 12. Production Improvements

For a production deployment, the following improvements are recommended:

1. Schedule the pipeline to run nightly.
2. Store database credentials and configuration securely.
3. Add automated alerts for failed pipeline runs.
4. Use staging tables and atomic promotion to prevent partial current-state updates.
5. Track source-file names and checksums for auditability.
6. Add stronger validation for conflicting duplicate IDs and invalid status values.
7. Consider PostgreSQL for larger workloads.
8. Review lead-scoring weights using actual sales conversion outcomes.
9. Add incremental processing for large datasets.
10. Monitor rejected records and data-quality trends.

