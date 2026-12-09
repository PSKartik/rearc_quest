-- Governance: read-only analyst access to the Gold layer (least privilege).
--
-- Principle: an analyst gets USE on the catalog/schema and SELECT on the four
-- Gold materialized views ONLY — no bronze/silver access (raw/intermediate
-- layers stay engineering-only), and no write privileges anywhere.
--
-- The group below is a workspace group; add members via
-- Admin Settings > Identity > Groups. Adjust the group name to your own
-- principal before running (run as a catalog owner / metastore admin).

-- 1. Navigation rights (without these, SELECT is unusable):
GRANT USE CATALOG ON CATALOG main TO `rearc_analysts`;
GRANT USE SCHEMA ON SCHEMA main.rearc_quest TO `rearc_analysts`;

-- 2. Read-only on the Gold layer (materialized views):
GRANT SELECT ON TABLE main.rearc_quest.gold_population_stats_2013_2018 TO `rearc_analysts`;
GRANT SELECT ON TABLE main.rearc_quest.gold_best_year_per_series TO `rearc_analysts`;
GRANT SELECT ON TABLE main.rearc_quest.gold_prs30006032_q01_vs_population TO `rearc_analysts`;
GRANT SELECT ON TABLE main.rearc_quest.gold_dq_01_trend_controls TO `rearc_analysts`;

-- 3. Verify (should list exactly the grants above, nothing else):
-- SHOW GRANTS TO GROUP `rearc_analysts`;

-- To revoke (offboarding):
-- REVOKE SELECT ON TABLE main.rearc_quest.gold_population_stats_2013_2018 FROM `rearc_analysts`;
-- ... repeat per table, then REVOKE USE SCHEMA ... / REVOKE USE CATALOG ...
