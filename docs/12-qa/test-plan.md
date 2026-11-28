# 12단계 QA 계획

상태: 작성 중. 모든 실행은 개발 환경의 임시 DB에서 수행하며 실제 서비스는 설치하지 않는다. 각 케이스는 명세의 인수 조건 전체와 예외를 포함한다. API 응답 70개, SPEC 인수 조건 25개, 화면 상태 84개와 흐름 이동 109개는 통과했고 나머지는 충분한 증거를 얻지 못해 not run이다.

| ID | 대상 | 검증 | 실행 | 게이트 | 상태 | 실행 증거 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-001 | SPEC-001 상태 요약 | Given 위험 경고 1개·주의 경고 2개가 열려 있을 때, When 요약을 열면, Then "위험"과 세 경고 이름이 보인다. Given 마지막 표본이 4분 전일 때, Then "확인 불가"와 "4분 전 값"이 보이고 "괜찮음"은 보이지 않는다 | api / agent | gate | pass | 개발 서버 c3dddaf, tests/test_acceptance.py 및 tests/browser_walk.mjs: 위험·주의 이유와 오래된 값 |
| TC-002 | SPEC-002 현재값 카드 | Given 디스크 37%·주의 기준 80%일 때, Then 디스크 카드는 "37%, 여유 57GB, 괜찮음" | api / agent | gate | pass | 개발 서버 c3dddaf, tests/test_acceptance.py 및 tests/browser_walk.mjs: 37%·여유 57GB 카드 |
| TC-003 | SPEC-003 경고 열기 | Given 디스크 81%가 10분 이어질 때, Then 디스크 주의 경고가 1개 열린다. Given 같은 상태가 20분 더 이어질 때, Then 경고는 여전히 1개다. Given 주의가 열린 뒤 91%가 10분 이어질 때, Then 같은 경고가 위험이 된다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_alerts.py: 디스크 주의 유지·위험 승격 |
| TC-004 | SPEC-004 경고 해소 | Given 디스크 주의가 열려 있고 74%가 10분 이어질 때, Then 경고가 닫히고 해소 시각이 남는다. Given 76%가 이어질 때, Then 닫히지 않는다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_alerts.py: 디스크 74% 해소 및 76% 유지 |
| TC-005 | SPEC-005 OOM 즉시 위험 | Given oom_kill이 0→1이 될 때, Then 같은 분에 "메모리 위험: 강제 종료 1회"가 열린다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_alerts.py: OOM 0→1 즉시 위험과 건수 |
| TC-006 | SPEC-006 경고 목록·이력 | Given 경고 3개가 열렸다 닫혔을 때, Then 이력에 3줄이 최근 순으로 보인다 | api / agent | gate | pass | 개발 서버 ed6e954, tests/test_contracts.py 및 tests/browser_walk.mjs: 경고 세 건의 최근 순 이력 |
| TC-007 | SPEC-007 디스크 소진 예상일 | Given 지난 7일 하루 1GB씩 늘고 사용 19GB/90GB일 때, Then 예상일은 약 62일 뒤다. Given 기록이 2일일 때, Then "판단 보류(기록 2일)" | api / agent | gate | pass | 개발 서버 b940a0e, tests/test_forecast.py 및 브라우저 주입: 62일 예상과 기록 2일 판단 보류 |
| TC-008 | SPEC-008 디스크 내역 | Given `/tmp` 7.6G·작업공간 15.6G·사용 33G일 때, Then `/tmp`가 약 23%로 보인다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_disk_api.py 및 tests/browser_walk.mjs: 임시 파일 7.6GB/33GB 약 23% |
| TC-009 | SPEC-010 호스트 표본 수집 | Given 수집기가 5분 멈췄을 때, Then 그 5분은 행이 없고 그래프에서 끊겨 보인다 PSI 원본 18개 열이 수집·저장된다(BUG-002). | api / agent | gate | pass | 개발 서버 b940a0e, tests/test_metrics.py 및 브라우저 주입: 누락 5분과 그래프 단절; tests/test_psi_schema.py: PSI 열·값 검증 |
| TC-010 | SPEC-011 프로세스 귀속 | Given cwd가 `~/.orca/bots/bot-3`인 claude 프로세스, Then 그 CPU·RSS는 봇 실장님 버킷에 들어간다. Given cwd가 `/`인 `orca-provider-e`의 자식이 `~/orca/workspaces/orca-seoul-dashboard/ddd`에 있을 때, Then 자식은 `ddd`, 부모는 "Orca 공통" | api / agent | gate | pass | 개발 서버 ed6e954, tests/test_usage.py와 실제 /proc: 봇·작업공간 cwd 및 Orca 부모 귀속 |
| TC-011 | SPEC-012 보관·집계·삭제 | Given 15일 전 원본이 있을 때, When 삭제가 돌면, Then 원본은 없고 그 시간의 집계는 남는다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_retention.py: 원본 삭제와 시간 집계 보존 |
| TC-012 | SPEC-013 추이 조회 | Given 기간 7d, Then CPU 계열 점은 1,008개 이하이고 수집기가 멈춘 구간은 null이다 90일에는 2,160점과 가용 메모리 시간 최대를 보존한다(BUG-003·007). | api / agent | gate | pass | 개발 서버 b940a0e, tests/test_metrics.py 및 브라우저 주입: 7일 1,008점 이하와 빈 구간; tests/test_metrics.py·test_retention.py: 90일 상한·가용 메모리 최대 |
| TC-013 | SPEC-014 작업공간별 자원 순위 | Given 지난 1시간 봇 실장님이 CPU 40%로 가장 높을 때, Then 1위에 실장님이 보인다 한 분 40%, 다음 분 프로세스 없음이면 평균은 20%다(BUG-023). | api / agent | gate | pass | 개발 서버 c7b111a, tests/test_metrics.py 및 tests/browser_walk.mjs: 봇 CPU 40% 1위; tests/test_usage.py: 프로세스 없는 분의 0을 평균에 포함 |
| TC-014 | SPEC-015 폴더 크기 측정 | Given `/tmp`를 측정할 때 다른 사용자 파일이 있으면, Then 읽을 수 있는 부분 합과 `partial`이 남는다 탐색 중 디렉터리가 외부 링크로 바뀌어도 외부를 읽지 않는다(BUG-013). | api / agent | gate | pass | 개발 서버 ff0236a, 실제 30분 예약 측정: /tmp partial과 읽을 수 있는 8,241,405,707바이트를 임시 DB에 저장; tests/test_sizes.py: 디렉터리 교체 중 no-follow |
| TC-015 | SPEC-016 지난 기록 채우기 | Given sa20~sa27이 있을 때, Then 7d 그래프가 첫날부터 10분 간격으로 보인다 | api / agent | gate | pass | 개발 서버 b940a0e, tests/test_backfill.py: 합성 sa20~27 7일, 실제 시작 시 sysstat 234개 가져오기 |
| TC-016 | SPEC-017 실패한 서비스 목록 | Given 실패 서비스 1개, Then 경고 화면에 이름과 실패 시각이 보이고 상태 판정은 바뀌지 않는다 사용자 서비스 조회에 필요한 XDG 런타임을 설정한다(BUG-016). | api / agent | gate | pass | 개발 서버 ed6e954, tests/test_jobs.py·test_acceptance.py 및 브라우저: 실패 서비스 시각과 판정 독립; XDG_RUNTIME_DIR로 실제 사용자 systemctl 조회 확인; systemd 서비스 안에서는 미확인 |
| TC-017 | SPEC-018 서버 정리 기록 | Given 파일에 시험 실행 1줄만 있을 때, Then "아직 실제 정리 없음"과 "시험 실행 MM-DD HH:mm, 지울 예정 1.1GB"가 보인다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_jobs.py 및 tests/browser_walk.mjs: 시험 실행만 있을 때 안내 |
| TC-018 | SPEC-019 수집기 상태 | Given Orca CLI가 실패했을 때, Then 카탈로그 작업에 `orca_cli_failed`와 마지막 성공 시각이 보인다 | api / agent | gate | pass | 개발 서버 ed6e954, tests/test_jobs.py 및 브라우저: 카탈로그 오류 코드와 마지막 성공 보존 |
| TC-019 | SPEC-020 카탈로그 갱신 | Given marong2에 작업공간 3개와 bare 저장소가 있을 때, Then marong2 아래 작업공간 3개가 보인다. Given 작업공간이 목록에서 빠질 때, Then 5분 안에 "사라짐"으로 바뀌고 지난 자원 기록은 남는다 | api / agent | gate | pass | 개발 서버 b940a0e, tests/test_catalog.py 및 tests/catalog_schedule_run.py: 합성 Orca 목록의 5분 주기 제거와 표본 보존 |
| TC-020 | SPEC-021 프로젝트 목록·풋프린트 | Given siljang.ai 작업공간 경로의 Claude 세션 폴더가 있을 때, Then siljang.ai 풋프린트에 그 크기가 더해지고 경로가 목록에 있다 | api / agent | gate | pass | 개발 서버 c7b111a, tests/test_catalog.py 및 tests/browser_walk.mjs: Claude 기록 크기를 프로젝트에 합산 |
| TC-021 | SPEC-022 봇 목록·연결 | Given 표에 마롱이→marong2가 있을 때, Then 마롱이 줄에 marong2가 보이고, 표에 없는 외주가는 "연결 안 됨" | api / agent | gate | pass | 개발 서버 c7b111a, tests/test_catalog.py 및 tests/browser_walk.mjs: 봇과 프로젝트 연결·미연결 |
| TC-022 | SPEC-030 폴더 목록 | Given 루트 안 `.env` 파일, Then 목록에 없다. Given `../../.ssh`, Then 입력 오류. Given 루트 밖을 가리키는 링크 `docs`, Then 목록에는 링크로 보이고 열면 "열 수 없는 경로". Given 허용 기준 자체가 외부를 가리키는 링크(BUG-054), Then 카탈로그 등록과 폴더 열람을 거절한다 | api / agent | gate | pass | 개발 서버 426d823, tests/test_contracts.py·test_catalog.py·test_files.py: 숨김·상위 이탈·외부 링크 및 기준 경로 교체 차단(BUG-054) |
| TC-023 | SPEC-031 파일 미리보기 | Given 2MB 로그, Then "1MB가 넘어 내용을 보이지 않음"과 크기가 보인다. Given `token.json`, Then "열 수 없는 경로" | api / agent | gate | pass | 개발 서버 426d823, tests/test_contracts.py: 2MB 미리보기 제한과 숨긴 token.json |
| TC-024 | SPEC-032 읽기 전용 요청만 | Given POST 요청, Then 405와 Allow 헤더 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_server.py: POST 405와 Allow |
| TC-025 | SPEC-040 주소 바인딩과 방화벽 | Given 허용 목록 밖 tailnet 기기, Then 연결이 시간 초과로 끝난다. Given eth0 공인 주소로 접속, Then 연결되지 않는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-026 | SPEC-041 Host 이름 확인 | Given 허용 기기의 브라우저가 다른 사이트에서 DNS rebinding으로 이 주소를 부를 때(Host가 다른 이름), Then 421이고 데이터가 나가지 않는다 | api / agent | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py: 14개 API의 다른 Host 421 및 데이터 미노출 |

## 해당 없음으로 정의된 상태

미실행 22개 중 TC-105·115·125·135·143·153·163·175·184·192는 08 공통 규칙에서 로그인과 권한 거부 화면이 없으므로 해당 없음이다. TC-174는 미리보기 자동 갱신이 없어 오래된 값 상태가 없고, TC-188은 작업 목록이 항상 10줄이라 빈 상태가 없다. 원래 ID는 보존하며 통과나 사용자 면제로 세지 않고 표에는 `not run`으로 둔다. 실제 네트워크 차단은 별도 TC-025에서 확인해야 한다.

## API 응답·화면 상태·흐름 이동

| ID | 대상 | 검증 | 실행 | 게이트 | 상태 | 실행 증거 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-027 | API-001#200 (SPEC-001·SPEC-002·SPEC-005·SPEC-019) | /api/summary의 200 응답 형태·효과를 계약과 비교한다. 동시 수집 중 한 응답은 한 DB 스냅샷만 읽는다(BUG-034). | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교; tests/test_contracts.py: 요청 중 갱신의 스냅샷 일관성 |
| TC-028 | API-001#421 (SPEC-001·SPEC-002·SPEC-005·SPEC-019) | /api/summary의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-029 | API-001#503 (SPEC-001·SPEC-002·SPEC-005·SPEC-019) | /api/summary의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-030 | API-001#default (SPEC-001·SPEC-002·SPEC-005·SPEC-019) | /api/summary의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-031 | API-002#200 (SPEC-013·SPEC-010·SPEC-016) | /api/metrics의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-032 | API-002#400 (SPEC-013·SPEC-010·SPEC-016) | /api/metrics의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-033 | API-002#421 (SPEC-013·SPEC-010·SPEC-016) | /api/metrics의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-034 | API-002#503 (SPEC-013·SPEC-010·SPEC-016) | /api/metrics의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-035 | API-002#default (SPEC-013·SPEC-010·SPEC-016) | /api/metrics의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-036 | API-003#200 (SPEC-014·SPEC-011) | /api/usage의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-037 | API-003#400 (SPEC-014·SPEC-011) | /api/usage의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-038 | API-003#421 (SPEC-014·SPEC-011) | /api/usage의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-039 | API-003#503 (SPEC-014·SPEC-011) | /api/usage의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-040 | API-003#default (SPEC-014·SPEC-011) | /api/usage의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-041 | API-004#200 (SPEC-014) | /api/usage/{bucketId}의 200 응답 형태·효과를 계약과 비교한다. 90일 버킷 계열에는 시간 최대가 포함된다(BUG-008). | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교; tests/test_metrics.py: 버킷 90일 최대 계열 |
| TC-042 | API-004#400 (SPEC-014) | /api/usage/{bucketId}의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-043 | API-004#404 (SPEC-014) | /api/usage/{bucketId}의 404 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-044 | API-004#421 (SPEC-014) | /api/usage/{bucketId}의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-045 | API-004#503 (SPEC-014) | /api/usage/{bucketId}의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-046 | API-004#default (SPEC-014) | /api/usage/{bucketId}의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-047 | API-005#200 (SPEC-007·SPEC-008·SPEC-018·SPEC-015) | /api/disk의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-048 | API-005#421 (SPEC-007·SPEC-008·SPEC-018·SPEC-015) | /api/disk의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-049 | API-005#503 (SPEC-007·SPEC-008·SPEC-018·SPEC-015) | /api/disk의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-050 | API-005#default (SPEC-007·SPEC-008·SPEC-018·SPEC-015) | /api/disk의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-051 | API-006#200 (SPEC-006·SPEC-003·SPEC-004·SPEC-005) | /api/alerts의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-052 | API-006#400 (SPEC-006·SPEC-003·SPEC-004·SPEC-005) | /api/alerts의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-053 | API-006#421 (SPEC-006·SPEC-003·SPEC-004·SPEC-005) | /api/alerts의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-054 | API-006#503 (SPEC-006·SPEC-003·SPEC-004·SPEC-005) | /api/alerts의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-055 | API-006#default (SPEC-006·SPEC-003·SPEC-004·SPEC-005) | /api/alerts의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-056 | API-007#200 (SPEC-017) | /api/services/failed의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-057 | API-007#421 (SPEC-017) | /api/services/failed의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-058 | API-007#503 (SPEC-017) | /api/services/failed의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-059 | API-007#default (SPEC-017) | /api/services/failed의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-060 | API-008#200 (SPEC-021·SPEC-020) | /api/projects의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-061 | API-008#421 (SPEC-021·SPEC-020) | /api/projects의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-062 | API-008#503 (SPEC-021·SPEC-020) | /api/projects의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-063 | API-008#default (SPEC-021·SPEC-020) | /api/projects의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-064 | API-009#200 (SPEC-021·SPEC-022) | /api/projects/{repoId}의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-065 | API-009#400 (SPEC-021·SPEC-022) | /api/projects/{repoId}의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-066 | API-009#404 (SPEC-021·SPEC-022) | /api/projects/{repoId}의 404 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-067 | API-009#421 (SPEC-021·SPEC-022) | /api/projects/{repoId}의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-068 | API-009#503 (SPEC-021·SPEC-022) | /api/projects/{repoId}의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-069 | API-009#default (SPEC-021·SPEC-022) | /api/projects/{repoId}의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-070 | API-010#200 (SPEC-022) | /api/bots의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-071 | API-010#421 (SPEC-022) | /api/bots의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-072 | API-010#503 (SPEC-022) | /api/bots의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-073 | API-010#default (SPEC-022) | /api/bots의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-074 | API-011#200 (SPEC-030) | /api/browse/{rootId}의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-075 | API-011#400 (SPEC-030) | /api/browse/{rootId}의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-076 | API-011#404 (SPEC-030) | /api/browse/{rootId}의 404 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-077 | API-011#421 (SPEC-030) | /api/browse/{rootId}의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-078 | API-011#503 (SPEC-030) | /api/browse/{rootId}의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-079 | API-011#default (SPEC-030) | /api/browse/{rootId}의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-080 | API-012#200 (SPEC-031) | /api/preview/{rootId}의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-081 | API-012#400 (SPEC-031) | /api/preview/{rootId}의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-082 | API-012#404 (SPEC-031) | /api/preview/{rootId}의 404 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-083 | API-012#421 (SPEC-031) | /api/preview/{rootId}의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-084 | API-012#503 (SPEC-031) | /api/preview/{rootId}의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-085 | API-012#default (SPEC-031) | /api/preview/{rootId}의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-086 | API-013#200 (SPEC-031) | /api/image/{rootId}의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-087 | API-013#400 (SPEC-031) | /api/image/{rootId}의 400 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-088 | API-013#404 (SPEC-031) | /api/image/{rootId}의 404 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-089 | API-013#415 (SPEC-031) | /api/image/{rootId}의 415 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-090 | API-013#421 (SPEC-031) | /api/image/{rootId}의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-091 | API-013#503 (SPEC-031) | /api/image/{rootId}의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-092 | API-013#default (SPEC-031) | /api/image/{rootId}의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-093 | API-014#200 (SPEC-019) | /api/collector의 200 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-094 | API-014#421 (SPEC-019) | /api/collector의 421 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-095 | API-014#503 (SPEC-019) | /api/collector의 503 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 200 JSON은 스키마 비교 |
| TC-096 | API-014#default (SPEC-019) | /api/collector의 default 응답 형태·효과를 계약과 비교한다. | api | gate | pass | 개발 서버 9c1a73b, tests/test_contracts.py; 오류 500은 주입 |
| TC-097 | SCR-001#normal (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. 사이트맵의 각 화면 주소를 직접 열 수 있다(BUG-010). | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 실제 표본 판정·카드·반응형 배치; tests/test_server.py: 확정 화면 경로 직접 열기 |
| TC-098 | SCR-001#warning (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 5b3a52a, tests/browser_walk.mjs: 주의 판정·이유·해당 카드 등급 |
| TC-099 | SCR-001#loading (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 요약 요청을 보류한 동안 회색 자리 |
| TC-100 | SCR-001#preparing (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 503 준비 표시·카드 자리와 10초 자동 재시도 |
| TC-101 | SCR-001#empty (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 첫 표본 없음과 값 없음 5개 |
| TC-102 | SCR-001#stale (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 4분 전 값·회색 카드·수집기 링크 |
| TC-103 | SCR-001#error (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 첫 오류·식별자·이전 값과 재시도 |
| TC-104 | SCR-001#misdirected (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 421 메시지와 허용 주소 |
| TC-105 | SCR-001#permission (SPEC-001·SPEC-002) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-106 | SCR-002#normal (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. 그래프에서 시각을 고르면 해당 시각의 값이 보인다(BUG-030). | agent | gate | pass | Chromium tests/browser_walk.mjs: 실제 API 목록과 393·1366px 배치 확인; tests/browser_walk.mjs: 그래프 포인터 선택 |
| TC-107 | SCR-002#gaps (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 03d68aa, tests/browser_walk.mjs: null 구간 회색 표시와 기록 없음 |
| TC-108 | SCR-002#loading (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-109 | SCR-002#empty (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 03d68aa, tests/browser_walk.mjs: 빈 그래프와 빈 순위 안내 |
| TC-110 | SCR-002#partial-history (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 표시와 응답 주입 |
| TC-111 | SCR-002#error (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 자원 첫 오류 및 부분 이전 값·재시도 |
| TC-112 | SCR-002#bad-param (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 03d68aa, tests/browser_walk.mjs: 잘못된 자원 주소와 기본값 링크 |
| TC-113 | SCR-002#stale (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-114 | SCR-002#preparing (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-115 | SCR-002#permission (SPEC-013·SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-116 | SCR-003#normal (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. 활성 작업공간 경로를 누르면 해당 폴더가 열린다(BUG-029). | agent | gate | pass | Chromium tests/browser_walk.mjs: 정상 및 수집 오류 표시 응답 주입; tests/browser_walk.mjs: 활성 자원 경로에서 폴더 이동 |
| TC-117 | SCR-003#removed (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-118 | SCR-003#loading (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-119 | SCR-003#empty (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-120 | SCR-003#not-found (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-121 | SCR-003#bad-param (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-122 | SCR-003#error (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 자원 상세 첫 오류와 이전 값·재시도 |
| TC-123 | SCR-003#stale (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 다시 읽기 실패 시 이전 값과 재시도 |
| TC-124 | SCR-003#preparing (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-125 | SCR-003#permission (SPEC-014) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-126 | SCR-004#normal (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 정상 및 수집 오류 표시 응답 주입 |
| TC-127 | SCR-004#forecast-pending (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 디스크 기록 2일 판단 보류 |
| TC-128 | SCR-004#not-growing (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 03d68aa, tests/browser_walk.mjs: 지난 7일 증가 없음 안내 |
| TC-129 | SCR-004#cleanup-none (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 첫 예정일·시험 실행 및 지난 날짜 재확인 |
| TC-130 | SCR-004#breakdown-pending (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 03d68aa, tests/browser_walk.mjs: 측정 전 분류와 합계 불일치 안내 |
| TC-131 | SCR-004#loading (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-132 | SCR-004#error (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 디스크 첫 오류와 이전 값·재시도 |
| TC-133 | SCR-004#stale (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 다시 읽기 실패 시 이전 값과 재시도 |
| TC-134 | SCR-004#preparing (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-135 | SCR-004#permission (SPEC-007·SPEC-008·SPEC-018) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-136 | SCR-005#normal (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 프로젝트 크기순·봇 연결 상태 응답 주입 |
| TC-137 | SCR-005#bots (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 프로젝트 크기순·봇 연결 상태 응답 주입 |
| TC-138 | SCR-005#loading (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-139 | SCR-005#empty (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 426d823, tests/browser_walk.mjs: 빈 프로젝트 목록의 5분 갱신 안내 |
| TC-140 | SCR-005#stale (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-141 | SCR-005#error (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 프로젝트 첫 오류와 이전 값·재시도 |
| TC-142 | SCR-005#preparing (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-143 | SCR-005#permission (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-144 | SCR-006#normal (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 표시와 응답 주입 |
| TC-145 | SCR-006#measuring (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 프로젝트 측정 상태·오류 응답 주입 |
| TC-146 | SCR-006#removed (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 프로젝트 측정 상태·오류 응답 주입 |
| TC-147 | SCR-006#loading (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-148 | SCR-006#not-found (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 프로젝트 측정 상태·오류 응답 주입 |
| TC-149 | SCR-006#bad-param (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 프로젝트 측정 상태·오류 응답 주입 |
| TC-150 | SCR-006#error (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 프로젝트 상세 첫 오류와 이전 값·재시도 |
| TC-151 | SCR-006#stale (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 다시 읽기 실패 시 이전 값과 재시도 |
| TC-152 | SCR-006#preparing (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-153 | SCR-006#permission (SPEC-021·SPEC-022) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-154 | SCR-007#normal (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 실제 API 목록과 393·1366px 배치 확인 |
| TC-155 | SCR-007#empty (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ca38bef, tests/browser_walk.mjs: 빈 폴더 메시지와 숨긴 개수 미표시 |
| TC-156 | SCR-007#truncated (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ca38bef, tests/browser_walk.mjs: 2,000개 제한 안내 |
| TC-157 | SCR-007#unavailable (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ca38bef, tests/browser_walk.mjs: 404 열 수 없는 경로와 상위 폴더 링크 |
| TC-158 | SCR-007#bad-param (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ca38bef, tests/browser_walk.mjs: 400 입력 오류와 루트 복구 링크 |
| TC-159 | SCR-007#loading (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-160 | SCR-007#error (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 폴더 첫 오류와 이전 값·재시도 |
| TC-161 | SCR-007#stale (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 다시 읽기 실패 시 이전 값과 재시도 |
| TC-162 | SCR-007#preparing (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-163 | SCR-007#permission (SPEC-030) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-164 | SCR-008#text (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 실제 README의 이름·크기·줄 번호와 원문 |
| TC-165 | SCR-008#image (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 실제 1366px PNG를 393px 화면에서 미리보기 |
| TC-166 | SCR-008#too-large (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 2MB 응답의 표시 제한과 크기 |
| TC-167 | SCR-008#binary (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 바이너리 미리보기 제한 |
| TC-168 | SCR-008#image-failed (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 이미지 로드 실패 안내 |
| TC-169 | SCR-008#unavailable (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 열 수 없는 파일과 상위 폴더 링크 |
| TC-170 | SCR-008#bad-param (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 잘못된 파일 요청의 입력 오류 |
| TC-171 | SCR-008#loading (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-172 | SCR-008#error (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 미리보기 첫 오류와 재시도 |
| TC-173 | SCR-008#preparing (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-174 | SCR-008#stale (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-175 | SCR-008#permission (SPEC-031) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-176 | SCR-009#normal (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-177 | SCR-009#empty (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-178 | SCR-009#loading (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-179 | SCR-009#bad-param (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-180 | SCR-009#services-stale (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-181 | SCR-009#error (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 경고 첫 오류 및 서비스 이전 값·재시도 |
| TC-182 | SCR-009#stale (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-183 | SCR-009#preparing (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-184 | SCR-009#permission (SPEC-006·SPEC-017) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-185 | SCR-010#normal (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. 측정 전 작업도 표시되고 완료 작업에 소요 시간이 남는다(BUG-017·022). | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 표시와 응답 주입; tests/test_sizes.py·test_contracts.py: 소요 시간과 실행 전 10개 작업 |
| TC-186 | SCR-010#job-error (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | Chromium tests/browser_walk.mjs: 정상 및 수집 오류 표시 응답 주입 |
| TC-187 | SCR-010#loading (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 ed3118e, tests/browser_walk.mjs: 요청 보류 중 화면별 로딩 자리 확인 |
| TC-188 | SCR-010#empty (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-189 | SCR-010#error (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 c3dddaf, tests/browser_walk.mjs: 수집기 첫 오류와 이전 값·재시도 |
| TC-190 | SCR-010#stale (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 다시 읽기 실패 시 이전 값과 재시도 |
| TC-191 | SCR-010#preparing (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | pass | 개발 서버 e19877e, tests/browser_walk.mjs: 503 표시와 10초 자동 복구 |
| TC-192 | SCR-010#permission (SPEC-019) | 해당 화면 상태의 표시와 다음 동작을 화면 정의와 비교한다. | agent | gate | not run | 개발 서버 미실행 |
| TC-193 | FL-001-server-status e1 | 흐름 이동을 확인한다: A([대시보드 주소 열기]) e1@--> B{허용 기기에서<br/>Tailscale로?<br/>REQ-050·051} | agent | gate | not run | 개발 서버 미실행 |
| TC-194 | FL-001-server-status e2 | 흐름 이동을 확인한다: B e2@-->\|아니오\| X([연결 안 됨<br/>방화벽이 버림]) | agent | gate | not run | 개발 서버 미실행 |
| TC-195 | FL-001-server-status e3 | 흐름 이동을 확인한다: B e3@-->\|예\| C[상태 요약 요청] | agent | gate | not run | 개발 서버 미실행 |
| TC-196 | FL-001-server-status e4 | 흐름 이동을 확인한다: DB[(대시보드 DB)] e4@==> C | agent | gate | pass | tests/test_contracts.py: 임시 DB 값이 실제 HTTP 응답으로 전달됨 |
| TC-197 | FL-001-server-status e5 | 흐름 이동을 확인한다: C e5@--> D{마지막 표본이<br/>3분 이내?<br/>REQ-067} | agent | gate | pass | tests/test_server.py와 Chromium 상태 신선도 분기 |
| TC-198 | FL-001-server-status e6 | 흐름 이동을 확인한다: D e6@-->\|아니오\| E[확인 불가 판정<br/>n분 전 값 표시] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 오래된 요약에서 확인 불가와 4분 전 값 |
| TC-199 | FL-001-server-status e7 | 흐름 이동을 확인한다: D e7@-->\|예\| F[한 줄 판정<br/>괜찮음·주의·위험<br/>REQ-045] | agent | gate | pass | 개발 서버 9c1a73b, tests/browser_walk.mjs 및 상태 화면 캡처: 실제 표본의 현재 판정 |
| TC-200 | FL-001-server-status e8 | 흐름 이동을 확인한다: F e8@--> G[CPU·메모리·디스크<br/>현재값 카드<br/>REQ-020] | agent | gate | pass | 개발 서버 9c1a73b, tests/browser_walk.mjs 및 상태 화면 캡처: 현재값 카드 |
| TC-201 | FL-001-server-status e9 | 흐름 이동을 확인한다: E e9@--> G | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 오래된 요약에서도 다섯 카드 표시 |
| TC-202 | FL-001-server-status e10 | 흐름 이동을 확인한다: G e10@--> H{열린 경고가<br/>있나?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 경고 시각·값·오류와 추이 이동 응답 주입 |
| TC-203 | FL-001-server-status e11 | 흐름 이동을 확인한다: H e11@-->\|없음\| Z([판단 끝]) | agent | gate | pass | Chromium tests/browser_walk.mjs: 분기·화면 이동 응답 주입 |
| TC-204 | FL-001-server-status e12 | 흐름 이동을 확인한다: H e12@-->\|있음\| I[경고 목록<br/>규칙·등급·시작 시각<br/>REQ-040·042] | agent | gate | pass | Chromium tests/browser_walk.mjs: 경고 시각·값·오류와 추이 이동 응답 주입 |
| TC-205 | FL-001-server-status e13 | 흐름 이동을 확인한다: I e13@--> J[경고를 눌러<br/>그 지표 추이 보기<br/>FL-003] | agent | gate | pass | Chromium tests/browser_walk.mjs: 경고 시각·값·오류와 추이 이동 응답 주입 |
| TC-206 | FL-001-server-status e14 | 흐름 이동을 확인한다: J e14@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-207 | FL-001-server-status e15 | 흐름 이동을 확인한다: C e15@-->\|요청 실패\| K[불러오지 못함<br/>다시 시도] | agent | gate | pass | Chromium tests/browser_walk.mjs: 경고 시각·값·오류와 추이 이동 응답 주입 |
| TC-208 | FL-001-server-status e16 | 흐름 이동을 확인한다: K e16@--> C | agent | gate | pass | 개발 서버 d3e700d, tests/browser_walk.mjs: 상태 첫 오류의 다시 시도를 눌러 정상 복구 |
| TC-209 | FL-002-disk-need e1 | 흐름 이동을 확인한다: A([디스크 카드 누르기]) e1@--> B[사용률·여유·inode<br/>REQ-020] | agent | gate | pass | 개발 서버 d3e700d, tests/browser_walk.mjs: 상태의 실제 디스크 카드를 눌러 디스크 화면으로 이동 |
| TC-210 | FL-002-disk-need e2 | 흐름 이동을 확인한다: DB[(대시보드 DB)] e2@==> B | agent | gate | pass | tests/test_contracts.py: 임시 DB 값이 실제 HTTP 응답으로 전달됨 |
| TC-211 | FL-002-disk-need e3 | 흐름 이동을 확인한다: B e3@--> C{지난 디스크 기록이<br/>3일 이상?} | agent | gate | pass | tests/test_forecast.py: 3일 경계와 증가 여부 분기 |
| TC-212 | FL-002-disk-need e4 | 흐름 이동을 확인한다: C e4@-->\|아니오\| D[소진 예상일<br/>판단 보류<br/>REQ-044] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 디스크 기록 2일에 판단 보류 |
| TC-213 | FL-002-disk-need e5 | 흐름 이동을 확인한다: C e5@-->\|예\| E{7일 추세가<br/>늘고 있나?} | agent | gate | pass | tests/test_forecast.py: 3일 경계와 증가 여부 분기 |
| TC-214 | FL-002-disk-need e6 | 흐름 이동을 확인한다: E e6@-->\|아니오\| F[늘지 않음<br/>REQ-044] | agent | gate | pass | Chromium tests/browser_walk.mjs: 분기·화면 이동 응답 주입 |
| TC-215 | FL-002-disk-need e7 | 흐름 이동을 확인한다: E e7@-->\|예\| G[90% 도달 예상일<br/>REQ-043] | agent | gate | pass | Chromium tests/browser_walk.mjs: 분기·화면 이동 응답 주입 |
| TC-216 | FL-002-disk-need e8 | 흐름 이동을 확인한다: D e8@--> H[무엇이 쓰나 내역<br/>작업공간·봇·대화 기록<br/>/tmp·시스템<br/>REQ-026] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 판단 보류와 디스크 분류 함께 표시 |
| TC-217 | FL-002-disk-need e9 | 흐름 이동을 확인한다: F e9@--> H | agent | gate | pass | Chromium tests/browser_walk.mjs: 분기·화면 이동 응답 주입 |
| TC-218 | FL-002-disk-need e10 | 흐름 이동을 확인한다: G e10@--> H | agent | gate | pass | Chromium tests/browser_walk.mjs: 분기·화면 이동 응답 주입 |
| TC-219 | FL-002-disk-need e11 | 흐름 이동을 확인한다: H e11@--> I[마지막 서버 정리<br/>시각·지운 양<br/>REQ-032·033] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 디스크 분류와 마지막 정리 영역 함께 표시 |
| TC-220 | FL-002-disk-need e12 | 흐름 이동을 확인한다: I e12@--> J{큰 항목이<br/>프로젝트인가?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-221 | FL-002-disk-need e13 | 흐름 이동을 확인한다: J e13@-->\|예\| K[프로젝트 풋프린트로<br/>FL-004] | agent | gate | pass | 개발 서버 9c1a73b, tests/browser_walk.mjs: 주입한 디스크 프로젝트에서 상세로 이동 |
| TC-222 | FL-002-disk-need e14 | 흐름 이동을 확인한다: J e14@-->\|귀속 불명·시스템\| L[크기만 보기<br/>REQ-006] | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-223 | FL-002-disk-need e15 | 흐름 이동을 확인한다: K e15@--> Z([판단 끝]) | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-224 | FL-002-disk-need e16 | 흐름 이동을 확인한다: L e16@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-225 | FL-003-who-uses e1 | 흐름 이동을 확인한다: A([자원 화면 열기]) e1@--> B[기간 고르기<br/>1시간·24시간<br/>7일·14일·90일] | agent | gate | pass | Chromium tests/browser_walk.mjs: 실제 자원 기간 선택 |
| TC-226 | FL-003-who-uses e2 | 흐름 이동을 확인한다: B e2@--> C[호스트 추이 그래프<br/>CPU·메모리·PSI<br/>네트워크<br/>REQ-024·029] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 실제 자원 API 계열을 그래프로 표시 |
| TC-227 | FL-003-who-uses e3 | 흐름 이동을 확인한다: DB[(대시보드 DB)] e3@==> C | agent | gate | pass | tests/test_contracts.py: 임시 DB 값이 실제 HTTP 응답으로 전달됨 |
| TC-228 | FL-003-who-uses e4 | 흐름 이동을 확인한다: C e4@--> D{기간이<br/>14일 넘나?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 및 tests/test_contracts.py 해상도 확인 |
| TC-229 | FL-003-who-uses e5 | 흐름 이동을 확인한다: D e5@-->\|예\| E[1시간 평균·최대로<br/>보이기] | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 및 tests/test_contracts.py 해상도 확인 |
| TC-230 | FL-003-who-uses e6 | 흐름 이동을 확인한다: D e6@-->\|아니오\| F[1분 값 또는<br/>10분 평균으로 보이기] | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 및 tests/test_contracts.py 해상도 확인 |
| TC-231 | FL-003-who-uses e7 | 흐름 이동을 확인한다: E e7@--> G{빠진 구간이<br/>있나?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-232 | FL-003-who-uses e8 | 흐름 이동을 확인한다: F e8@--> G | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-233 | FL-003-who-uses e9 | 흐름 이동을 확인한다: G e9@-->\|있음\| H[빈 구간으로 표시<br/>REQ-027] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 누락 구간 양쪽을 두 선으로 표시 |
| TC-234 | FL-003-who-uses e10 | 흐름 이동을 확인한다: G e10@-->\|없음\| I[작업공간별 순위<br/>CPU·메모리<br/>REQ-021·022] | agent | gate | pass | Chromium tests/browser_walk.mjs: 빈 구간 없는 계열과 순위 응답 주입 |
| TC-235 | FL-003-who-uses e11 | 흐름 이동을 확인한다: H e11@--> I | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-236 | FL-003-who-uses e12 | 흐름 이동을 확인한다: I e12@--> J[봇·작업공간 하나 누르기] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 실제 자원 순위에서 버킷 선택 |
| TC-237 | FL-003-who-uses e13 | 흐름 이동을 확인한다: J e13@--> K[그 작업공간 추이<br/>사라진 작업공간 포함<br/>REQ-009] | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-238 | FL-003-who-uses e14 | 흐름 이동을 확인한다: I e14@--> L[Orca 공통·시스템·<br/>수집기 자신<br/>REQ-031] | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-239 | FL-003-who-uses e15 | 흐름 이동을 확인한다: K e15@--> Z([끝]) | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (실제 임시 서버) |
| TC-240 | FL-003-who-uses e16 | 흐름 이동을 확인한다: L e16@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-241 | FL-004-project-footprint e1 | 흐름 이동을 확인한다: A([프로젝트 화면 열기]) e1@--> B{보기 고르기} | agent | gate | pass | 개발 서버 9c1a73b, tests/browser_walk.mjs: 프로젝트·봇 보기 전환 |
| TC-242 | FL-004-project-footprint e2 | 흐름 이동을 확인한다: B e2@-->\|프로젝트별\| C[프로젝트 목록<br/>풋프린트 크기순<br/>REQ-001·005] | agent | gate | pass | Chromium tests/browser_walk.mjs: 분기·화면 이동 응답 주입 |
| TC-243 | FL-004-project-footprint e3 | 흐름 이동을 확인한다: B e3@-->\|봇별\| D[봇 목록<br/>홈 크기·연결 프로젝트<br/>REQ-002·003·004] | agent | gate | pass | 개발 서버 426d823, tests/browser_walk.mjs: 실제 봇 목록의 홈 크기와 프로젝트 연결 |
| TC-244 | FL-004-project-footprint e4 | 흐름 이동을 확인한다: DB[(대시보드 DB)] e4@==> C | agent | gate | pass | tests/test_contracts.py: 임시 DB 값이 실제 HTTP 응답으로 전달됨 |
| TC-245 | FL-004-project-footprint e5 | 흐름 이동을 확인한다: DB e5@==> D | agent | gate | pass | tests/test_contracts.py: 봇 DB와 실제 HTTP 응답 |
| TC-246 | FL-004-project-footprint e6 | 흐름 이동을 확인한다: C e6@--> E[프로젝트 하나 누르기] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 실제 프로젝트 목록에서 프로젝트 선택 |
| TC-247 | FL-004-project-footprint e7 | 흐름 이동을 확인한다: E e7@--> F[풋프린트 경로 목록<br/>작업공간·repository.git<br/>대화 기록 크기<br/>REQ-005·016] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-248 | FL-004-project-footprint e8 | 흐름 이동을 확인한다: F e8@--> G{보관된 작업공간<br/>펼치기?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-249 | FL-004-project-footprint e9 | 흐름 이동을 확인한다: G e9@-->\|예\| H[보관·history 보이기<br/>REQ-007] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-250 | FL-004-project-footprint e10 | 흐름 이동을 확인한다: G e10@-->\|아니오\| I[경로 하나 누르기] | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 프로젝트의 작업공간 경로 선택 |
| TC-251 | FL-004-project-footprint e11 | 흐름 이동을 확인한다: H e11@--> I | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-252 | FL-004-project-footprint e12 | 흐름 이동을 확인한다: I e12@--> J[폴더 보기로<br/>FL-005] | agent | gate | pass | 개발 서버 9c1a73b, tests/browser_walk.mjs: 프로젝트 경로에서 폴더로 이동 |
| TC-253 | FL-004-project-footprint e13 | 흐름 이동을 확인한다: D e13@--> K[봇 하나 누르기] | agent | gate | pass | 개발 서버 652e443, tests/browser_walk.mjs: 실제 봇을 눌러 홈 폴더 열기 |
| TC-254 | FL-004-project-footprint e14 | 흐름 이동을 확인한다: K e14@--> J | agent | gate | pass | 개발 서버 652e443, tests/browser_walk.mjs: 실제 봇을 눌러 홈 폴더 열기 |
| TC-255 | FL-004-project-footprint e15 | 흐름 이동을 확인한다: C e15@--> L[귀속 불명 그룹<br/>크기만<br/>REQ-006] | agent | gate | pass | Chromium tests/browser_walk.mjs: 귀속 불명 이름·크기만 표시, 응답 주입 |
| TC-256 | FL-004-project-footprint e16 | 흐름 이동을 확인한다: J e16@--> Z([끝]) | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (실제 임시 서버) |
| TC-257 | FL-004-project-footprint e17 | 흐름 이동을 확인한다: L e17@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 귀속 불명 이름·크기만 표시, 응답 주입 |
| TC-258 | FL-005-browse-preview e1 | 흐름 이동을 확인한다: A([폴더 열기]) e1@--> B{열람 루트 안이고<br/>밖을 가리키지 않나?<br/>REQ-015} | agent | gate | pass | tests/test_files.py·test_contracts.py와 실제 임시 서버의 폴더·파일 이동 |
| TC-259 | FL-005-browse-preview e2 | 흐름 이동을 확인한다: B e2@-->\|아니오\| X[열 수 없는 경로] | agent | gate | pass | 개발 서버 ca38bef, tests/browser_walk.mjs: 외부 링크 접근의 404와 화면 안내 |
| TC-260 | FL-005-browse-preview e3 | 흐름 이동을 확인한다: B e3@-->\|예\| C{대화 기록 폴더?<br/>REQ-016} | agent | gate | pass | tests/test_files.py·test_contracts.py와 실제 임시 서버의 폴더·파일 이동 |
| TC-261 | FL-005-browse-preview e4 | 흐름 이동을 확인한다: C e4@-->\|예\| Y[크기만 보이기] | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: Claude 세션 기록을 크기만 표시하고 링크하지 않음 |
| TC-262 | FL-005-browse-preview e5 | 흐름 이동을 확인한다: C e5@-->\|아니오\| D[폴더 목록<br/>이름·크기·최근 변경<br/>제외 목록 숨김<br/>REQ-010·014] | agent | gate | pass | tests/test_files.py·test_contracts.py와 실제 임시 서버의 폴더·파일 이동 |
| TC-263 | FL-005-browse-preview e6 | 흐름 이동을 확인한다: D e6@--> E{무엇을 눌렀나?} | agent | gate | pass | tests/test_files.py·test_contracts.py와 실제 임시 서버의 폴더·파일 이동 |
| TC-264 | FL-005-browse-preview e7 | 흐름 이동을 확인한다: E e7@-->\|폴더\| A | agent | gate | pass | 개발 서버 5b3a52a, tests/browser_walk.mjs: 실제 경로·이미지 미리보기 |
| TC-265 | FL-005-browse-preview e8 | 흐름 이동을 확인한다: E e8@-->\|파일\| F{1MB 이하 텍스트·<br/>이미지인가?} | agent | gate | pass | 개발 서버 ed6e954, tests/browser_walk.mjs: 실제 파일을 눌러 미리보기 형식 판별 |
| TC-266 | FL-005-browse-preview e9 | 흐름 이동을 확인한다: F e9@-->\|텍스트\| G[텍스트 미리보기<br/>REQ-011] | agent | gate | pass | 개발 서버 9c1a73b, tests/browser_walk.mjs: README 텍스트 원문 미리보기 |
| TC-267 | FL-005-browse-preview e10 | 흐름 이동을 확인한다: F e10@-->\|이미지\| H[이미지 미리보기<br/>REQ-012] | agent | gate | pass | 개발 서버 5b3a52a, tests/browser_walk.mjs: 실제 경로·이미지 미리보기 |
| TC-268 | FL-005-browse-preview e11 | 흐름 이동을 확인한다: F e11@-->\|아니오\| I[이름·크기·<br/>변경 시각만<br/>REQ-013] | agent | gate | pass | Chromium tests/browser_walk.mjs: 기간·자원 순위·파일 상태 응답 주입 |
| TC-269 | FL-005-browse-preview e12 | 흐름 이동을 확인한다: G e12@--> Z([끝, 바꾸기·내려받기 없음<br/>REQ-017]) | agent | gate | pass | 개발 서버 652e443, tests/browser_walk.mjs 및 tests/test_contracts.py: 텍스트 읽기 전용과 POST 405 |
| TC-270 | FL-005-browse-preview e13 | 흐름 이동을 확인한다: H e13@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (실제 임시 서버) |
| TC-271 | FL-005-browse-preview e14 | 흐름 이동을 확인한다: I e14@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-272 | FL-005-browse-preview e15 | 흐름 이동을 확인한다: X e15@--> Z | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 열 수 없는 경로의 안내 표시 |
| TC-273 | FL-005-browse-preview e16 | 흐름 이동을 확인한다: Y e16@--> Z | agent | gate | pass | 개발 서버 d9834d3, tests/browser_walk.mjs: 대화 기록을 크기만 표시 |
| TC-274 | FL-006-alert-history e1 | 흐름 이동을 확인한다: A([경고 화면 열기]) e1@--> B[열린 경고<br/>등급·시작·지금 값] | agent | gate | pass | Chromium tests/browser_walk.mjs: 경고 시각·값·오류와 추이 이동 응답 주입 |
| TC-275 | FL-006-alert-history e2 | 흐름 이동을 확인한다: DB[(대시보드 DB)] e2@==> B | agent | gate | pass | tests/test_contracts.py: 임시 DB 값이 실제 HTTP 응답으로 전달됨 |
| TC-276 | FL-006-alert-history e3 | 흐름 이동을 확인한다: B e3@--> C[지난 90일 경고 이력<br/>발생·해소·최고값<br/>REQ-046] | agent | gate | pass | Chromium tests/browser_walk.mjs: 경고 시각·값·오류와 추이 이동 응답 주입 |
| TC-277 | FL-006-alert-history e4 | 흐름 이동을 확인한다: C e4@--> D{이력이 있나?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-278 | FL-006-alert-history e5 | 흐름 이동을 확인한다: D e5@-->\|없음\| E[경고 없음 표시] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-279 | FL-006-alert-history e6 | 흐름 이동을 확인한다: D e6@-->\|있음\| F[경고 하나 누르기<br/>그 구간 추이<br/>FL-003] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-280 | FL-006-alert-history e7 | 흐름 이동을 확인한다: B e7@--> G[실패한 systemd 서비스<br/>목록<br/>REQ-030] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-281 | FL-006-alert-history e8 | 흐름 이동을 확인한다: G e8@--> H{실패 서비스가<br/>있나?} | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-282 | FL-006-alert-history e9 | 흐름 이동을 확인한다: H e9@-->\|없음\| I[없음 표시] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-283 | FL-006-alert-history e10 | 흐름 이동을 확인한다: H e10@-->\|있음\| J[이름·실패 시각만<br/>경고는 열지 않음] | agent | gate | pass | Chromium tests/browser_walk.mjs: 화면 상태와 링크, 응답 주입 |
| TC-284 | FL-006-alert-history e11 | 흐름 이동을 확인한다: E e11@--> Z([끝]) | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-285 | FL-006-alert-history e12 | 흐름 이동을 확인한다: F e12@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-286 | FL-006-alert-history e13 | 흐름 이동을 확인한다: I e13@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-287 | FL-006-alert-history e14 | 흐름 이동을 확인한다: J e14@--> Z | agent | gate | pass | Chromium tests/browser_walk.mjs: 마지막 화면과 해당 이동 확인 (응답 주입) |
| TC-288 | FL-007-collector e1 | 흐름 이동을 확인한다: A1([타이머]) e1@--> A2[호스트 표본 읽기<br/>/proc·PSI·statvfs<br/>네트워크<br/>REQ-020·029] | agent | gate | pass | 개발 서버 ff0236a, 1분 예약 실행에서 호스트·PSI·네트워크 표본 확인 |
| TC-289 | FL-007-collector e2 | 흐름 이동을 확인한다: A2 e2@--> A3[프로세스 cwd로<br/>작업공간 귀속<br/>environ 안 읽음<br/>REQ-021·022·023] | agent | gate | pass | 개발 서버 ff0236a, 실제 수집 표본과 tests/test_usage.py: cwd 귀속, environ 미접근 |
| TC-290 | FL-007-collector e3 | 흐름 이동을 확인한다: A3 e3@--> A4[경고 규칙 평가<br/>REQ-040·041·042] | agent | gate | pass | tests/alert_schedule_run.py: 임시 DB의 시험 표본, 강제하지 않은 다음 1분 예약에서 경고와 DB 기록 |
| TC-291 | FL-007-collector e4 | 흐름 이동을 확인한다: B1([타이머]) e4@--> B2[Orca 목록 갱신<br/>5분, REQ-008] | agent | gate | pass | 개발 서버 ff0236a, tests/catalog_schedule_run.py: 임시 Orca 목록 5분 간격 두 번 |
| TC-292 | FL-007-collector e5 | 흐름 이동을 확인한다: B2 e5@--> B3[실패 서비스·<br/>정리 기록 읽기<br/>5분, REQ-030·032] | agent | gate | pass | 개발 서버 ff0236a, 자연 실행된 catalog·units·cleanup 작업의 같은 5분 슬롯 확인 |
| TC-293 | FL-007-collector e6 | 흐름 이동을 확인한다: B1 e6@--> B4[폴더 크기 측정<br/>30분, 낮은 I/O<br/>REQ-025] | agent | gate | pass | 후보 f872cb4 자연 예약 크기 작업, tests/size_priority_run.py: nice 19·idle I/O |
| TC-294 | FL-007-collector e7 | 흐름 이동을 확인한다: C1([타이머]) e7@--> C2[1시간 평균·최대<br/>집계, REQ-024] | agent | gate | pass | 개발 서버 ff0236a, 21:05 UTC 자연 예약 시간 집계, 원본 30개의 평균·최대와 일치 |
| TC-295 | FL-007-collector e8 | 흐름 이동을 확인한다: C2 e8@--> C3[소진 예상일<br/>다시 계산<br/>REQ-043] | agent | gate | pass | 개발 서버 ff0236a, 21:05 UTC 시간 집계 뒤 디스크 예상 작업 자연 실행 |
| TC-296 | FL-007-collector e9 | 흐름 이동을 확인한다: C1 e9@--> C4[보관 기간 지난<br/>표본 지우기<br/>1일, REQ-024] | agent | gate | not run | 강제 검사: tests/test_schedule.py의 예약 시각 모의 통과; 실제 예약 시각의 무강제 실행 확인 필요 |
| TC-297 | FL-007-collector e10 | 흐름 이동을 확인한다: A2 e10@==> DB | agent | gate | pass | 개발 서버 ff0236a, 임시 DB에 실제 호스트 수집 표본 저장 |
| TC-298 | FL-007-collector e11 | 흐름 이동을 확인한다: A3 e11@==> DB | agent | gate | pass | 개발 서버 ff0236a, 임시 DB에 실제 작업공간별 자원 표본 저장 |
| TC-299 | FL-007-collector e12 | 흐름 이동을 확인한다: A4 e12@==> DB | agent | gate | pass | tests/alert_schedule_run.py: 임시 DB의 시험 표본, 강제하지 않은 다음 1분 예약에서 경고와 DB 기록 |
| TC-300 | FL-007-collector e13 | 흐름 이동을 확인한다: B2 e13@==> DB | agent | gate | pass | 개발 서버 ff0236a, tests/catalog_schedule_run.py: 임시 목록의 카탈로그 DB 반영 |
| TC-301 | FL-007-collector e14 | 흐름 이동을 확인한다: B3 e14@==> DB | agent | gate | pass | 개발 서버 ff0236a, 자연 실행에서 실패 서비스·정리 기록의 임시 DB 반영 |
| TC-302 | FL-007-collector e15 | 흐름 이동을 확인한다: B4 e15@==> DB | agent | gate | pass | 개발 서버 ff0236a, 실제 30분 예약 측정의 /tmp partial과 폴더 상태가 임시 DB에 저장 |
| TC-303 | FL-007-collector e16 | 흐름 이동을 확인한다: DB e16@==> C2 | agent | gate | pass | 개발 서버 ff0236a, 자연 예약 작업에서 임시 DB의 원본 표본으로 시간 집계 |
| TC-304 | FL-007-collector e17 | 흐름 이동을 확인한다: C2 e17@==> DB | agent | gate | pass | 개발 서버 ff0236a, 자연 예약 시간 집계의 평균·최대가 임시 DB에 저장 |
| TC-305 | FL-007-collector e18 | 흐름 이동을 확인한다: C3 e18@==> DB | agent | gate | pass | 개발 서버 ff0236a, 자연 예약 디스크 예상 결과가 임시 DB에 저장 |
| TC-306 | FL-007-collector e19 | 흐름 이동을 확인한다: C4 e19@==>\|delete\| DB | agent | gate | not run | 강제 검사: tests/test_schedule.py의 예약 시각 모의 통과; 실제 예약 시각의 무강제 실행 확인 필요 |
| TC-307 | FL-007-collector e20 | 흐름 이동을 확인한다: A2 e20@-->\|읽기 실패\| A5([빈 구간으로 남김<br/>REQ-027]) | agent | gate | not run | 강제 검사: tests/test_host.py의 읽기 실패 주입 통과; 자연 수집 중 실제 실패 확인 필요 |
| TC-308 | BUG-001 로컬 화면 상태 파서 (FL-001·FL-002·FL-003·FL-004·FL-005·FL-006·FL-007) | Given 08 화면 정의 10개, Then NEXUS 화면 상태 파서가 각각 상태 패널을 만든다 | agent | gate | pass | 로컬 NEXUS drawer 541adaf: 10개 문서 파싱, tests/test_screen_states.py 형식 회귀 |
| TC-309 | BUG-001 실제 NEXUS 화면 상태 그림 (FL-001·FL-002·FL-003·FL-004·FL-005·FL-006·FL-007) | Given 수정안이 기본 브랜치에 반영됨, Then NEXUS에서 08 화면 그림 10개가 보인다 | agent | gate | not run | 병합 전 실제 NEXUS는 이전 기본 브랜치만 표시; 승인 후 확인 필요 |
| TC-310 | BUG-025 검토된 배포 파일 추출 (SPEC-032·SPEC-040) | Given 수정되지 않은 최종 커밋과 추적하지 않는 파일, Then 추적 파일만 내보내고 변경된 작업 트리는 거절한다 | contract | gate | pass | tests/test_deploy.py: 임시 Git 저장소에서 검토 파일 추출과 거절 확인 |
| TC-311 | BUG-024·BUG-027 root 설치 실패와 복구 (SPEC-032·SPEC-040) | Given 방화벽 시작 실패 또는 설치 도중 오류, Then 대시보드가 시작되지 않고 이번 설치 흔적이 정리되며 기존 데이터는 보존된다 | device | gate | not run | root 설치·방화벽 변경 금지로 실행하지 않음; 승인 후 격리 환경 필요 |
| TC-312 | 첫 기기 제한과 세 기기 확대 (SPEC-040·FL-001) | Given 첫 기기 검증 승인 후 설치, Then 첫 기기만 연결되고 검증·확대 승인 후 세 기기가 연결된다 | device | gate | not run | 스크립트 정적 검사만 수행; root 설치와 실제 기기 연결·확대는 승인 전 미실행 |

## 기기·접근 조합

| 경우 | 기기·폭 | 접근 경로 | 상태 |
| --- | --- | --- | --- |
| 휴대폰 개발 확인 | Chromium 393px | 127.0.0.1 임시 포트 | not run: 전체 이동 미실행 |
| 노트북 개발 확인 | Chromium 1366px | 127.0.0.1 임시 포트 | not run: 전체 이동 미실행 |
| 허용 기기 3대 | 실제 기기 | Tailscale | not run: 설치·배포 전 |
| 비허용 기기 및 공인 주소 | 실제 네트워크 | Tailscale 외·eth0 | not run: 설치·배포 전 |

로그인과 화면별 권한은 없으므로 계정 조합은 해당 없다. 정해진 Host 외 요청과 GET·HEAD 외 요청은 개발 서버에서 검사하고, 실제 방화벽은 승인된 배포 뒤 별도로 검사한다.

## 독립 검토 회귀 검사

| ID | 대상 | 검증 내용 | 종류 | 분류 | 결과 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-313 | BUG-025 | 악성 Git 설정과 Python 모듈을 넣고 커밋 blob만 추출하며 tar 변조·링크·경로 이탈을 거절한다 | unit | gate | pass | tests/test_deploy.py |
| TC-314 | BUG-055, SPEC-030·031 | 외부 파일 하드 링크의 목록·텍스트·이미지 요청을 막는다 | api | gate | pass | tests/test_contracts.py·test_files.py |
| TC-315 | BUG-056, SPEC-030·031 | 개인 키·환경 파일 등과 대소문자 변형을 숨긴다 | api | gate | pass | tests/test_contracts.py·test_files.py |
| TC-316 | BUG-057 | 세 주소와 첫 기기 제한 외의 연결을 거절한다 | unit | gate | pass | tests/test_server.py·test_settings.py |
| TC-317 | BUG-058 | 종료 신호가 실패 복구 trap으로 이어진다 | unit | gate | pass | tests/test_deploy.py, 격리 셸 |
| TC-318 | BUG-059 | 복구 스크립트가 코드·설정을 보관 경로로 옮긴다 | unit | gate | pass | tests/test_deploy.py 정적 확인, root 실행은 TC-311 미실행 |
| TC-319 | BUG-060 | 느린 요청으로 연결 상한에 도달해도 시간 초과 후 회복한다 | api | gate | pass | tests/test_server.py, 임시 loopback 서버 |

## 앱 모드 변경 (2026-11-28 위임 승인)

| ID | 대상 | 검증 | 실행 | 게이트 | 상태 | 실행 증거 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-320 | REQ-071, SPEC-032·040·041·042 | 자산이 허용 Host·기기에서 열리고 다른 Host·메서드·기기는 거절된다 | api | gate | not run | tests/test_app_mode.py는 Host·메서드만 확인, 자산별 출발지 통합 확인 미실행 |
| TC-321 | REQ-060·071, SCR-001~010 | 393px·1366px 화면과 기기 안전 영역이 가려지지 않는다 | agent / device | gate | not run | Chromium 393px·1366px 상태 화면만 확인, 실제 안전 영역과 나머지 화면 미확인 |
| TC-322 | SPEC-040, 업그레이드 | 실패·신호·해시 불일치 때 이전 버전으로 복구하고 DB·방화벽을 보존한다 | device | gate | not run | tests/test_upgrade_simulated.py의 가짜 루트·모의 systemctl 성공, 실제 systemd 무강제 시험 아님 |
| TC-323 | REQ-061·071, FL-001 | 실제 iPhone과 Windows에서 아이콘으로 열어 앱 창과 안전 영역을 확인한다 | device | gate | not run | 실제 기기 미확인 |


## PR #8 회귀 검사

| ID | 대상 | 검증 | 실행 | 게이트 | 상태 | 실행 증거 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-324 | BUG-061, SPEC-030·031 | 비밀 파일·폴더 백업과 복사본은 목록·미리보기에서 숨기고 일반 이름은 보인다 | api | gate | pass | tests/test_app_mode.py·tests/test_contracts.py |
| TC-325 | BUG-062, 업그레이드 | 코드와 unit 백업을 분리하고 실패 시 복구한다 | contract | gate | pass | tests/test_upgrade_simulated.py, 가짜 루트 |
| TC-326 | BUG-063, 업그레이드 | 지연 시작을 기다리고 실패 시 이유와 복구를 확인한다 | contract | gate | pass | tests/test_upgrade_simulated.py, 가짜 루트 |
