# 앱 모드 화면과 업그레이드 모의 시험 · 2026-11-28

- `status-393.png` 393×852, `status-1366.png` 1366×900: 임시 DB·loopback 서버의 Chromium 159 화면, 실제 호스트 표본. 가로 스크롤이 없었고 두 캡처를 육안으로 확인했다. CPU의 값 없음은 첫 표본 직후라 델타를 기다리는 상태다. 실제 iOS standalone이나 Windows 브라우저 시험은 아니다.
- `tests/test_upgrade_simulated.py`: 일반 사용자 임시 디렉터리에서 실제 스크립트 사본의 경로·권한 검사만 치환하고 systemctl을 모의한다. 정상, 재시작 실패, 재시작 중 TERM, 기존 코드 이동 직후 TERM, 해시 불일치에서 예상 코드·unit과 DB·설정·방화벽 목록 보존을 확인했다. root/systemd 통합 시험이나 무강제 TC-311 통과가 아니다.
- 앱 모드의 정적 자산 요청·Host·메서드 제한과 비밀 이름 회귀는 `tests/test_app_mode.py`에서 확인한다. 실제 기기와 실제 방화벽의 허용·비허용 확인은 남았다.
