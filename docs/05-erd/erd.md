# 서울 서버 대시보드: ERD (05)

상태: **05단계 확정**(2026-11-27, 오랑이 위임 승인(추천안), 5절). 원천은 `db/schema.sql`이고 처음 마이그레이션은 `db/migrations/0001_init.sql`(같은 내용)입니다. 입력: `docs/04-functional-spec/spec.md`(04 확정), `docs/01-domain/domain.md`의 애그리거트 규칙.

- DB: SQLite 3(서버 3.45.1, Python 3.12 표준 라이브러리의 `sqlite3`), WAL 모드, 파일 하나 `~/.local/state/seoul-dashboard/dashboard.db`. 서비스 하나를 더 깔지 않으려고 골랐습니다(domain.md 결정 질문 1 추천 A).
- 사람이 보는 곳: NEXUS가 `db/schema.sql`로 그리는 ERD(병합 뒤). ERD Editor는 쓰지 않습니다. SQLite 테이블 주석(TBL ID)이 ERD Editor 가져오기·내보내기에서 사라지고, 사람이 손으로 그림을 고칠 일이 없어서입니다.

## 1. 그림

```mermaid
erDiagram
  project ||--o{ workspace : "작업공간"
  bot ||--o| workspace : "봇 홈"
  project |o--o{ bot : "봇→프로젝트 표"
  workspace ||--o| usage_bucket : "귀속 그룹"
  usage_bucket ||--o{ usage_sample : "1분"
  usage_bucket ||--o{ usage_hourly : "1시간"
  project |o--o{ folder_size : "풋프린트"
  bot |o--o{ folder_size : "봇 홈 크기"
  workspace |o--o{ folder_size : "작업공간 폴더"
  host_sample }o--|| host_hourly : "집계"
  net_sample }o--|| net_hourly : "집계"
  folder_size ||--o{ folder_size_daily : "하루 기록"
```

선 없는 테이블: `alert`(규칙 이름으로 설정 파일과 이어짐), `disk_forecast`, `failed_unit`, `cleanup_run`, `collector_job`, `schema_version`. 집계 선(`host_sample`→`host_hourly` 등)은 외래 키가 아니라 시각 범위로 이어지는 관계입니다.

## 2. 테이블

| ID | 테이블 | 컨텍스트 | 무엇 | 보관 | SPEC |
| --- | --- | --- | --- | --- | --- |
| TBL-001 | project | CTX-001 | Orca 프로젝트, bare 저장소 경로 | 사라져도 남김 | SPEC-020, SPEC-021 |
| TBL-002 | bot | CTX-001 | 봇, 홈 경로, 연결 프로젝트 | 사라져도 남김 | SPEC-020, SPEC-022 |
| TBL-003 | workspace | CTX-001 | 워크트리·폴더 작업공간, 열람 루트 후보 | 사라져도 남김 | SPEC-020, SPEC-021, SPEC-030 |
| TBL-004 | usage_bucket | CTX-003 | 자원 귀속 그룹(작업공간, Orca 공통, 시스템, 수집기) | 표본이 있는 동안 | SPEC-011, SPEC-014, SPEC-019 |
| TBL-005 | host_sample | CTX-003 | 1분 호스트 표본 | 14일 | SPEC-002, SPEC-003, SPEC-010, SPEC-013, SPEC-016 |
| TBL-006 | host_hourly | CTX-003 | 1시간 평균·최대 | 90일 | SPEC-007, SPEC-012, SPEC-013 |
| TBL-007 | net_sample | CTX-003 | 인터페이스별 1분 송수신 | 14일 | SPEC-010, SPEC-013 |
| TBL-008 | net_hourly | CTX-003 | 인터페이스별 1시간 집계 | 90일 | SPEC-012, SPEC-013 |
| TBL-009 | usage_sample | CTX-003 | 버킷별 1분 CPU·RSS | 14일 | SPEC-011, SPEC-014 |
| TBL-010 | usage_hourly | CTX-003 | 버킷별 1시간 집계 | 90일 | SPEC-012, SPEC-014 |
| TBL-011 | folder_size | CTX-003 | 경로별 최신 크기·측정 상태 | 최신값 | SPEC-008, SPEC-015, SPEC-021, SPEC-030 |
| TBL-012 | folder_size_daily | CTX-003 | 경로별 하루 마지막 크기 | 90일 | SPEC-008, SPEC-015 |
| TBL-013 | alert | CTX-004 | 경고(열림·올림·해소) | 닫힌 뒤 90일 | SPEC-001, SPEC-003~006 |
| TBL-014 | disk_forecast | CTX-004 | 소진 예상 계산 결과 | 90일 | SPEC-007 |
| TBL-015 | failed_unit | CTX-003 | 실패한 systemd 서비스 현재 목록 | 현재만 | SPEC-017 |
| TBL-016 | cleanup_run | CTX-003 | runs.jsonl에서 읽은 정리 실행 | 90일 | SPEC-018 |
| TBL-017 | collector_job | CTX-003 | 수집 작업별 마지막 상태 | 현재만 | SPEC-001, SPEC-019 |
| TBL-018 | schema_version | 없음 | 마이그레이션 번호 | 늘 | 전체 |

## 3. 애그리거트 규칙을 DB가 지키는 곳

| 규칙 (domain.md) | DB 제약 |
| --- | --- |
| 한 규칙에 열린 경고는 하나(CTX-004 경고) | `alert_one_open_per_rule`: `resolved_at IS NULL`인 줄에 `rule_id` 부분 UNIQUE |
| 한 시각·한 지표에 값 하나(CTX-003 자원 시계열) | `host_sample.ts` PK, `usage_sample (ts, bucket_id)` PK, `net_sample (ts, iface)` PK |
| 수집이 빠진 구간은 0이 아니라 빈 구간 | 지표 열이 NULL 허용, 빠진 분은 행 없음 |
| 경로 하나는 풋프린트 하나에만(CTX-001 프로젝트 풋프린트) | `folder_size.path` PK, `owner_repo_id`와 `owner_bot_id` 중 하나만(CHECK) |
| 워크트리는 프로젝트를 가짐, bare 저장소는 작업공간이 아님 | `workspace` CHECK, bare 경로는 `project.bare_repo_path` |
| 작업공간 버킷은 작업공간 하나, 특수 버킷은 종류마다 하나 | `usage_bucket` CHECK와 `usage_bucket_one_special` 부분 UNIQUE |
| 시험 정리는 지운 양 0 | `cleanup_run` CHECK `applied = 1 OR freed_bytes = 0` |
| 집계는 같은 시간을 두 번 만들지 않음(SPEC-012 반복) | `host_hourly.hour_ts` PK, `hour_ts % 3600 = 0` |

DB 밖에서 코드가 지키는 규칙: 경고 등급은 주의→위험으로만 오름, 히스테리시스 해소, `/proc/<pid>/environ`을 읽지 않음, 작업공간 이름을 정리 기록에 저장하지 않음(열이 없음).

## 4. 검사 결과

- SPEC의 데이터마다 테이블·열이 있습니다(2절 SPEC 열). SPEC-031(미리보기)·SPEC-032(읽기 전용)·SPEC-040·041(접속)은 DB를 쓰지 않습니다(파일 시스템·설정·nftables).
- 모든 테이블에 PK와 TBL ID가 있고, 쓰이지 않는 테이블은 없습니다.
- `db/migrations/0001_init.sql`을 빈 DB에 적용해 테이블 18개와 `schema_version` 1이 만들어짐을 확인했습니다(Python `sqlite3`, SQLite 3.45.1). 부분 UNIQUE·CHECK 제약 3개가 잘못된 줄을 거절하는 것도 확인했습니다.
- 크기 예상 `[추론]`: `usage_sample`이 가장 큽니다(버킷 약 30개 × 1,440분 × 14일 ≈ 60만 줄, 인덱스 포함 약 50MB). 나머지를 더해 90일 운영 뒤 약 100MB로, REQ-064(300MB 이하)와 01 확정 "(약 100MB)" 안입니다. 11단계에서 실측합니다.
- ERD 도구 내보내기와 비교: 해당 없음(ERD 도구를 쓰지 않음).
- 용어: 테이블 주석마다 TERM ID 또는 `terms: none`, 테이블이 없는 용어는 `-- without a table:` 줄에 적었습니다.

## 5. 체크포인트 기록 (2026-11-27)

오랑이 위임 승인(추천안). 근거: 사용자님 위임 "추천 모두 승인"(2026-11-23), "DDD랑 목업때만"(2026-11-27), 05~08 진행 방식 오랑이 지시(2026-11-27, 외주가 전달). 질문과 추천안:

1. 스키마 확정: 테이블 18개로 06 API를 씀 → 추천 "이대로"
2. DB 종류: SQLite 파일 하나(새로 깔 것 없음) → 추천 "SQLite"
3. 사람이 보는 곳: NEXUS의 ERD 그림만, ERD Editor는 쓰지 않음 → 추천 "NEXUS만"

01·02 승인 항목을 바꾸지 않고, 삭제·배포·병합·외부 발송에 닿지 않으므로 묻지 않고 진행했습니다.

## SPEC-010 PSI 보완 (BUG-002, 검토 대기)

확정 명세의 CPU·메모리·I/O 압박은 `some`과 `full` 각각 avg10·avg60·avg300을 수집한다. 처음 DDL에는 11개 원본 열이 빠져 있어 `db/schema.sql`에 추가하고 기존 DB에는 `0002_psi_detail.sql`로 적용한다. 기존 표본의 새 열은 NULL이며, 0001 마이그레이션은 바꾸지 않는다. 기존 열과 API 응답을 제거하거나 변경하지 않는다.

## 메모리 시간 집계 보완 (BUG-007, 검토 대기)

SPEC-012·013은 시간당 평균과 최대를 사용하지만 TBL-006의 가용 메모리 열에는 최소만 있었다. `mem_available_max`를 추가하고 기존 행에는 NULL을 둔다. 0001·0002는 바꾸지 않으며 기존 최소 열도 유지한다.
