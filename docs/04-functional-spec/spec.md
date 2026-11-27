# 서울 서버 대시보드: 기능 명세 (04)

상태: **04단계 확정**(2026-11-27, 5절 기록). 입력: `docs/02-prd/requirements.md`(02 확정), `docs/03-user-flow/`(03 확정, FL-001~007), `docs/01-domain/domain.md`(TERM, 5절 경고 기준).

## 0. 공통 약속

| 항목 | 정한 것 | 근거 |
| --- | --- | --- |
| 화면 갱신 | 열려 있는 화면은 30초마다 자기 데이터를 다시 읽습니다. 화면이 백그라운드(브라우저 탭 숨김)면 멈추고, 돌아오면 바로 한 번 읽습니다 | 1분 표본보다 자주 읽을 필요 없음, 휴대폰 배터리 |
| 시각 | 저장은 UTC(유닉스 초), 화면은 KST `MM-DD HH:mm`. 24시간 안이면 "n분 전"을 같이 보입니다 | REQ-066 |
| 크기 단위 | 1024 기준, 소수 한 자리: `B`, `KB`, `MB`, `GB`. 화면 안에서 같은 표는 같은 단위 기준 | |
| 경로 표시 | 홈은 `~`로 줄여 보입니다(`/home/orca` 대신). 서버의 다른 사용자 경로는 다루지 않습니다 | REQ-070 |
| 설정 파일 | `config/dashboard.toml`(저장소) → 서버 `~/.config/seoul-dashboard/config.toml`. 봇→프로젝트 표, 경고 규칙, 제외 목록, 미리보기 상한, 허용 Host 이름. 화면에서 바꾸지 않고 PR로만 바꿉니다 | domain.md 1절 관리자, REQ-003 |
| 읽기 전용 | 모든 HTTP 요청은 GET·HEAD만 받습니다 | REQ-017 |
| AI 호출 | 없습니다. 이 제품은 AI 모델을 부르지 않으므로 AI call entry가 없습니다 | |

## 1. 기능 명세

### 1.1 상태 판정·경고 (CTX-004)

| ID | Behaviour | From | Preconditions | Main behaviour | Exceptions | Acceptance criteria | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | 상태 요약 | REQ-045, REQ-067, FL-001 | 대시보드가 떠 있음 | 열린 경고 중 가장 높은 등급으로 한 줄 판정("괜찮음"/"주의"/"위험")과 그 이유(열린 경고 이름 최대 3개 + "외 n개")를 돌려줍니다 | 마지막 호스트 표본이 3분보다 오래됨 → 판정 "확인 불가", 이유 "수집기가 n분 동안 기록하지 않음"(REQ-067). DB에 표본이 하나도 없음(설치 직후) → "확인 불가", 이유 "첫 표본을 기다리는 중" | Given 위험 경고 1개·주의 경고 2개가 열려 있을 때, When 요약을 열면, Then "위험"과 세 경고 이름이 보인다. Given 마지막 표본이 4분 전일 때, Then "확인 불가"와 "4분 전 값"이 보이고 "괜찮음"은 보이지 않는다 | active |
| SPEC-002 | 현재값 카드 | REQ-020, REQ-066, FL-001 | 표본 1개 이상 | CPU 사용률(%)·steal, 가용 메모리(GB, %), 디스크 `/` 사용률·여유(GB), 부하 평균(1·5·15분, 6코어 기준 표시), PSI cpu·memory·io avg60, 각 값의 측정 시각을 돌려줍니다. 카드마다 그 지표의 경고 등급을 같이 줍니다 | 지표 하나를 읽지 못한 표본 → 그 카드만 "값 없음", 나머지는 보임 | Given 디스크 37%·주의 기준 80%일 때, Then 디스크 카드는 "37%, 여유 57GB, 괜찮음" | active |
| SPEC-003 | 경고 열기 | REQ-040, FL-007 | 경고 규칙이 설정 파일에 있음 | 새 호스트 표본마다 규칙별로 "지속 시간 창 안의 모든 표본이 기준 이상"이면 그 등급의 경고를 엽니다. 주의가 열린 상태에서 위험 기준까지 넘으면 같은 경고의 등급을 위험으로 올립니다(새 경고를 만들지 않음). 평균 기준 규칙(CPU 15분 평균)은 창의 평균으로 판단합니다 | 창 안에 빈 구간이 있으면 그 창은 판단하지 않습니다(빈 구간을 0이나 기준 미만으로 치지 않음). 규칙 설정이 잘못됨(기준 없음·숫자 아님) → 그 규칙만 건너뛰고 수집기 상태에 `rule_invalid`를 남깁니다 | Given 디스크 81%가 10분 이어질 때, Then 디스크 주의 경고가 1개 열린다. Given 같은 상태가 20분 더 이어질 때, Then 경고는 여전히 1개다. Given 주의가 열린 뒤 91%가 10분 이어질 때, Then 같은 경고가 위험이 된다 | active |
| SPEC-004 | 경고 해소 | REQ-041, FL-007 | 열린 경고 있음 | 지표가 "주의 기준 − 5%p"보다 낮은 값으로 10분 이어지면 해소 시각을 적고 닫습니다. 위험에서 주의 기준 미만으로 바로 내려와도 같은 조건으로 닫습니다(위험→주의로 내리지 않음) | 해소 조건 중간에 다시 기준을 넘음 → 10분을 처음부터 다시 셉니다. %가 아닌 지표(PSI 등)는 "주의 기준 × 0.8"을 해소 기준으로 씁니다 | Given 디스크 주의가 열려 있고 74%가 10분 이어질 때, Then 경고가 닫히고 해소 시각이 남는다. Given 76%가 이어질 때, Then 닫히지 않는다 | active |
| SPEC-005 | OOM 즉시 위험 | REQ-042, FL-007 | 직전 표본의 OOM kill 횟수를 앎 | `/proc/vmstat`의 `oom_kill`이 직전 표본보다 늘면 지속 시간 없이 메모리 위험 경고를 엽니다. 이 경고는 마지막 증가 뒤 30분 동안 더 늘지 않으면 닫습니다 | 서버 재부팅으로 횟수가 줄어듦 → 경고 없이 새 기준으로 삼습니다 | Given oom_kill이 0→1이 될 때, Then 같은 분에 "메모리 위험: 강제 종료 1회"가 열린다 | active |
| SPEC-006 | 경고 목록·이력 | REQ-046, FL-006, FL-001 | | 열린 경고(규칙, 등급, 시작 시각, 지금 값, 기준)와 지난 90일 닫힌 경고(규칙, 최고 등급, 발생·해소 시각, 최고값)를 최근 것부터 돌려줍니다 | 이력 없음 → 빈 목록과 "지난 90일 경고 없음". 90일이 지난 경고는 지웁니다 | Given 경고 3개가 열렸다 닫혔을 때, Then 이력에 3줄이 최근 순으로 보인다 | active |
| SPEC-007 | 디스크 소진 예상일 | REQ-043, REQ-044, FL-002 | 시간 단위 집계가 있음 | 1시간마다 지난 7일 `/` 사용 바이트의 1시간 평균에 최소제곱 직선을 맞춰 하루 증가량을 구하고, 증가량이 양수면 90% 도달 예상일을 계산합니다. 소진 예상 경고 규칙(30일 이내 주의, 7일 이내 위험)을 이 값으로 평가합니다 | 기록이 3일 미만 → "판단 보류(기록 n일)". 증가량 ≤ 0 → "늘지 않음". 이미 90% 이상 → "이미 90% 넘음"과 위험 | Given 지난 7일 하루 1GB씩 늘고 사용 19GB/90GB일 때, Then 예상일은 약 62일 뒤다. Given 기록이 2일일 때, Then "판단 보류(기록 2일)" | active |
| SPEC-008 | 디스크 내역 | REQ-026, REQ-020, FL-002 | 폴더 크기 측정값 있음 | `/` 사용 바이트를 작업공간(두 위치, 보관 포함), 봇 홈, 대화 기록(`~/.claude/projects`, `~/.codex/sessions`), Orca 설정(`~/.config/orca`), `/tmp`, 귀속 불명(`item202-standalone` 등), 그 밖의 시스템(= `/` 사용 − 앞의 합)으로 나눠 크기·비율·측정 시각과 함께 돌려줍니다. 분류마다 큰 항목 5개를 같이 줍니다(`/tmp`는 이름 없이 크기만) | 측정 전인 분류 → "측정 전", "그 밖의 시스템"은 계산하지 않음. 측정 시각이 서로 달라 합이 사용량보다 큼 → "그 밖의 시스템"을 0으로 두고 "측정 시각이 달라 합이 맞지 않음" 표시 | Given `/tmp` 7.6G·작업공간 15.6G·사용 33G일 때, Then `/tmp`가 약 23%로 보인다 | active |

### 1.2 자원 수집 (CTX-003)

| ID | Behaviour | From | Preconditions | Main behaviour | Exceptions | Acceptance criteria | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-010 | 호스트 표본 수집 | REQ-020, REQ-029, REQ-027, FL-007 | 수집기 실행 중 | 매분 0초 근처에 `/proc/stat`(CPU 시간 차이로 user·system·iowait·steal %), `/proc/meminfo`(MemAvailable, MemTotal), `/proc/pressure/{cpu,memory,io}`(some·full avg10·avg60·avg300), `/proc/loadavg`, `statvfs("/")`(사용·여유·inode), `/proc/vmstat`(oom_kill), `/proc/net/dev`(eth0·tailscale0 송수신 바이트 누계)를 읽어 한 줄로 씁니다 | 읽기 실패한 지표는 NULL로 남깁니다(0 아님). 수집기가 멈췄다 돌아옴 → 빠진 분은 행이 없고, 화면은 빈 구간으로 그립니다. 네트워크 누계가 줄어듦(재부팅·인터페이스 재생성) → 그 분의 속도는 NULL | Given 수집기가 5분 멈췄을 때, Then 그 5분은 행이 없고 그래프에서 끊겨 보인다 | active |
| SPEC-011 | 프로세스 귀속 | REQ-021, REQ-022, REQ-023, FL-007 | 작업공간 경로표가 있음 | 매분 orca 사용자 프로세스마다 `/proc/<pid>/stat`(utime+stime, ppid), `/proc/<pid>/status`(VmRSS), `/proc/<pid>/cwd`(readlink)를 읽고, cwd를 포함하는 가장 긴 작업공간 경로의 버킷에 CPU 시간 차이와 RSS를 더합니다. 맞는 경로가 없으면 ppid를 따라 올라가며(최대 32단계) 다시 찾고, 끝까지 없으면 이름이 `orcad`·`orca-*`인 조상이 있으면 "Orca 공통", 아니면 "시스템"에 더합니다. 수집기 자신은 "수집기" 버킷입니다 | `/proc/<pid>/environ`은 열지 않습니다(코드 검사로 확인, 12단계). 프로세스가 읽는 사이 끝남 → 건너뜀. cwd를 읽을 권한 없음(다른 사용자) → "시스템". 경로표가 아직 없음(첫 5분) → 모두 "Orca 공통"/"시스템" | Given cwd가 `~/.orca/bots/bot-3`인 claude 프로세스, Then 그 CPU·RSS는 봇 실장님 버킷에 들어간다. Given cwd가 `/`인 `orca-provider-e`의 자식이 `~/orca/workspaces/orca-seoul-dashboard/ddd`에 있을 때, Then 자식은 `ddd`, 부모는 "Orca 공통" | active |
| SPEC-012 | 보관·집계·삭제 | REQ-024, REQ-064, FL-007 | | 매시 5분에 직전 1시간의 원본으로 지표별 평균·최대 행을 만듭니다(호스트, 네트워크, 버킷별). 매일 04:30 KST에 14일 지난 원본과 90일 지난 집계·경고·폴더 크기 기록을 지웁니다 | 집계가 이미 있는 시간 → 덮어쓰지 않고 건너뜀(다시 실행해도 결과 하나). 1시간에 원본이 30개 미만 → 집계는 만들되 표본 수를 같이 남김 | Given 15일 전 원본이 있을 때, When 삭제가 돌면, Then 원본은 없고 그 시간의 집계는 남는다 | active |
| SPEC-013 | 추이 조회 | REQ-024, REQ-027, REQ-029, FL-003 | | 기간 `1h`, `24h`, `7d`, `14d`, `90d` 중 하나와 지표 그룹(cpu, memory, disk, psi, load, network)으로 시계열을 돌려줍니다. 1h·24h는 1분 값, 7d·14d는 원본을 10분 평균으로 줄여서, 90d는 1시간 집계(평균과 최대)로 줍니다. 한 계열의 점은 90d에서 최대 2,160개, 나머지 기간에서 최대 2,016개입니다 | 기간 밖 값·알 수 없는 지표 그룹 → 입력 오류. 기간 일부만 기록이 있음 → 있는 구간만, 시작 시각에 "기록 시작 MM-DD" 표시. 빈 구간은 `null` 점 | Given 기간 7d, Then CPU 계열 점은 1,008개 이하이고 수집기가 멈춘 구간은 null이다 | active |
| SPEC-014 | 작업공간별 자원 순위 | REQ-021, REQ-031, REQ-009, FL-003 | 버킷 표본 있음 | 기간(1h, 24h, 7d)의 버킷별 평균 CPU(vCPU 1개 = 100%)와 평균·최대 RSS를 높은 순으로 돌려줍니다. 버킷마다 종류(작업공간/봇 홈/Orca 공통/시스템/수집기), 이름, 프로젝트 이름, 사라진 작업공간이면 사라진 시각을 같이 줍니다. 버킷 하나의 추이도 돌려줍니다 | RSS 합이 호스트 사용 메모리보다 클 수 있음 → 응답에 `rssNote`를 늘 넣어 화면이 밝힙니다. 없는 버킷 → 대상 없음 | Given 지난 1시간 봇 실장님이 CPU 40%로 가장 높을 때, Then 1위에 실장님이 보인다 | active |
| SPEC-015 | 폴더 크기 측정 | REQ-025, FL-007 | 작업공간 경로표가 있음 | 30분마다 측정 목록(작업공간 경로 전부, `repository.git`, 봇 홈, `~/.claude/projects/<경로>`별, `~/.codex/sessions`, `~/.config/orca`, `/tmp`, `item202-standalone`·`item202-history` 하위)을 크기가 큰 순으로 하나씩, `ionice -c3`·`nice 19` 아래에서 `lstat`로 걸어 바이트 합, 파일 수, 가장 최근 변경 시각을 씁니다. 심볼릭 링크는 따라가지 않고, 다른 파일 시스템으로 넘어가지 않습니다 | 한 폴더 측정이 10분을 넘음 → 멈추고 `timeout`으로 남기며 이전 값을 유지. 권한 없음 → 읽을 수 있는 부분만 더하고 `partial`. 폴더가 사라짐 → `gone`. 직전 측정이 아직 도는 중 → 이번 회차를 건너뜀(동시에 하나만) | Given `/tmp`를 측정할 때 다른 사용자 파일이 있으면, Then 읽을 수 있는 부분 합과 `partial`이 남는다 | active |
| SPEC-016 | 지난 기록 채우기 | REQ-028 | sysstat 기록(`/var/log/sysstat/sa*`) 있음, DB가 비어 있음 | 처음 실행 때 한 번 `sadf -d`로 지난 7일 CPU·메모리 10분 표본을 원본 표에 `source=sysstat`로 넣습니다 | sysstat 없음·읽기 실패 → 건너뛰고 기록 시작을 첫 수집 시각으로 둠 | Given sa20~sa27이 있을 때, Then 7d 그래프가 첫날부터 10분 간격으로 보인다 | active |
| SPEC-017 | 실패한 서비스 목록 | REQ-030, FL-006 | | 5분마다 `systemctl --failed --plain --no-legend`와 `systemctl --user --failed …`를 읽어 실패한 서비스(범위, 이름, 실패 시각)를 갱신합니다. 경고는 열지 않습니다 | systemctl 실패 → 이전 목록 유지, 확인 시각을 갱신하지 않아 화면이 "n분 전 확인"을 보임 | Given 실패 서비스 1개, Then 경고 화면에 이름과 실패 시각이 보이고 상태 판정은 바뀌지 않는다 | active |
| SPEC-018 | 서버 정리 기록 | REQ-032, REQ-033, FL-002 | | 5분마다 `~/.local/state/seoul-cleanup/runs.jsonl`을 줄 단위로 읽어 `apply: true`인 마지막 줄의 `at`, `freed_bytes`, `categories`(종류별 개수·바이트), `worktrees_removed` 개수와, 마지막 시험 실행(`apply: false`) 시각·`planned_bytes`를 돌려줍니다. 다음 예정 시각은 "이틀마다 04:00 KST"로 화면 글에만 씁니다 | 파일 없음 또는 `apply: true` 줄 없음 → "아직 실제 정리 없음". JSON이 아니거나 필드가 빠진 줄 → 건너뜀. `at`은 `+0000`과 `+00:00` 두 오프셋 형태를 다 읽음. `worktrees_removed`의 이름 목록은 화면에 개수만 보이고 이름은 보이지 않음(경로가 섞일 수 있음) | Given 파일에 시험 실행 1줄만 있을 때, Then "아직 실제 정리 없음"과 "시험 실행 MM-DD HH:mm, 지울 예정 1.1GB"가 보인다 | active |
| SPEC-019 | 수집기 상태 | REQ-031, REQ-063, REQ-067 | | 수집 작업(호스트, 귀속, 카탈로그, 폴더 크기, 서비스, 정리 기록, 집계, 삭제)마다 마지막 시작·성공 시각, 마지막 오류 코드, 걸린 시간을 남기고, 수집기 버킷의 1시간 평균 CPU와 RSS를 돌려줍니다 | 오류 코드는 정해진 목록만(예: `proc_read_failed`, `orca_cli_failed`, `timeout`, `rule_invalid`); 예외 메시지 원문은 남기지 않음 | Given Orca CLI가 실패했을 때, Then 카탈로그 작업에 `orca_cli_failed`와 마지막 성공 시각이 보인다 | active |

### 1.3 작업공간 카탈로그 (CTX-001)

| ID | Behaviour | From | Preconditions | Main behaviour | Exceptions | Acceptance criteria | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-020 | 카탈로그 갱신 | REQ-001, REQ-002, REQ-008, FL-007 | Orca CLI 사용 가능 | 5분마다 `orca repo list --json`, `orca worktree list --json`, `orca bot list --json`을 읽어 프로젝트·작업공간·봇을 갱신합니다. 새 ID는 첫 발견 시각을, 목록에서 빠진 ID는 사라진 시각을 남기고 지우지 않습니다. bare `repository.git`는 작업공간이 아니라 프로젝트의 저장소 경로로 둡니다. 봇 홈은 `~/.orca/bots/<slug>`(folder 작업공간)입니다 | Orca CLI 실패·시간 초과(30초) → 이전 카탈로그 유지, 수집기 상태에 `orca_cli_failed`, 화면에 "목록 n분 전 기준". 경로가 같은 두 작업공간 → 먼저 본 것을 쓰고 `duplicate_path` 기록 | Given marong2에 작업공간 3개와 bare 저장소가 있을 때, Then marong2 아래 작업공간 3개가 보인다. Given 작업공간이 목록에서 빠질 때, Then 5분 안에 "사라짐"으로 바뀌고 지난 자원 기록은 남는다 | active |
| SPEC-021 | 프로젝트 목록·풋프린트 | REQ-001, REQ-005, REQ-006, REQ-007, REQ-016, FL-004, FL-002 | 카탈로그 있음 | 프로젝트마다 풋프린트 크기 합(작업공간 폴더 + `repository.git` + 그 작업공간 경로의 `~/.claude/projects/<경로>` 폴더), 작업공간 수, 가장 최근 변경을 크기순으로 돌려줍니다. 프로젝트 하나를 열면 경로마다 종류·크기·최근 변경·측정 시각을 줍니다. 보관된 작업공간과 `item202-history`는 `archived` 표시로 따로 줍니다. 귀속 불명 그룹(`item202-standalone`, `~/.codex/sessions`, chat-scratch, 매칭 안 된 `~/.claude/projects/*`)은 마지막에 크기만 줍니다 | 경로 하나가 두 프로젝트에 맞음 → 더 긴 경로의 프로젝트 하나에만 넣음. 측정 안 된 경로 → 크기 "측정 전". 측정 실패 → 마지막 값과 `partial`/`timeout` | Given siljang.ai 작업공간 경로의 Claude 세션 폴더가 있을 때, Then siljang.ai 풋프린트에 그 크기가 더해지고 경로가 목록에 있다 | active |
| SPEC-022 | 봇 목록·연결 | REQ-002, REQ-003, REQ-004, FL-004 | 카탈로그 있음 | 봇마다 이름, 홈 경로, 홈 크기, 최근 변경, 설정 파일 봇→프로젝트 표의 연결 프로젝트(없으면 "연결 안 됨"), 지난 1시간 평균 CPU·RSS를 돌려줍니다. 연결된 봇은 그 프로젝트 풋프린트 화면에 "이 프로젝트를 맡은 봇"으로도 나오지만, 봇 홈 크기는 풋프린트 합에 넣지 않습니다(봇이 여러 프로젝트를 맡을 수 있음) | 표에 있지만 카탈로그에 없는 봇·프로젝트 → 설정 경고 `mapping_unknown`을 수집기 상태에 남기고 그 줄은 무시 | Given 표에 마롱이→marong2가 있을 때, Then 마롱이 줄에 marong2가 보이고, 표에 없는 외주가는 "연결 안 됨" | active |

### 1.4 파일 열람 (CTX-002)

| ID | Behaviour | From | Preconditions | Main behaviour | Exceptions | Acceptance criteria | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-030 | 폴더 목록 | REQ-010, REQ-014, REQ-015, REQ-016, FL-005 | 열람 루트 = 작업공간 하나 또는 봇 홈 하나(ID로 지정) | 루트 ID와 루트 안 상대 경로로 폴더의 항목(이름, 종류, 크기, 최근 변경)을 폴더 먼저·이름순으로 돌려줍니다. 하위 폴더 크기는 SPEC-015의 측정값(측정 시각과 함께)이고, 없으면 "측정 전"입니다. 제외 목록에 맞는 항목은 빼고, 뺀 개수도 알리지 않습니다 | 상대 경로 정규화 뒤 루트 밖, `..` 포함, NUL 포함, 4,096바이트 초과 → 입력 오류. 실제 경로(`realpath`)가 루트 밖(심볼릭 링크) → "열 수 없는 경로". 경로가 제외 목록에 맞음·없음 → 둘 다 같은 "열 수 없는 경로"(있는지 알리지 않음). 대화 기록 폴더(`~/.claude/projects`, `~/.codex/sessions`)는 루트가 될 수 없음. 항목이 2,000개 초과 → 앞 2,000개와 `truncated: true` | Given 루트 안 `.env` 파일, Then 목록에 없다. Given `../../.ssh`, Then 입력 오류. Given 루트 밖을 가리키는 링크 `docs`, Then 목록에는 링크로 보이고 열면 "열 수 없는 경로" | active |
| SPEC-031 | 파일 미리보기 | REQ-011, REQ-012, REQ-013, REQ-015, REQ-017, REQ-070, FL-005 | | 파일이 1MB(1,048,576바이트) 이하이고 UTF-8로 읽히며 NUL이 없으면 텍스트로, 확장자와 내용 첫 바이트가 png·jpeg·gif·webp·svg이면 이미지로 돌려줍니다. 텍스트는 줄 번호와 함께 보이고 Markdown도 원문 그대로 보입니다(HTML로 그리지 않음). 이미지는 `<img>`로만 보입니다(SVG 안 스크립트가 돌지 않게). 응답은 `Content-Disposition: inline`이고 다운로드 버튼은 없습니다 | 1MB 초과·바이너리·UTF-8 아님 → 내용 없이 이름·크기·최근 변경과 이유(`too_large`, `binary`). 제외 목록·루트 밖·없음 → "열 수 없는 경로". 읽는 사이 파일이 바뀜 → 읽은 내용 그대로, 응답의 변경 시각은 읽기 시작 때 값 | Given 2MB 로그, Then "1MB가 넘어 내용을 보이지 않음"과 크기가 보인다. Given `token.json`, Then "열 수 없는 경로" | active |
| SPEC-032 | 읽기 전용 요청만 | REQ-017, REQ-065 | | GET·HEAD만 받고 나머지 메서드는 405와 `Allow: GET, HEAD`로 거절합니다. 대시보드 프로세스는 systemd에서 `ProtectSystem=strict`, `ProtectHome=read-only`, `ReadWritePaths=~/.local/state/seoul-dashboard`, `NoNewPrivileges=yes`로 돕니다 | | Given POST 요청, Then 405와 Allow 헤더 | active |

### 1.5 접속 통제 (CTX-005)

| ID | Behaviour | From | Preconditions | Main behaviour | Exceptions | Acceptance criteria | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-040 | 주소 바인딩과 방화벽 | REQ-050, REQ-051, REQ-052 | Tailscale이 떠 있음 | 대시보드는 `100.106.175.110:8790`에만 바인딩합니다(:8787과 겹치지 않는 포트, 제안). nftables 규칙은 이 포트를 `lo`와 `tailscale0`의 허용 IP 3개(iphone-15-pro, elddlwkd, saltulux-desktop)만 받고 나머지는 버립니다. `tailscale serve`·`funnel`은 쓰지 않습니다 | Tailscale이 아직 안 떠 바인딩 실패 → 프로세스가 끝나고 systemd가 10초 뒤 다시 띄움(0.0.0.0으로 대신 바인딩하지 않음) | Given 허용 목록 밖 tailnet 기기, Then 연결이 시간 초과로 끝난다. Given eth0 공인 주소로 접속, Then 연결되지 않는다 | active |
| SPEC-041 | Host 이름 확인 | REQ-052, REQ-070 | | 요청의 `Host`가 설정 파일의 허용 이름(`orca-seoul.tail59da22.ts.net:8790`, `100.106.175.110:8790`)이 아니면 421로 거절합니다. 응답에 CORS 허용 헤더를 넣지 않습니다 | | Given 허용 기기의 브라우저가 다른 사이트에서 DNS rebinding으로 이 주소를 부를 때(Host가 다른 이름), Then 421이고 데이터가 나가지 않는다 | active |

## 2. 경우의 종류 점검

| Kind | 이 제품에서 | SPEC |
| --- | --- | --- |
| Access | 로그인 없음. 접근은 네트워크(바인딩 + nftables 허용 3대)와 Host 이름으로만 통제합니다. 허용 기기끼리는 보는 것이 같습니다(사용자 한 명) | SPEC-040, SPEC-041 |
| Input | 기간·지표 그룹은 정해진 값만, 루트 ID는 카탈로그에 있는 것만, 상대 경로는 4,096바이트·`..`·NUL 금지 | SPEC-013, SPEC-014, SPEC-030, SPEC-031 |
| Target | 없는 버킷·프로젝트·봇 → 대상 없음. 없는 경로·제외 경로·루트 밖 경로 → 같은 "열 수 없는 경로" | SPEC-014, SPEC-021, SPEC-022, SPEC-030, SPEC-031 |
| State changes | 사용자가 바꾸는 상태가 없습니다(읽기 전용). 경고의 열림→해소, 작업공간의 있음→사라짐은 수집기만 바꿉니다 | SPEC-003, SPEC-004, SPEC-020 |
| Repeats | 모든 요청이 GET이라 반복해도 결과가 같습니다. 수집기의 집계는 같은 시간을 두 번 만들지 않습니다 | SPEC-012 |
| Concurrency | 화면이 읽는 동안 수집기가 씁니다: SQLite WAL 모드로 읽기는 한 시점의 일관된 값을 봅니다. 폴더 크기 측정은 동시에 하나만 | SPEC-012, SPEC-015 |
| Limits | 미리보기 1MB, 폴더 항목 2,000개, 계열 점은 90d 2,160개·나머지 2,016개, 폴더 하나 측정 10분. 요청 빈도 제한은 두지 않습니다(허용 기기 3대, 사용자 한 명) | SPEC-013, SPEC-015, SPEC-030, SPEC-031 |
| Outside services | Orca CLI, systemctl, sysstat, 정리 기록 파일이 실패하면 이전 값을 유지하고 "n분 전 기준"을 보입니다 | SPEC-016~SPEC-020, SPEC-008 |
| Data exposure | `/proc/<pid>/environ`을 읽지 않음, 제외 목록 파일 내용 없음, 대화 기록은 크기만, 정리 기록의 작업공간 이름은 개수만, 오류에 내부 메시지·경로 원문 없음, 홈 경로는 `~` | SPEC-011, SPEC-018, SPEC-019, SPEC-030, SPEC-031 |
| Empty and streamed answers | 설치 직후(표본 없음, 기록 3일 미만), 경고 이력 없음, 실패 서비스 없음, 빈 폴더, 정리 기록 없음. 스트림은 쓰지 않습니다 | SPEC-001, SPEC-006, SPEC-007, SPEC-017, SPEC-018, SPEC-030 |
| Screen states | 판정·카드·목록마다 정상, 불러오는 중, 비어 있음, 오류, 오래된 값(n분 전)을 08단계에서 그립니다. 권한 상태는 없습니다(허용 밖 기기는 연결 자체가 안 됨) | 전체 |
| AI answers | 해당 없음: AI 모델을 부르지 않습니다 | |

## 3. 검사 결과

- 모든 SPEC 줄이 REQ를 하나 이상 가집니다.
- functional Must REQ마다 SPEC 줄이 있는지: 빠진 것 없음(아래 표).
- 요구사항이 없는 동작: SPEC-041(Host 이름 확인)은 REQ-052·070에서 끌어냈지만 문장에 직접 없는 보안 동작입니다. 요구사항 추가 없이 명세에만 두었고 06·12단계에서 이어 봅니다.
- 이름은 용어집 TERM을 따랐습니다(경고/알림 구분, 귀속, 풋프린트, 열람 루트, 제외 목록).

| REQ | SPEC |
| --- | --- |
| REQ-001 | SPEC-020, SPEC-021 |
| REQ-002 | SPEC-020, SPEC-022 |
| REQ-005, REQ-006 | SPEC-021 |
| REQ-008 | SPEC-020 |
| REQ-010, REQ-014, REQ-016 | SPEC-030 |
| REQ-011, REQ-013 | SPEC-031 |
| REQ-015 | SPEC-030, SPEC-031 |
| REQ-017 | SPEC-031, SPEC-032 |
| REQ-020 | SPEC-002, SPEC-010 |
| REQ-021, REQ-022, REQ-023 | SPEC-011 |
| REQ-024 | SPEC-012, SPEC-013 |
| REQ-025 | SPEC-015 |
| REQ-026 | SPEC-008, SPEC-015 |
| REQ-027 | SPEC-010, SPEC-013 |
| REQ-040 | SPEC-003 |
| REQ-041 | SPEC-004 |
| REQ-042 | SPEC-005 |
| REQ-043, REQ-044 | SPEC-007 |
| REQ-045 | SPEC-001 |
| REQ-067 | SPEC-001, SPEC-019 |

## 4. 체크포인트에서 볼 것

1. 명세 확정: 위 SPEC 26줄로 정할지.
2. 대시보드 포트 `8790`(제안, :8787 옆): 다른 서비스와 겹치지 않는지 11단계 전에 `ss -ltn`으로 다시 확인합니다.
3. SPEC-022: 봇 홈 크기를 프로젝트 풋프린트 합에 넣지 않음(봇은 따로 떼어냄).

## 5. 체크포인트 기록 (2026-11-27)

오랑이 답(외주가 전달, 2026-11-27). 근거: 사용자님 위임 "추천 모두 승인"(2026-11-23), "DDD랑 목업때만"(2026-11-27).

1. "명세 26줄 확정"
2. "포트 8790"
3. "봇 홈 크기는 봇 줄에 따로"
4. "지운 작업공간은 개수만"

05~08단계 진행 방식(오랑이 지시, 같은 날): 질문이 추천안 하나로 정리되면 같은 위임 근거로 승인된 것으로 보고 기록에 "오랑이 위임 승인(추천안)"과 근거를 남긴 뒤 진행합니다. 추천안이 없거나 01·02 승인 항목을 바꾸는 것, 삭제·배포·병합·외부 발송에 닿는 것만 묶어서 묻습니다. 09 목업은 멈추고 보고합니다.

승인한 문서 버전: 커밋 `bdb9710`의 이 파일.
