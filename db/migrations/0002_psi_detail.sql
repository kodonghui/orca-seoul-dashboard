-- SPEC-010: retain the missing PSI intervals and CPU full metrics.
ALTER TABLE host_sample ADD COLUMN psi_cpu_full_avg10 REAL;
ALTER TABLE host_sample ADD COLUMN psi_cpu_full_avg60 REAL;
ALTER TABLE host_sample ADD COLUMN psi_cpu_full_avg300 REAL;
ALTER TABLE host_sample ADD COLUMN psi_mem_some_avg10 REAL;
ALTER TABLE host_sample ADD COLUMN psi_mem_some_avg300 REAL;
ALTER TABLE host_sample ADD COLUMN psi_mem_full_avg10 REAL;
ALTER TABLE host_sample ADD COLUMN psi_mem_full_avg300 REAL;
ALTER TABLE host_sample ADD COLUMN psi_io_some_avg10 REAL;
ALTER TABLE host_sample ADD COLUMN psi_io_some_avg300 REAL;
ALTER TABLE host_sample ADD COLUMN psi_io_full_avg10 REAL;
ALTER TABLE host_sample ADD COLUMN psi_io_full_avg300 REAL;
INSERT INTO schema_version (version, applied_at) VALUES (2, CAST(strftime('%s','now') AS INTEGER));
