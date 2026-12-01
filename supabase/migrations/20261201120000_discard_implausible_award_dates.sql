-- PCSP publishes some award dates with a two-digit year (0020-08-24 for an
-- award recorded in 2020). The source does not state the century, so the
-- value is discarded instead of guessed: record_date falls back to the
-- publication date, and coverage stops reporting awards in year 1 or 2029.
-- The ETL applies the same rule on ingest (contratacion.contratos).
UPDATE contracts
SET award_date = NULL,
    updated_at = now()
WHERE award_date < DATE '1990-01-01'
   OR award_date > current_date + 31;
