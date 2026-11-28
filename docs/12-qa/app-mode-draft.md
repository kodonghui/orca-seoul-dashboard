# 앱 모드 변경안 · 2026-11-28

요청과 01~12단계 영향은 [변경 기록](../records/2026-11-28-app-mode-change.md)에 있다. 이 문서는 릴리스 승인이나 실제 기기 통과를 뜻하지 않는다.

- 홈 화면 매니페스트는 standalone과 서울 서버 이름을 지정하고, 아이콘은 `python3 tools/make-icons.py`로 표준 라이브러리만 사용해 생성한다.
- iPhone 확인: Safari에서 대시보드를 열고 공유 > 홈 화면에 추가 후 홈 화면 아이콘을 열어 주소창과 노치·홈 바 주변을 확인한다. 노트북은 브라우저의 바로가기 만들기에서 창으로 열기를 선택한다. 실제 iOS 및 Windows는 확인하지 못했다.
- HTTP에서는 서비스 워커를 추가하지 않았다. HTTPS의 장단점과 현재 범위 밖인 이유는 변경 기록에 있다.
- [QA 기록](runs/2026-11-28-app-mode/README.md)에 Chromium 393px·1366px 화면과 가짜 루트 실패 복구 시험을 기록했다. root 환경과 기기는 확인하지 않았다.
- 메모리 149MB는 Orca CLI 자식 프로세스를 포함한 트리 측정이며 수집기 단독 RSS와 구별한다. 상한 및 캐싱은 부작용과 측정 근거가 부족하여 적용하지 않았다.

## 추후 업그레이드 절차 초안

독립 검토자가 최종 커밋의 tar와 `deploy/upgrade-root.sh` SHA-256을 독립 재현하고, 릴리스 게이트와 별도 배포 승인이 확보된 뒤에만 다음을 쓴다. 지금은 실행하지 않는다. 성공 후 `/opt/seoul-dashboard.previous`에 이전 코드가 남으며 다음 업그레이드 전 관리자가 이 백업을 확인해야 한다. 이전 unit은 코드 폴더 밖 `/opt/seoul-dashboard.previous-service-unit`에 남는다. 다음 업그레이드 전에 두 백업을 함께 확인해야 한다. HTTP 준비는 최대 5회 확인하며, 그 후 성공 판정은 5초간 활성 상태·동일 MainPID·매니페스트 HTTP 200을 확인하지만 장기 건전성이나 iPhone 접속을 보증하지 않으므로 배포 후 별도 확인이 필요하다.

```sh
# 일반 사용자: 최종 승인된 전체 커밋과 별도 검증한 해시를 사용한다.
/usr/bin/python3 -I deploy/export.py "$PWD" '<승인된 전체 커밋>' > /tmp/seoul-dashboard-release.tar
/usr/bin/sha256sum /tmp/seoul-dashboard-release.tar deploy/upgrade-root.sh
# 아래는 별도 배포 승인 후에만 실행한다.
sudo /usr/bin/install -d -o root -g root -m 700 /root/seoul-dashboard-release
sudo /usr/bin/install -o root -g root -m 700 deploy/upgrade-root.sh /root/seoul-dashboard-release/upgrade-root.sh
printf '%s  %s\n' '<독립 승인된 스크립트 SHA-256>' /root/seoul-dashboard-release/upgrade-root.sh | sudo /usr/bin/sha256sum -c -
sudo /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin /bin/sh /root/seoul-dashboard-release/upgrade-root.sh /tmp/seoul-dashboard-release.tar '<독립 승인된 tar SHA-256>'
```

해시 대조가 실패하면 업그레이드 명령을 실행하지 않는다. 스크립트는 tar를 한 번 읽어 해시와 내용을 확인하고 기존 DB와 방화벽 설정을 건드리지 않으며, 실패 시 이전 코드와 unit 복원을 시도한다. 복원 자체가 실패할 가능성이 있으므로 자동 복구를 보장하지 않는다.
