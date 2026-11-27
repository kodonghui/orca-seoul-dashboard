-- 서울 서버 대시보드 표본 DB (SQLite 3, WAL 모드)
-- 05단계 ERD 원천. 파일: ~/.local/state/seoul-dashboard/dashboard.db (대시보드가 쓸 수 있는 유일한 폴더, SPEC-032)
-- 시각 열은 모두 UTC 유닉스 초(INTEGER). 화면은 KST로 바꿔 보임(REQ-066).
-- 크기는 바이트(INTEGER), 비율은 0~100 실수(REAL), CPU는 vCPU 1개 = 100.
-- 경고 규칙(TERM-029, 임계값 TERM-030), 열람 정책·제외 목록(TERM-010, TERM-011), 허용 목록(TERM-035)은 DB가 아니라 설정 파일(config/dashboard.toml)과 nftables에 둡니다.
-- without a table: TERM-010, TERM-011, TERM-012, TERM-013, TERM-029, TERM-030, TERM-031, TERM-033, TERM-034, TERM-035
--   (열람 루트·제외 목록·미리보기·읽기 전용: 설정·코드 규칙 / 경고 규칙·임계값·히스테리시스: 설정 파일 / 상태 판정: 열린 경고에서 매번 계산 / tailnet·허용 목록: nftables)

PRAGMA foreign_keys = ON;

-- TBL-001 project (CTX-001) ← SPEC-020, SPEC-021 | terms: TERM-001, TERM-008
-- Orca 프로젝트(저장소). repo_id는 `orca repo list`의 repoId.
CREATE TABLE project (
  repo_id        TEXT PRIMARY KEY CHECK (length(repo_id) BETWEEN 1 AND 128),
  name           TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
  registered_path TEXT NOT NULL CHECK (length(registered_path) <= 4096),
  bare_repo_path TEXT CHECK (bare_repo_path IS NULL OR length(bare_repo_path) <= 4096), -- repository.git, 작업공간이 아님
  first_seen_at  INTEGER NOT NULL,
  last_seen_at   INTEGER NOT NULL,
  removed_at     INTEGER                      -- 목록에서 빠진 시각, 지우지 않음(SPEC-020)
);

-- TBL-002 bot (CTX-001) ← SPEC-020, SPEC-022 | terms: TERM-002
-- linked_repo_id는 설정 파일 봇→프로젝트 표에서 채움(REQ-003). NULL이면 "연결 안 됨"(REQ-004).
CREATE TABLE bot (
  bot_id         TEXT PRIMARY KEY CHECK (length(bot_id) BETWEEN 1 AND 128),
  slug           TEXT NOT NULL UNIQUE CHECK (length(slug) BETWEEN 1 AND 64),
  name           TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 100),
  home_path      TEXT NOT NULL UNIQUE CHECK (length(home_path) <= 4096),
  linked_repo_id TEXT REFERENCES project (repo_id) ON DELETE SET NULL,
  first_seen_at  INTEGER NOT NULL,
  last_seen_at   INTEGER NOT NULL,
  removed_at     INTEGER
);

-- TBL-003 workspace (CTX-001) ← SPEC-020, SPEC-021, SPEC-030 | terms: TERM-003, TERM-006, TERM-007
-- Orca 작업공간: git 워크트리 또는 폴더 작업공간(봇 홈). 열람 루트의 후보(SPEC-030).
-- 규칙: 경로 하나는 작업공간 하나(UNIQUE path). 워크트리는 프로젝트를, 봇 홈은 봇을 가짐(CHECK).
CREATE TABLE workspace (
  workspace_id   TEXT PRIMARY KEY CHECK (length(workspace_id) BETWEEN 1 AND 200),
  kind           TEXT NOT NULL CHECK (kind IN ('worktree', 'folder')),
  repo_id        TEXT REFERENCES project (repo_id) ON DELETE RESTRICT,
  bot_id         TEXT REFERENCES bot (bot_id) ON DELETE RESTRICT,
  path           TEXT NOT NULL UNIQUE CHECK (length(path) <= 4096),
  branch         TEXT CHECK (branch IS NULL OR length(branch) <= 255),
  display_name   TEXT NOT NULL CHECK (length(display_name) BETWEEN 1 AND 200),
  is_archived    INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
  last_activity_at INTEGER,
  first_seen_at  INTEGER NOT NULL,
  last_seen_at   INTEGER NOT NULL,
  removed_at     INTEGER,
  CHECK ((kind = 'worktree' AND repo_id IS NOT NULL) OR kind = 'folder')
);
CREATE INDEX workspace_by_repo ON workspace (repo_id) WHERE repo_id IS NOT NULL;
CREATE INDEX workspace_by_bot ON workspace (bot_id) WHERE bot_id IS NOT NULL;

-- TBL-004 usage_bucket (CTX-003) ← SPEC-011, SPEC-014, SPEC-019 | terms: TERM-004, TERM-009, TERM-036
-- 자원을 귀속받는 그룹. 작업공간 하나 또는 Orca 공통·시스템·수집기.
-- 규칙: kind='workspace'이면 workspace_id가 있고, 아니면 없음. 작업공간이 사라져도 버킷과 표본은 보관 기간 동안 남음(REQ-009).
CREATE TABLE usage_bucket (
  bucket_id      INTEGER PRIMARY KEY,
  kind           TEXT NOT NULL CHECK (kind IN ('workspace', 'orca_common', 'system', 'collector')),
  workspace_id   TEXT UNIQUE REFERENCES workspace (workspace_id) ON DELETE RESTRICT,
  label          TEXT NOT NULL CHECK (length(label) BETWEEN 1 AND 200),
  CHECK ((kind = 'workspace') = (workspace_id IS NOT NULL))
);
CREATE UNIQUE INDEX usage_bucket_one_special ON usage_bucket (kind) WHERE kind <> 'workspace';

-- TBL-005 host_sample (CTX-003) ← SPEC-010, SPEC-002, SPEC-003, SPEC-013, SPEC-016 | terms: TERM-014, TERM-015, TERM-016, TERM-020, TERM-021, TERM-022, TERM-024, TERM-025, TERM-027
-- 1분 원본 호스트 표본, 14일 보관(REQ-024). 한 시각에 한 줄(규칙: 한 시각·한 지표에 값 하나). 읽지 못한 지표는 NULL(0 아님).
CREATE TABLE host_sample (
  ts             INTEGER PRIMARY KEY,
  source         TEXT NOT NULL DEFAULT 'collector' CHECK (source IN ('collector', 'sysstat')),
  cpu_user_pct   REAL CHECK (cpu_user_pct BETWEEN 0 AND 100),
  cpu_system_pct REAL CHECK (cpu_system_pct BETWEEN 0 AND 100),
  cpu_iowait_pct REAL CHECK (cpu_iowait_pct BETWEEN 0 AND 100),
  cpu_steal_pct  REAL CHECK (cpu_steal_pct BETWEEN 0 AND 100),
  cpu_busy_pct   REAL CHECK (cpu_busy_pct BETWEEN 0 AND 100),   -- 100 − idle − iowait
  mem_total_bytes INTEGER CHECK (mem_total_bytes >= 0),
  mem_available_bytes INTEGER CHECK (mem_available_bytes >= 0),
  psi_cpu_some_avg10 REAL, psi_cpu_some_avg60 REAL, psi_cpu_some_avg300 REAL,
  psi_cpu_full_avg10 REAL, psi_cpu_full_avg60 REAL, psi_cpu_full_avg300 REAL,
  psi_mem_some_avg10 REAL, psi_mem_some_avg60 REAL, psi_mem_some_avg300 REAL,
  psi_mem_full_avg10 REAL, psi_mem_full_avg60 REAL, psi_mem_full_avg300 REAL,
  psi_io_some_avg10 REAL, psi_io_some_avg60 REAL, psi_io_some_avg300 REAL,
  psi_io_full_avg10 REAL, psi_io_full_avg60 REAL, psi_io_full_avg300 REAL,
  load1          REAL, load5 REAL, load15 REAL,
  disk_total_bytes INTEGER CHECK (disk_total_bytes >= 0),
  disk_used_bytes  INTEGER CHECK (disk_used_bytes >= 0),
  disk_avail_bytes INTEGER CHECK (disk_avail_bytes >= 0),        -- root 예약분을 뺀 여유(df Avail)
  inode_used_pct REAL CHECK (inode_used_pct BETWEEN 0 AND 100),
  oom_kill_total INTEGER CHECK (oom_kill_total >= 0)
);

-- TBL-006 host_hourly (CTX-003) ← SPEC-012, SPEC-007, SPEC-013 | terms: TERM-016, TERM-017, TERM-018
-- 1시간 평균·최대, 90일 보관(REQ-024). sample_count < 30이면 화면이 "표본 부족"을 표시할 수 있음.
CREATE TABLE host_hourly (
  hour_ts        INTEGER PRIMARY KEY CHECK (hour_ts % 3600 = 0),
  sample_count   INTEGER NOT NULL CHECK (sample_count BETWEEN 1 AND 60),
  cpu_busy_avg   REAL, cpu_busy_max REAL,
  cpu_steal_avg  REAL, cpu_steal_max REAL,
  cpu_iowait_avg REAL, cpu_iowait_max REAL,
  mem_available_avg INTEGER, mem_available_min INTEGER, mem_available_max INTEGER,
  psi_cpu_some_avg60_avg REAL, psi_cpu_some_avg60_max REAL,
  psi_mem_some_avg60_avg REAL, psi_mem_some_avg60_max REAL,
  psi_io_some_avg60_avg  REAL, psi_io_some_avg60_max  REAL,
  load15_avg     REAL, load15_max REAL,
  disk_used_avg  INTEGER, disk_used_max INTEGER,
  inode_used_pct_max REAL
);

-- TBL-007 net_sample (CTX-003) ← SPEC-010, SPEC-013 | terms: TERM-014
-- 인터페이스별 1분 송수신 누계와 직전 분 대비 속도. 14일 보관. 누계가 줄면 속도는 NULL(SPEC-010).
CREATE TABLE net_sample (
  ts             INTEGER NOT NULL,
  iface          TEXT NOT NULL CHECK (iface IN ('eth0', 'tailscale0')),
  rx_total_bytes INTEGER NOT NULL CHECK (rx_total_bytes >= 0),
  tx_total_bytes INTEGER NOT NULL CHECK (tx_total_bytes >= 0),
  rx_bps         REAL CHECK (rx_bps IS NULL OR rx_bps >= 0),
  tx_bps         REAL CHECK (tx_bps IS NULL OR tx_bps >= 0),
  PRIMARY KEY (ts, iface)
) WITHOUT ROWID;

-- TBL-008 net_hourly (CTX-003) ← SPEC-012, SPEC-013 | terms: TERM-018
CREATE TABLE net_hourly (
  hour_ts        INTEGER NOT NULL CHECK (hour_ts % 3600 = 0),
  iface          TEXT NOT NULL CHECK (iface IN ('eth0', 'tailscale0')),
  sample_count   INTEGER NOT NULL CHECK (sample_count BETWEEN 1 AND 60),
  rx_bps_avg REAL, rx_bps_max REAL, tx_bps_avg REAL, tx_bps_max REAL,
  PRIMARY KEY (hour_ts, iface)
) WITHOUT ROWID;

-- TBL-009 usage_sample (CTX-003) ← SPEC-011, SPEC-014 | terms: TERM-004, TERM-019, TERM-020
-- 버킷별 1분 원본: 직전 분 대비 CPU(vCPU 1개 = 100)와 RSS 합, 프로세스 수. 14일 보관.
CREATE TABLE usage_sample (
  ts             INTEGER NOT NULL,
  bucket_id      INTEGER NOT NULL REFERENCES usage_bucket (bucket_id) ON DELETE CASCADE,
  cpu_pct        REAL NOT NULL CHECK (cpu_pct >= 0 AND cpu_pct <= 600),  -- 6 vCPU
  rss_bytes      INTEGER NOT NULL CHECK (rss_bytes >= 0),
  process_count  INTEGER NOT NULL CHECK (process_count >= 0),
  PRIMARY KEY (ts, bucket_id)
) WITHOUT ROWID;
CREATE INDEX usage_sample_by_bucket ON usage_sample (bucket_id, ts);

-- TBL-010 usage_hourly (CTX-003) ← SPEC-012, SPEC-014 | terms: TERM-018, TERM-019
CREATE TABLE usage_hourly (
  hour_ts        INTEGER NOT NULL CHECK (hour_ts % 3600 = 0),
  bucket_id      INTEGER NOT NULL REFERENCES usage_bucket (bucket_id) ON DELETE CASCADE,
  sample_count   INTEGER NOT NULL CHECK (sample_count BETWEEN 1 AND 60),
  cpu_pct_avg    REAL NOT NULL, cpu_pct_max REAL NOT NULL,
  rss_bytes_avg  INTEGER NOT NULL, rss_bytes_max INTEGER NOT NULL,
  PRIMARY KEY (hour_ts, bucket_id)
) WITHOUT ROWID;
CREATE INDEX usage_hourly_by_bucket ON usage_hourly (bucket_id, hour_ts);

-- TBL-011 folder_size (CTX-003) ← SPEC-015, SPEC-008, SPEC-021, SPEC-030 | terms: TERM-005, TERM-009
-- 폴더 크기 측정의 최신값(경로마다 한 줄). 지난 값은 TBL-012에 하루 한 번 남김.
-- category는 디스크 내역 분류(SPEC-008). owner는 풋프린트 귀속(경로 하나는 풋프린트 하나에만: 한 줄에 owner 하나).
CREATE TABLE folder_size (
  path           TEXT PRIMARY KEY CHECK (length(path) <= 4096),
  category       TEXT NOT NULL CHECK (category IN ('workspace', 'bare_repo', 'bot_home', 'claude_sessions', 'codex_sessions', 'orca_config', 'tmp', 'unattributed')),
  owner_repo_id  TEXT REFERENCES project (repo_id) ON DELETE SET NULL,
  owner_bot_id   TEXT REFERENCES bot (bot_id) ON DELETE SET NULL,
  workspace_id   TEXT REFERENCES workspace (workspace_id) ON DELETE SET NULL,
  bytes          INTEGER CHECK (bytes IS NULL OR bytes >= 0),
  file_count     INTEGER CHECK (file_count IS NULL OR file_count >= 0),
  newest_mtime   INTEGER,
  status         TEXT NOT NULL CHECK (status IN ('pending', 'ok', 'partial', 'timeout', 'gone')),
  measured_at    INTEGER,                    -- NULL이면 "측정 전"
  duration_ms    INTEGER CHECK (duration_ms IS NULL OR duration_ms >= 0),
  CHECK (owner_repo_id IS NULL OR owner_bot_id IS NULL)
);
CREATE INDEX folder_size_by_repo ON folder_size (owner_repo_id) WHERE owner_repo_id IS NOT NULL;
CREATE INDEX folder_size_by_category ON folder_size (category);

-- TBL-012 folder_size_daily (CTX-003) ← SPEC-015, SPEC-008 | terms: TERM-016
-- 경로별 하루 마지막 측정값, 90일 보관. "무엇이 늘었나"를 나중에 보이기 위한 기록.
CREATE TABLE folder_size_daily (
  day            TEXT NOT NULL CHECK (day GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'), -- KST 날짜
  path           TEXT NOT NULL,
  category       TEXT NOT NULL,
  bytes          INTEGER NOT NULL CHECK (bytes >= 0),
  PRIMARY KEY (day, path)
) WITHOUT ROWID;

-- TBL-013 alert (CTX-004) ← SPEC-003, SPEC-004, SPEC-005, SPEC-006, SPEC-001 | terms: TERM-028, TERM-033
-- 경고. 규칙: 한 규칙에 열린 경고는 하나(부분 UNIQUE 인덱스). 등급은 주의→위험으로만 오름(코드 규칙).
-- rule_id는 설정 파일의 규칙 이름(예: disk_used_pct). 90일 지난 닫힌 경고는 지움.
CREATE TABLE alert (
  alert_id       INTEGER PRIMARY KEY,
  rule_id        TEXT NOT NULL CHECK (length(rule_id) BETWEEN 1 AND 64),
  level          TEXT NOT NULL CHECK (level IN ('warning', 'critical')),
  opened_at      INTEGER NOT NULL,
  escalated_at   INTEGER,
  resolved_at    INTEGER,
  threshold      REAL NOT NULL,              -- 열 때(또는 올릴 때)의 기준
  peak_value     REAL NOT NULL,
  last_value     REAL NOT NULL,
  detail         TEXT CHECK (detail IS NULL OR length(detail) <= 200),  -- 예: "강제 종료 1회"
  CHECK (resolved_at IS NULL OR resolved_at >= opened_at)
);
CREATE UNIQUE INDEX alert_one_open_per_rule ON alert (rule_id) WHERE resolved_at IS NULL;
CREATE INDEX alert_by_time ON alert (opened_at);

-- TBL-014 disk_forecast (CTX-004) ← SPEC-007 | terms: TERM-032
-- 1시간마다 계산한 소진 예상. 최신 한 줄만 화면이 씀. 90일 보관.
CREATE TABLE disk_forecast (
  computed_at    INTEGER PRIMARY KEY,
  status         TEXT NOT NULL CHECK (status IN ('ok', 'insufficient_history', 'not_growing', 'already_over')),
  history_days   REAL NOT NULL CHECK (history_days >= 0),
  used_bytes     INTEGER NOT NULL,
  total_bytes    INTEGER NOT NULL,
  growth_bytes_per_day REAL,
  eta_90_at      INTEGER,
  CHECK ((status = 'ok') = (eta_90_at IS NOT NULL))
);

-- TBL-015 failed_unit (CTX-003) ← SPEC-017 | terms: none
-- 실패한 systemd 서비스의 현재 목록. 확인할 때마다 통째로 바꿈. 확인 시각은 TBL-017 job='units'.
CREATE TABLE failed_unit (
  scope          TEXT NOT NULL CHECK (scope IN ('system', 'user')),
  unit           TEXT NOT NULL CHECK (length(unit) BETWEEN 1 AND 256),
  failed_since   INTEGER,
  PRIMARY KEY (scope, unit)
) WITHOUT ROWID;

-- TBL-016 cleanup_run (CTX-003) ← SPEC-018 | terms: none
-- runs.jsonl에서 읽은 정리 실행. 줄의 at+apply로 한 번만 넣음. 작업공간 이름은 저장하지 않고 개수만(SPEC-018).
CREATE TABLE cleanup_run (
  run_at         INTEGER NOT NULL,
  applied        INTEGER NOT NULL CHECK (applied IN (0, 1)),
  freed_bytes    INTEGER NOT NULL CHECK (freed_bytes >= 0),
  planned_bytes  INTEGER CHECK (planned_bytes IS NULL OR planned_bytes >= 0),
  categories_json TEXT CHECK (categories_json IS NULL OR json_valid(categories_json)),  -- {tmp:{count,bytes},…}
  worktrees_removed_count INTEGER NOT NULL DEFAULT 0 CHECK (worktrees_removed_count >= 0),
  disk_used_bytes INTEGER,
  disk_total_bytes INTEGER,
  PRIMARY KEY (run_at, applied),
  CHECK (applied = 1 OR freed_bytes = 0)
) WITHOUT ROWID;

-- TBL-017 collector_job (CTX-003) ← SPEC-019, SPEC-001 | terms: TERM-036
-- 수집 작업별 마지막 상태. 오류 코드는 정해진 목록만(예외 메시지 원문 없음, REQ-070).
CREATE TABLE collector_job (
  job            TEXT PRIMARY KEY CHECK (job IN ('host', 'usage', 'catalog', 'sizes', 'units', 'cleanup', 'rollup', 'prune', 'forecast', 'backfill')),
  last_started_at INTEGER,
  last_ok_at     INTEGER,
  last_error_code TEXT CHECK (last_error_code IS NULL OR last_error_code IN ('proc_read_failed', 'orca_cli_failed', 'systemctl_failed', 'timeout', 'rule_invalid', 'mapping_unknown', 'duplicate_path', 'file_unreadable', 'db_busy', 'internal')),
  last_error_at  INTEGER,
  last_duration_ms INTEGER CHECK (last_duration_ms IS NULL OR last_duration_ms >= 0)
);

-- TBL-018 schema_version (none) ← 모든 SPEC | terms: none
-- 마이그레이션 번호. db/migrations/NNNN_*.sql을 순서대로 적용.
CREATE TABLE schema_version (
  version        INTEGER PRIMARY KEY,
  applied_at     INTEGER NOT NULL
);
