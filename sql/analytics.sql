
-- QUERY: 1. Lead count by lifecycle stage
SELECT
    lifecycle_stage,
    COUNT(*) AS total_leads
FROM lead_classifications
GROUP BY lifecycle_stage
ORDER BY total_leads DESC;


-- QUERY: 2. Team workload by priority
SELECT
    assigned_team,
    priority,
    COUNT(*) AS total_leads
FROM lead_classifications
GROUP BY assigned_team, priority
ORDER BY assigned_team,
    CASE priority
        WHEN 'High' THEN 1
        WHEN 'Medium' THEN 2
        WHEN 'Low' THEN 3
        ELSE 4
    END;


-- QUERY: 3. Customer lifetime value for customers
-- whose contract ends within the next 90 days.
-- First identify customers in the renewal window.
-- Then calculate their total historical order value.
WITH renewal_customers AS (
    SELECT DISTINCT lead_id
    FROM orders
    WHERE date(contract_end_date)
          BETWEEN date('2026-11-16')
          AND date('2026-11-16', '+90 days')
),
customer_lifetime_value AS (
    SELECT
        o.lead_id,
        SUM(o.amount) AS lifetime_value
    FROM orders o
    INNER JOIN renewal_customers r
        ON o.lead_id = r.lead_id
    GROUP BY o.lead_id
)
SELECT
    lead_id,
    ROUND(lifetime_value, 2) AS lifetime_value
FROM customer_lifetime_value
ORDER BY lifetime_value DESC;


-- QUERY: 4. Lead sources with the best SQL-or-better conversion share.
-- SQL-or-better includes SQL, opportunity, closed-won pending order,
-- and customer lifecycle stages. Support escalations count only
-- when the lead has an order and is therefore a customer.
WITH source_performance AS (
    SELECT
        l.source,
        COUNT(*) AS total_leads,
        SUM(
            CASE
                WHEN c.lifecycle_stage IN (
                    'Sales Qualified Lead (SQL)',
                    'Opportunity',
                    'Closed Won - Pending Order',
                    'Existing Customer',
                    'Customer Onboarding',
                    'Renewal',
                    'Win-back'
                )
                OR (
                    c.lifecycle_stage = 'Support Escalation'
                    AND EXISTS (
                        SELECT 1
                        FROM orders o
                        WHERE o.lead_id = l.lead_id
                    )
                )
                THEN 1
                ELSE 0
            END
        ) AS sql_or_better_leads
    FROM leads l
    INNER JOIN lead_classifications c
        ON l.lead_id = c.lead_id
    GROUP BY l.source
)
SELECT
    source,
    total_leads,
    sql_or_better_leads,
    ROUND(
        100.0 * sql_or_better_leads / total_leads,
        2
    ) AS conversion_percentage
FROM source_performance
ORDER BY conversion_percentage DESC, total_leads DESC;


-- QUERY: 5. Customers with high-severity open support tickets,
-- ranked by lifetime order value.
-- Open means any ticket that is not Closed.
WITH customer_values AS (
    SELECT
        lead_id,
        SUM(amount) AS lifetime_value
    FROM orders
    GROUP BY lead_id
),
high_severity_customers AS (
    SELECT
        lead_id,
        COUNT(*) AS high_severity_ticket_count
    FROM tickets
    WHERE LOWER(severity) = 'high'
      AND LOWER(status) IN ('open', 'pending', 'escalated')
    GROUP BY lead_id
)
SELECT
    h.lead_id,
    l.first_name,
    l.last_name,
    l.company,
    h.high_severity_ticket_count,
    ROUND(c.lifetime_value, 2) AS lifetime_value
FROM high_severity_customers h
INNER JOIN customer_values c
    ON h.lead_id = c.lead_id
INNER JOIN leads l
    ON h.lead_id = l.lead_id
ORDER BY lifetime_value DESC;
