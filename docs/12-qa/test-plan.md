# 12단계 QA 계획

상태: 작성 중. 모든 실행은 개발 환경의 임시 DB에서 수행하며 실제 서비스는 설치하지 않는다. 각 케이스는 명세의 인수 조건 전체와 예외를 포함한다. 아래 표의 결과는 실제 게이트 실행 전이므로 모두 not run이다. API 응답별·화면 상태별 케이스와 화면 이동별 증거는 후속으로 추가해야 한다.

| ID | 대상 | 검증 | 실행 | 게이트 | 상태 | 실행 증거 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-001 | SPEC-001 상태 요약 | Given 위험 경고 1개·주의 경고 2개가 열려 있을 때, When 요약을 열면, Then "위험"과 세 경고 이름이 보인다. Given 마지막 표본이 4분 전일 때, Then "확인 불가"와 "4분 전 값"이 보이고 "괜찮음"은 보이지 않는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-002 | SPEC-002 현재값 카드 | Given 디스크 37%·주의 기준 80%일 때, Then 디스크 카드는 "37%, 여유 57GB, 괜찮음" | api / agent | gate | not run | 개발 서버 미실행 |
| TC-003 | SPEC-003 경고 열기 | Given 디스크 81%가 10분 이어질 때, Then 디스크 주의 경고가 1개 열린다. Given 같은 상태가 20분 더 이어질 때, Then 경고는 여전히 1개다. Given 주의가 열린 뒤 91%가 10분 이어질 때, Then 같은 경고가 위험이 된다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-004 | SPEC-004 경고 해소 | Given 디스크 주의가 열려 있고 74%가 10분 이어질 때, Then 경고가 닫히고 해소 시각이 남는다. Given 76%가 이어질 때, Then 닫히지 않는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-005 | SPEC-005 OOM 즉시 위험 | Given oom_kill이 0→1이 될 때, Then 같은 분에 "메모리 위험: 강제 종료 1회"가 열린다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-006 | SPEC-006 경고 목록·이력 | Given 경고 3개가 열렸다 닫혔을 때, Then 이력에 3줄이 최근 순으로 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-007 | SPEC-007 디스크 소진 예상일 | Given 지난 7일 하루 1GB씩 늘고 사용 19GB/90GB일 때, Then 예상일은 약 62일 뒤다. Given 기록이 2일일 때, Then "판단 보류(기록 2일)" | api / agent | gate | not run | 개발 서버 미실행 |
| TC-008 | SPEC-008 디스크 내역 | Given `/tmp` 7.6G·작업공간 15.6G·사용 33G일 때, Then `/tmp`가 약 23%로 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-009 | SPEC-010 호스트 표본 수집 | Given 수집기가 5분 멈췄을 때, Then 그 5분은 행이 없고 그래프에서 끊겨 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-010 | SPEC-011 프로세스 귀속 | Given cwd가 `~/.orca/bots/bot-3`인 claude 프로세스, Then 그 CPU·RSS는 봇 실장님 버킷에 들어간다. Given cwd가 `/`인 `orca-provider-e`의 자식이 `~/orca/workspaces/orca-seoul-dashboard/ddd`에 있을 때, Then 자식은 `ddd`, 부모는 "Orca 공통" | api / agent | gate | not run | 개발 서버 미실행 |
| TC-011 | SPEC-012 보관·집계·삭제 | Given 15일 전 원본이 있을 때, When 삭제가 돌면, Then 원본은 없고 그 시간의 집계는 남는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-012 | SPEC-013 추이 조회 | Given 기간 7d, Then CPU 계열 점은 1,008개 이하이고 수집기가 멈춘 구간은 null이다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-013 | SPEC-014 작업공간별 자원 순위 | Given 지난 1시간 봇 실장님이 CPU 40%로 가장 높을 때, Then 1위에 실장님이 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-014 | SPEC-015 폴더 크기 측정 | Given `/tmp`를 측정할 때 다른 사용자 파일이 있으면, Then 읽을 수 있는 부분 합과 `partial`이 남는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-015 | SPEC-016 지난 기록 채우기 | Given sa20~sa27이 있을 때, Then 7d 그래프가 첫날부터 10분 간격으로 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-016 | SPEC-017 실패한 서비스 목록 | Given 실패 서비스 1개, Then 경고 화면에 이름과 실패 시각이 보이고 상태 판정은 바뀌지 않는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-017 | SPEC-018 서버 정리 기록 | Given 파일에 시험 실행 1줄만 있을 때, Then "아직 실제 정리 없음"과 "시험 실행 MM-DD HH:mm, 지울 예정 1.1GB"가 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-018 | SPEC-019 수집기 상태 | Given Orca CLI가 실패했을 때, Then 카탈로그 작업에 `orca_cli_failed`와 마지막 성공 시각이 보인다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-019 | SPEC-020 카탈로그 갱신 | Given marong2에 작업공간 3개와 bare 저장소가 있을 때, Then marong2 아래 작업공간 3개가 보인다. Given 작업공간이 목록에서 빠질 때, Then 5분 안에 "사라짐"으로 바뀌고 지난 자원 기록은 남는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-020 | SPEC-021 프로젝트 목록·풋프린트 | Given siljang.ai 작업공간 경로의 Claude 세션 폴더가 있을 때, Then siljang.ai 풋프린트에 그 크기가 더해지고 경로가 목록에 있다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-021 | SPEC-022 봇 목록·연결 | Given 표에 마롱이→marong2가 있을 때, Then 마롱이 줄에 marong2가 보이고, 표에 없는 외주가는 "연결 안 됨" | api / agent | gate | not run | 개발 서버 미실행 |
| TC-022 | SPEC-030 폴더 목록 | Given 루트 안 `.env` 파일, Then 목록에 없다. Given `../../.ssh`, Then 입력 오류. Given 루트 밖을 가리키는 링크 `docs`, Then 목록에는 링크로 보이고 열면 "열 수 없는 경로" | api / agent | gate | not run | 개발 서버 미실행 |
| TC-023 | SPEC-031 파일 미리보기 | Given 2MB 로그, Then "1MB가 넘어 내용을 보이지 않음"과 크기가 보인다. Given `token.json`, Then "열 수 없는 경로" | api / agent | gate | not run | 개발 서버 미실행 |
| TC-024 | SPEC-032 읽기 전용 요청만 | Given POST 요청, Then 405와 Allow 헤더 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-025 | SPEC-040 주소 바인딩과 방화벽 | Given 허용 목록 밖 tailnet 기기, Then 연결이 시간 초과로 끝난다. Given eth0 공인 주소로 접속, Then 연결되지 않는다 | api / agent | gate | not run | 개발 서버 미실행 |
| TC-026 | SPEC-041 Host 이름 확인 | Given 허용 기기의 브라우저가 다른 사이트에서 DNS rebinding으로 이 주소를 부를 때(Host가 다른 이름), Then 421이고 데이터가 나가지 않는다 | api / agent | gate | not run | 개발 서버 미실행 |
