
# CRM Lifecycle Design

## 1. Objective

The objective of this project is to process CRM data and automatically classify every valid lead into an appropriate lifecycle stage. Based on the classification, leads are assigned to responsible teams with priority levels and routing reasons.

The pipeline processes leads, activities, opportunities, orders, and support tickets.

The assessment date is fixed as 2026-11-16 to ensure reproducible results.

## 2. Lifecycle Stages

| Lifecycle Stage | Entry Condition | Assigned Team |
|---|---|---|
| Support Escalation | Customer has an unresolved high-severity ticket | Service |
| Renewal | Customer has a contract ending within the next 90 days | Renewals |
| Win-back | Customer has expired contracts and no more recent active contract | Reactivation |
| Customer Onboarding | Customer has a recent order within the last 30 days | Onboarding |
| Existing Customer | Customer has an order but does not meet the above conditions | Account Management |
| Opportunity | Lead has an open sales opportunity | Sales |
| Closed Won - Pending Order | Opportunity is Closed Won but no order exists | Sales |
| Reactivation | Lead is Lost or has a Closed Lost opportunity | Reactivation |
| Disqualified | Lead status is Disqualified | Marketing Nurture |
| Sales Qualified Lead (SQL) | Lead is Qualified or has a score of at least 60 | Inside Sales |
| Marketing Qualified Lead (MQL) | Lead score is between 30 and 59 | Marketing Nurture |
| Lead Nurture | Lead does not meet any higher-priority condition | Marketing Nurture |

## 3. Lead Scoring

Lead scores are calculated using activities from the 30-day period ending on the assessment date.

| Activity | Score |
|---|---:|
| Web Visit | 1 |
| Email Open | 2 |
| Form Submit | 10 |
| Call | 8 |
| Meeting | 15 |
| Demo Request | 20 |

The total score is capped at 100.

Future activities are excluded from scoring.

## 4. Routing Precedence

A lead may satisfy multiple lifecycle conditions. To avoid assigning multiple stages, the following precedence is applied:

1. High-severity unresolved support ticket.
2. Contract renewal within 90 days.
3. Expired customer contract.
4. Recent customer order.
5. Existing customer.
6. Open opportunity.
7. Closed Won opportunity without an order.
8. Lost lead or Closed Lost opportunity.
9. Disqualified lead.
10. Qualified lead or score of at least 60.
11. Lead score between 30 and 59.
12. Lead Nurture as the default stage.

The first matching condition determines the lead's final stage, team, and priority.

## 5. Priority Assignment

- High: Support escalations, upcoming renewals, onboarding, opportunities, and SQL leads.
- Medium: Existing customers, win-back, reactivation, and MQL leads.
- Low: General nurture and disqualified leads.

## 6. Team Responsibilities

| Team | Responsibility |
|---|---|
| Marketing Nurture | Nurture new, low-engagement, and marketing-qualified leads |
| Inside Sales | Follow up with sales-qualified leads |
| Sales | Manage active and closed-won opportunities |
| Account Management | Manage existing customers |
| Onboarding | Support recently acquired customers |
| Renewals | Handle upcoming contract renewals |
| Service | Handle unresolved high-severity support tickets |
| Reactivation | Re-engage lost leads and expired customers |

## 7. Data Cleaning and Deduplication

- Normalize email addresses to lowercase and remove surrounding whitespace.
- Validate email formats.
- Normalize phone values where possible.
- Parse supported date formats into a consistent date format.
- Normalize country and status values.
- Merge duplicate leads using normalized email and matching identity fields.
- Preserve non-empty information from duplicate records.
- Maintain a mapping between duplicate lead IDs and canonical lead IDs.
- Remove exact duplicate activity records.
- Reject orphan child records that do not reference a valid lead.
- Keep rejected records separately with rejection reasons.

## 8. Assumptions and Business Questions

1. A lead with at least one valid order is treated as a customer.
2. The latest relevant contract date is used when evaluating contract expiry.
3. High-severity tickets with Open, Pending, or Escalated status require service attention.
4. Future-dated activities are retained for audit purposes but excluded from scoring.
5. The fixed assessment date is used instead of the machine's current date.
6. Duplicate leads are merged only when normalized email and identity fields support a safe match.

Questions for the business team:

- Should contract renewal reminders begin 90 days before expiry?
- Should customer priority depend on lifetime order value?
- Should all high-severity tickets be escalated immediately?
- Should leads without valid email addresses be routed to a separate data-quality queue?

## 9. Expected Output

Every valid lead receives exactly one lifecycle stage, one assigned team, one priority, and one routing reason.

Team-specific CSV queues are generated, and the cleaned CRM data and classifications are loaded into a SQLite warehouse.
