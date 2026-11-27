-- SPEC-012/013 require hourly averages and maxima for 90-day charts.
ALTER TABLE host_hourly ADD COLUMN mem_available_max INTEGER;
INSERT INTO schema_version (version, applied_at) VALUES (3, CAST(strftime('%s','now') AS INTEGER));
