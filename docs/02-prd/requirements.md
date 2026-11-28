# 서울 서버 대시보드: 요구사항 (PRD)

상태: **02단계 범위 확정**(2026-11-27, 6절 기록). 체크포인트 이후 바뀐 것: REQ-047을 다음 버전으로 미룸(deferred), REQ-032·033 추가(Could, 오랑이 요청). 입력: `docs/01-domain/domain.md`(01단계 확정, 2026-11-27, 항목 #223)의 CTX-001~005, TERM-001~036, 5절 경고 기준.

이 문서의 말은 01단계 용어집(TERM)을 따릅니다. 문장은 EARS 형식(요구사항 하나에 "~한다" 하나)입니다.

- 우선순위: **Must**(이번 버전에 꼭), **Should**(이번 버전에 넣되 일정이 밀리면 뺄 수 있음), **Could**(여유가 있으면).
- 출처 줄임: **요구**는 사용자님 원래 요구(2026-11-27, 오랑이 → 외주가 전달, domain.md 0절), **01확정**은 01단계 체크포인트 답(2026-11-27, 항목 #223), **조사**는 서버 읽기 조사(domain.md 2절, 이 문서 3절).

## 1. 이번 버전의 범위

| 안 | 밖 (이번 버전에서 하지 않음) |
| --- | --- |
| 프로젝트·봇별 폴더 보기, 크기, 최근 변경, 파일 미리보기, 프로젝트 풋프린트 | 파일 삭제·이동·수정·다운로드, 프로젝트 떼어내기 작업 자체 |
| CPU·메모리·디스크 현재값, 추이(1분 14일 + 1시간 90일), 상태 판정, 경고, 소진 예상일 | 휴대폰 푸시·메일 같은 외부 알림(H-09, 외부 메시지라 사용자님 결정 사항) |
| 봇·작업공간별 CPU·메모리 순위, 디스크를 무엇이 쓰는지 | 에이전트 중지·재시작 같은 조치 |
| 네트워크 송수신량, 실패한 systemd 서비스 목록(3절, 6절 답 2·3), 서버 정리(seoul-cleanup) 마지막 실행 기록 | 경고 기준을 화면에서 바꾸기(설정 파일 PR로만 바꿈); systemd 실패 경고(REQ-047, 다음 버전) |
| Tailscale 주소 바인딩 + 허용 기기 3대 | 공개 인터넷, Tailscale Funnel, 기존 :8787 탐색기 변경 |

## 2. 요구사항

### 2.1 작업공간 카탈로그 (CTX-001)

| ID | Requirement | Type | Priority | Context | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-001 | 대시보드는 Orca에 등록된 프로젝트마다 그 프로젝트의 작업공간(`~/.local/share/orca/workspaces`와 `~/orca/workspaces` 두 위치)을 묶어 보여 준다. | functional | Must | CTX-001 | 요구 1, 조사 2.2·2.3 | active |
| REQ-002 | 대시보드는 Orca 봇마다 봇 이름과 봇 홈 폴더를 묶어 보여 준다. | functional | Must | CTX-001 | 요구 1, 조사 2.3 | active |
| REQ-003 | 대시보드 설정 파일의 봇→프로젝트 표에 봇이 적혀 있으면, 대시보드는 그 봇을 해당 프로젝트 아래에도 보여 준다. | functional | Should | CTX-001 | 01확정 5(H-03 추천 A) | active |
| REQ-004 | 봇→프로젝트 표에 봇이 없으면, 대시보드는 그 봇을 "연결 안 됨"으로 표시한다. | functional | Should | CTX-001 | 01확정 5(H-03 추천 A) | active |
| REQ-005 | 대시보드는 프로젝트마다 프로젝트 풋프린트(작업공간 폴더 전부, `repository.git`, 그 작업공간 경로의 Claude 세션 기록 폴더)의 경로 목록과 크기 합계를 보여 준다. | functional | Must | CTX-001 | 요구 1 "떼어낼 단위", domain.md CTX-001 규칙 | active |
| REQ-006 | 대시보드는 Orca 목록에 없는 폴더(`item202-standalone` 등)와 프로젝트를 정할 수 없는 폴더(Codex 세션 기록, chat-scratch 등)를 "귀속 불명"으로 따로 묶어 크기와 함께 보여 준다. | functional | Must | CTX-001 | domain.md H-04, TERM-009 | active |
| REQ-007 | 대시보드는 보관(`isArchived`)된 작업공간과 `item202-history`를 기본으로 접어 두고, 펼치면 보여 준다. | functional | Should | CTX-001 | 조사 2.4(기존 :8787 동작) | active |
| REQ-008 | 수집기가 작업공간 목록을 갱신하면(5분마다), 대시보드는 새로 생긴 작업공간과 사라진 작업공간을 다음 화면 갱신 때 반영한다. | functional | Must | CTX-001 | domain.md CTX-001 | active |
| REQ-009 | 작업공간이 Orca 목록에서 사라져도, 대시보드는 그 작업공간의 지난 자원 기록을 보관 기간 동안 남긴다. | functional | Should | CTX-001, CTX-003 | domain.md CTX-001 Given–When–Then | active |

### 2.2 파일 열람 (CTX-002)

| ID | Requirement | Type | Priority | Context | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-010 | 대시보드는 열람 루트(Orca 목록의 작업공간 경로 전부와 봇 홈) 아래 폴더 트리를 보여 주고, 항목마다 크기와 최근 변경 시각을 보여 준다. | functional | Must | CTX-002 | 요구 1, 01확정 3 | active |
| REQ-011 | 사용자님이 1MB 이하 텍스트 파일을 열면, 대시보드는 그 내용을 읽기 전용 미리보기로 보여 준다. | functional | Must | CTX-002 | 요구 1 "파일 열어 보기", 01확정 3 | active |
| REQ-012 | 사용자님이 1MB 이하 이미지 파일(png, jpg, gif, webp, svg)을 열면, 대시보드는 그 이미지를 미리보기로 보여 준다. | functional | Should | CTX-002 | domain.md 결정 질문 3 추천 A | active |
| REQ-013 | 파일이 1MB를 넘거나 텍스트·이미지가 아니면, 대시보드는 내용 없이 이름·크기·최근 변경 시각만 보여 준다. | functional | Must | CTX-002 | domain.md 결정 질문 3 추천 A | active |
| REQ-014 | 경로가 제외 목록에 맞으면, 대시보드는 그 경로를 목록에도 미리보기에도 보여 주지 않는다. | functional | Must | CTX-002 | domain.md CTX-002 규칙, 조사 2.4 | active |
| REQ-015 | 요청한 경로가 열람 루트 밖이거나 열람 루트 밖을 가리키는 심볼릭 링크이면, 대시보드는 내용을 보여 주지 않고 "열 수 없는 경로"라고 알린다. | functional | Must | CTX-002 | domain.md CTX-002 규칙 | active |
| REQ-016 | 대시보드는 대화 기록 폴더(`~/.claude/projects`, `~/.codex/sessions`)를 폴더별 크기만 보여 주고 열지 않는다. | functional | Must | CTX-002 | 01확정 3 "대화 기록은 크기만" | active |
| REQ-017 | 대시보드는 서버의 파일을 만들거나 바꾸거나 지우는 기능과 파일 다운로드 기능을 두지 않는다. | functional | Must | CTX-002 | 요구 4 "읽기 전용" | active |

### 2.3 자원 수집 (CTX-003)

| ID | Requirement | Type | Priority | Context | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-020 | 수집기는 1분마다 호스트 표본(CPU 사용률·iowait·steal, 가용 메모리, PSI cpu·memory·io, 부하 평균, `/` 디스크 사용량·inode 사용률, OOM kill 횟수)을 기록한다. | functional | Must | CTX-003 | 요구 2, 01확정 1 | active |
| REQ-021 | 수집기는 1분마다 orca 사용자 프로세스의 CPU 시간과 RSS를 `/proc/<pid>/cwd`가 들어 있는 가장 긴 작업공간 경로에 귀속해 기록한다. | functional | Must | CTX-003 | 요구 2, 01확정 2 | active |
| REQ-022 | 프로세스의 cwd가 어느 작업공간에도 들지 않으면, 수집기는 부모 프로세스를 따라 올라가 처음 맞는 작업공간에 귀속하고, 끝까지 없으면 "Orca 공통" 또는 "시스템"으로 센다. | functional | Must | CTX-003 | 01확정 2, domain.md CTX-003 규칙 | active |
| REQ-023 | 수집기는 `/proc/<pid>/environ`을 읽지 않는다. | functional | Must | CTX-003 | 01확정 2 "environ은 읽지 않음" | active |
| REQ-024 | 수집기는 원본 1분 표본을 14일 보관하고, 14일이 지난 표본은 1시간 평균·최대로 줄여 90일 보관한다. | functional | Must | CTX-003 | 01확정 1 | active |
| REQ-025 | 수집기는 30분마다 작업공간·봇 홈·대화 기록 폴더의 크기와 최근 변경 시각을 한 번에 한 폴더씩, 낮은 I/O 우선순위로 측정한다. | functional | Must | CTX-003 | domain.md CTX-003 규칙 | active |
| REQ-026 | 디스크 사용량을 보여 줄 때, 대시보드는 `/` 사용량을 작업공간, 봇 홈, 대화 기록, Orca 설정(`~/.config/orca`), `/tmp`, 그 밖의 시스템으로 나눈 내역을 보여 준다. | functional | Must | CTX-003 | 요구 2 "디스크가 더 필요한지", 이 문서 3절 관찰 | active |
| REQ-027 | 수집이 빠진 구간이 있으면, 대시보드는 추이 그래프에서 그 구간을 0이 아닌 빈 구간으로 보여 준다. | functional | Must | CTX-003 | domain.md CTX-003 규칙 | active |
| REQ-028 | 수집기가 처음 실행되면, 수집기는 sysstat의 지난 7일 기록(10분 간격)으로 호스트 추이를 채운다. | functional | Could | CTX-003 | domain.md CTX-003 | active |
| REQ-029 | 수집기는 1분마다 네트워크 인터페이스(eth0, tailscale0)별 송수신 바이트를 기록하고, 대시보드는 그 추이를 보여 준다. | functional | Should | CTX-003 | 01확정 5 "02에서 다시 보기", 질문 2 | active |
| REQ-030 | 수집기는 5분마다 실패(failed) 상태인 systemd 서비스 목록(시스템과 orca 사용자 서비스)을 읽어 기록하고, 대시보드는 그 목록을 보여 준다. | functional | Should | CTX-003 | 01확정 5 "02에서 다시 보기", 질문 3 | active |
| REQ-031 | 대시보드는 수집기 자신이 쓰는 CPU와 메모리를 보여 준다. | functional | Should | CTX-003 | domain.md H-11 | active |
| REQ-032 | 대시보드는 서버 정리 기록(`~/.local/state/seoul-cleanup/runs.jsonl`)에서 실제 삭제(`apply: true`)한 마지막 줄의 시각과 지운 양(`freed_bytes`), 종류별 내역을 보여 준다. | functional | Could | CTX-003 | 오랑이 요청(2026-11-27, 외주가 전달), 3.1절; 원천 변경 2026-11-27(03 답) | active |
| REQ-033 | 정리 기록 파일이 없거나 `apply: true`인 줄이 없으면, 대시보드는 "아직 실제 정리 없음"을 보여 주고, 읽을 수 없는 줄은 건너뛴다. | functional | Could | CTX-003 | 오랑이 답(2026-11-27, 03 체크포인트, 외주가 전달) | active |

### 2.4 상태 판정·경고 (CTX-004)

| ID | Requirement | Type | Priority | Context | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-040 | 새 호스트 표본이 기록되면, 대시보드는 domain.md 5절의 경고 규칙마다 지표가 지속 시간 동안 주의·위험 기준을 넘었는지 평가해 경고를 연다. | functional | Must | CTX-004 | 요구 2 "요약과 경고", 01확정 5(H-13) | active |
| REQ-041 | 경고가 열려 있는 동안 지표가 주의 기준보다 5%p 낮은 값으로 10분 이어지면, 대시보드는 그 경고를 해소한다. | functional | Must | CTX-004 | domain.md 5절 해소 조건, TERM-031 | active |
| REQ-042 | OOM kill 횟수가 늘면, 대시보드는 지속 시간 없이 바로 메모리 위험 경고를 연다. | functional | Must | CTX-004 | domain.md 5절, CTX-004 규칙 | active |
| REQ-043 | 시간 단위 집계가 기록되면, 대시보드는 지난 7일 디스크 사용량 추세로 90% 도달 예상일(소진 예상일)을 다시 계산한다. | functional | Must | CTX-004 | 요구 2 "디스크가 더 필요한지", TERM-032 | active |
| REQ-044 | 디스크 기록이 3일보다 짧거나 추세가 늘지 않으면, 대시보드는 소진 예상일 대신 "판단 보류" 또는 "늘지 않음"을 보여 준다. | functional | Must | CTX-004 | domain.md CTX-004 규칙 | active |
| REQ-045 | 대시보드는 첫 화면 맨 위에 상태 판정 한 줄("괜찮음" / "주의" / "위험")과 그 이유가 된 열린 경고를 보여 준다. | functional | Must | CTX-004 | 요구 2 "바로 판단", domain.md 5절 요약 문장 | active |
| REQ-046 | 대시보드는 지난 90일 동안 열리고 해소된 경고의 목록(규칙, 등급, 발생·해소 시각, 최고값)을 보여 준다. | functional | Should | CTX-004 | domain.md CTX-004 | active |
| REQ-047 | 실패한 systemd 서비스가 1개 이상이면, 대시보드는 "주의" 경고를 연다. | functional | Could | CTX-004 | 질문 3 | deferred: 6절 답 3(2026-11-27), 다음 버전 범위 정할 때 다시 봄, 담당 외주가 |

### 2.5 접속 통제 (CTX-005)

| ID | Requirement | Type | Priority | Context | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-050 | 대시보드는 이 서버의 Tailscale 주소(100.106.175.110)에만 바인딩한다. | non-functional | Must | CTX-005 | 요구 3 "Tailscale 안에서만" | active |
| REQ-051 | 접속한 기기의 tailnet IP가 허용 목록(iphone-15-pro, elddlwkd, saltulux-desktop)에 없으면, 서버 방화벽(nftables)은 그 연결을 버린다. | non-functional | Must | CTX-005 | 01확정 4 | active |
| REQ-052 | 대시보드는 Tailscale Funnel이나 공개 인터넷 주소로 열리지 않는다. | non-functional | Must | CTX-005 | 요구 3 "공개 인터넷 금지" | active |

### 2.6 화면·운영 (공통)

| ID | Requirement | Type | Priority | Context | Source | Status |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-060 | 대시보드는 화면 너비 360px~1440px에서 가로 스크롤 없이 보이고, 휴대폰(iPhone 15 Pro, 393px)과 노트북(1366px 이상)에 맞춘 배치를 가진다. | non-functional | Must | none | 요구 3 "휴대폰과 노트북에서 보기 좋게" | active |
| REQ-061 | 대시보드는 iOS Safari 최신 두 버전과 Windows의 Chrome·Edge 최신 두 버전에서 동작한다. | non-functional | Must | none | 01확정 4(허용 기기 3대: iPhone, Windows 2대) | active |
| REQ-062 | 상태 요약 API는 서버에서 측정한 응답 시간이 P95 300ms 이내다(허용 기기 1대가 30초마다 요청할 때, 서버 안 측정). | non-functional | Should | CTX-004 | 요구 2 "바로 판단"(제안 목표) | active |
| REQ-063 | 수집기는 1시간 평균 CPU 사용이 vCPU 1개의 2% 이하이고, RSS가 150MB 이하다(서버에서 `/proc/<pid>/stat`·`status`로 측정). | non-functional | Must | CTX-003 | domain.md H-11, 요구 2(도쿄 서버 성능 경험) | active |
| REQ-064 | 대시보드의 표본 DB 파일은 90일 운영 뒤 300MB 이하다. | non-functional | Should | CTX-003 | 01확정 1 "(약 100MB)" | active |
| REQ-065 | 대시보드 프로세스는 자기 DB 폴더만 쓸 수 있고, 그 밖의 홈과 시스템은 OS 수준에서 읽기 전용으로 실행된다(systemd `ProtectSystem=strict`, `ProtectHome=read-only`, `ReadWritePaths`는 DB 폴더만). | non-functional | Must | CTX-002 | 요구 4, 조사 2.4 | active |
| REQ-066 | 대시보드는 시각을 UTC로 저장하고 화면에는 한국 시간(KST)으로 보여 준다. | non-functional | Must | none | domain.md CTX-003 규칙 | active |
| REQ-067 | 마지막 호스트 표본이 3분보다 오래되면, 대시보드는 현재값 옆에 "n분 전 값"이라고 표시하고 상태 판정을 "확인 불가"로 바꾼다. | functional | Must | CTX-004 | 01단계 읽기 모델 "지금 괜찮은가"(오래된 값으로 괜찮다고 말하지 않기) | active |
| REQ-068 | 대시보드는 화면 글을 한국어로 보여 준다. | non-functional | Must | none | 사용자님 프로필 언어 ko | active |
| REQ-069 | 대시보드는 기존 :8787 탐색기(`orca-workspace-browser.service`)와 그 설정·방화벽 규칙을 바꾸지 않는다. | non-functional | Must | none | 요구 "그대로 두고 새로 만든다" | active |
| REQ-070 | 대시보드는 응답에 토큰·비밀번호 같은 비밀 값, `/proc/<pid>/environ` 내용, 제외 목록에 맞는 파일 내용을 담지 않는다. | non-functional | Must | CTX-002, CTX-003 | domain.md 2.6, CTX-002 규칙 | active |

| REQ-071 | 지원하는 브라우저에서 홈 화면에 추가한 대시보드는 서울 서버 이름과 전용 아이콘을 사용하고 standalone 창을 요청한다. | non-functional | Must | CTX-005 | 2026-11-28 앱 모드 결정 | active |

REQ-010·011의 열람과 미리보기는 REQ-014·070의 제외 목록을 우선한다. 비밀 이름의 백업·확장 이름도 제외한다(2026-11-28 오랑이 위임 승인).

## 3. 02단계에서 다시 본 것 (네트워크·systemd, 2026-11-27 13:06 UTC 읽기 조사)

01단계 체크포인트 번들 질문 4의 답("02에서 다시 보기")에 따라 다시 봤습니다. 서버의 파일·서비스·설정은 바꾸지 않았습니다.

| 항목 | 관찰 `[확실]` | 출처 |
| --- | --- | --- |
| 네트워크 | `eth0` 받음 16.5GB·보냄 3.2GB, `tailscale0` 받음 0.31GB·보냄 0.30GB(부팅 1일 7시간 동안 누적), 오류·버림 0 | `/proc/net/dev` |
| systemd 실패 | 시스템 서비스 1개 실패: `workspace-index-final-221.service`(`/tmp`의 스크립트를 돌린 임시 서비스). orca 사용자 서비스 실패 0 | `systemctl --failed`, `systemctl --user --failed` |
| orca 사용자 서비스 | `orca-serve`, `nexus-v3`, `nexus-v3-tunnel`, `user-sshd` 등 실행 중 | `systemctl --user list-units` |
| 디스크 | `/` 사용 33G/90G(37%). 01단계 조사(08:53 UTC) 때 19G(21%)에서 약 4시간 만에 14G 늘었음 | `df -h /` |
| 디스크 내역 | `/tmp` 7.6G, `~/.local/share/orca/workspaces` 13G, `~/orca/workspaces` 2.6G, `~/.orca/bots` 1.2G, `~/.claude/projects` 1.4G, `~/.codex/sessions` 682M, `~/.config/orca` 1.6G | `du -sh` |
| 메모리 | 가용 18.4G/23.5G | `free -m` |

- 판단 `[추론]`: 디스크가 몇 시간 만에 크게 늘었고 그중 `/tmp`가 큰 몫이라, 01단계의 "작업공간·봇·대화 기록" 크기만으로는 "디스크를 무엇이 쓰나"에 답하지 못합니다. 그래서 REQ-026(디스크 내역에 `/tmp`와 그 밖의 시스템 포함)을 Must로 넣었습니다. `/tmp`는 열람 루트가 아니므로 크기만 보입니다.
- 네트워크는 Netdata·Glances·Cockpit 같은 서버 대시보드가 모두 기본으로 보여 주는 지표이고 `/proc/net/dev`에서 권한 없이 싸게 읽힙니다. 다만 사용자님 요구(성능, 디스크)와 직접 이어지지 않아 Should로 두고 경고는 두지 않았습니다(질문 2).
- systemd 실패 서비스는 "서버가 괜찮은가"에 답하는 데 도움이 되지만, 지금 실패한 1개처럼 다 쓴 임시 서비스가 남아 있는 경우가 있어 경고로 켜면 늘 "주의"가 될 수 있습니다(질문 3).

- 디스크 급증 원인(오랑이 답, 2026-11-27, 외주가 전달): "오늘 디스크 급증은 이전 작업과 봇 재개 때문"이었습니다. 원인 자체는 제가 확인하지 않았고, 위 관찰 숫자만 명령 출력에서 옮겼습니다.

### 3.1 서버 정리(seoul-cleanup) 기록을 어디서 읽나 (2026-11-27 13:20 UTC 무렵, 읽기만)

| 관찰 `[확실]` | 출처 |
| --- | --- |
| 정리 스크립트는 `~/.local/bin/seoul-cleanup`(Python 194줄). 기본은 dry run, `--apply`로 지움. 대상: 3일 넘은 `/tmp`·세션 임시 폴더, pip·uv 캐시, 14일 넘은 Claude·Codex 로그, 병합 끝난 작업공간 | 스크립트 머리 주석 |
| 결과는 **표준 출력에 한국어 글로만** 나옵니다("서울 서버 정리 삭제: 합계 n.nnGB", 종류별 개수·MB, 디스크 사용). 파일이나 JSON으로 남기는 기록은 없습니다 | 스크립트 187~194줄 |
| 일정은 systemd 타이머·crontab이 아니라 **Orca 자동화** "서울 서버 정리 (이틀마다 04시)"(`rrule 0 4 */2 * *`, Asia/Seoul, 봇 채팅에서 Claude가 실행, 결과는 채팅으로) | `orca automations list --json` |
| 실행 기록은 `orca automations runs --id <자동화 id> --json`으로 읽힘: 실행마다 `scheduledFor`, `status`, `outputSnapshot.content`(에이전트가 남긴 마지막 글). 지금 실행 0회 | `orca automations runs` |

- 판단 `[추론]`: 대시보드는 위 명령으로 마지막 실행의 시각·상태를 읽고, 글에서 "합계 n.nnGB"를 찾아 지운 양으로 보입니다. 글은 에이전트가 쓴 요약이라 형식이 바뀔 수 있으므로 못 찾으면 REQ-033대로 "지운 양 모름"을 보입니다. 글 전체는 화면에 보이지 않습니다(봇 채팅 요약이 섞일 수 있음).
- 더 정확한 방법(제안, 이 대시보드 범위 밖): seoul-cleanup이 실행마다 작은 JSON 기록(예: `~/.local/state/seoul-cleanup/runs.jsonl`)을 남기면 글을 해석하지 않아도 됩니다. 서버 스크립트를 바꾸는 일이라 제가 하지 않았고, 오랑이에게 제안으로만 남깁니다.

**원천 변경 (2026-11-27, 03단계 체크포인트 때 오랑이 답, 외주가 전달)**: 정리 기록 원천이 위의 자동화 실행 글에서 `~/.local/state/seoul-cleanup/runs.jsonl`(실행마다 JSON 한 줄)로 바뀌었습니다. 오랑이가 전한 필드: `at`(ISO 시각+오프셋), `apply`(실제 삭제 true / 시험 false), `freed_bytes`(시험이면 0), `planned_bytes`, `categories{tmp|scratch|cache|logs|worktrees: {count, bytes}}`, `disk{used, total, free}`, `worktrees_removed[이름]`. "마지막 서버 정리"는 `apply: true`인 마지막 줄을 쓰고, 없으면 "아직 실제 정리 없음"(첫 실제 실행 11/29 04시). 파일이 없거나 깨진 줄은 건너뜁니다.

읽기 확인(2026-11-27 13:35 UTC 무렵): 파일이 있고 1줄(`apply: false`, 시험 실행, `at` 값의 오프셋은 `+0000`처럼 콜론 없는 형태). `categories`에는 그 실행에 해당한 종류만 들어 있었습니다(`tmp`, `cache`, `worktrees`). 위의 자동화 실행 글 해석 방법은 쓰지 않습니다.

## 4. 빠진 것 점검 (범위 확정용)

비교한 목록: Netdata, Glances, Cockpit, Grafana의 Node Exporter Full 대시보드가 기본으로 보여 주는 항목(제가 아는 일반 기능 기준, 각 제품의 현재 문서와 맞춰 보지는 않았음).

| 비슷한 제품의 기본 항목 | 이 PRD | 이유 |
| --- | --- | --- |
| CPU·메모리·디스크·부하 | 있음 (REQ-020) | |
| 디스크 I/O 속도(읽기·쓰기 MB/s) | 없음, PSI io만 | PSI io가 "I/O 때문에 느린가"에 더 바로 답함. 필요하면 다음 버전 |
| 네트워크 | 있음, Should (REQ-029) | 질문 2 |
| 서비스 상태 | 있음, Should (REQ-030, REQ-047 Could) | 질문 3 |
| 온도·팬 | 없음 | 가상 머신이라 값이 없음 |
| 프로세스 목록 | 작업공간별 합계로 대신 (REQ-021) | 사용자님 질문은 "어느 봇·작업공간이" |
| 로그 보기 | 없음 | 로그에 비밀이 섞일 수 있고 요구에 없음 |
| 외부 알림 | 없음 | H-09, 외부 메시지라 사용자님 결정 사항 |

## 5. 검사 결과

- EARS 형식: 요구사항마다 한 형식, "~한다" 하나. "and"가 필요한 줄은 나눴습니다(REQ-003/004, REQ-011/012/013, REQ-040/041/042).
- 모든 줄에 유형·우선순위·컨텍스트·출처가 있습니다. 우선순위 없는 줄 0.
- 중복·충돌: 찾지 못했습니다. REQ-017(다운로드 없음)과 REQ-012(이미지 미리보기)는 충돌하지 않습니다(미리보기는 화면 안 표시).
- 용어: 용어집 TERM 이름을 썼습니다("경고"는 화면 안, "알림"은 밖으로 보내는 것 — TERM-028).
- 측정 가능성: 성능 목표(REQ-062, 063, 064)는 백분위·부하·측정 위치를 적었습니다. REQ-062의 300ms와 REQ-063의 2%·150MB는 근거가 이 서버 규모뿐인 **제안 목표**입니다.

## 6. 체크포인트 기록 (02 범위 확정, 2026-11-27)

오랑이 답(외주가 전달, 2026-11-27). 근거: 사용자님 위임 "체크포인트 때 추천 모두 승인"(2026-11-23) / "DDD랑 목업때만"(2026-11-27). 즉 01·09 외 단계는 추천안 승인을 오랑이가 대신 전했고, 사용자님이 이 단계를 직접 본 것은 아닙니다.

1. 범위 확정: "이대로 51개 확정"
2. 네트워크(REQ-029): "A(송수신량 추이만, 경고 없음)"
3. systemd 실패 서비스(REQ-030·047): "A(목록만, 경고는 다음 버전)" → REQ-047 deferred
4. 진행 방식: "A(PR #2에 쌓고 목업 때 사용자님께 한 번에 병합 여쭘)"
5. 추가 요청: 서버 정리의 "마지막 정리 시각과 지운 양"을 보여 주는 요구사항을 '가능하면' 등급으로 추가 → REQ-032·033(Could). 확정한 51개 밖에서 더한 것이라 이 기록에 따로 적습니다.

승인한 문서 버전: 커밋 `51697bc`의 이 파일, 위 1~5를 반영한 것.
