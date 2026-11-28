# 배포 직전 계획 · 2026-11-27

상태: 릴리스 게이트 미통과. PR 병합과 서비스 설치는 하지 않았다. 먼저 PR #4·#5 검토와 병합에 대한 사용자님 승인을 받고, 남은 TC와 독립 재검토를 마쳐야 한다. 이 문서는 배포 승인이 아니다.

추천은 시스템 systemd와 nftables다. 사용자 systemd만으로는 기기별 nftables 제한에 필요한 root 권한을 없앨 수 없다. 서버의 기존 :8787 서비스와 방화벽 표는 대상이 아니다.

## 승인된 내용의 별도 확인과 root 복사

이전의 `sudo ./deploy/install-root.sh` 방식은 사용하지 않는다. 작업공간은 orca가 바꿀 수 있으므로 root가 거기서 스크립트·Git 설정·Python 모듈을 실행하면 안 된다. 검토자는 최종 병합 커밋을 신뢰할 수 있는 별도 저장소에서 확인하고, 아래 세 스크립트와 릴리스 tar의 SHA-256을 독립적으로 재현·검토하여 사용자님께 승인받는다. 작업공간에서 방금 계산한 값만으로 승인된 값이라고 판단하면 안 된다. 다음 작업은 배포 및 병합 승인과 릴리스 게이트 통과 뒤에만 수행한다.

```sh
# 승인된 전체 40자리 커밋을 직접 넣는다. 일반 orca 권한으로 실행한다.
APPROVED_COMMIT='<승인된 전체 커밋>'
/usr/bin/python3 -I deploy/export.py "$PWD" "$APPROVED_COMMIT" > /tmp/seoul-dashboard-release.tar
/usr/bin/sha256sum /tmp/seoul-dashboard-release.tar deploy/install-root.sh deploy/promote-root.sh deploy/rollback-root.sh
```

내보내기는 추적된 커밋의 blob만 읽고 변경된 작업 파일이나 Git 필터를 넣지 않는다. 최종 커밋과 네 해시가 독립 검토의 승인값과 같은지 비교한다. 해시 검증값은 아래 명령에 승인된 값을 직접 넣는다. 각 `sha256sum -c`가 성공하지 않으면 **root 스크립트를 실행하지 않는다**.

```sh
sudo /usr/bin/install -d -o root -g root -m 700 /root/seoul-dashboard-release
sudo /usr/bin/install -o root -g root -m 700 deploy/install-root.sh /root/seoul-dashboard-release/install-root.sh
sudo /usr/bin/install -o root -g root -m 700 deploy/promote-root.sh /root/seoul-dashboard-release/promote-root.sh
sudo /usr/bin/install -o root -g root -m 700 deploy/rollback-root.sh /root/seoul-dashboard-release/rollback-root.sh
printf '%s  %s\n' '<승인된 install SHA-256>' /root/seoul-dashboard-release/install-root.sh | sudo /usr/bin/sha256sum -c -
printf '%s  %s\n' '<승인된 promote SHA-256>' /root/seoul-dashboard-release/promote-root.sh | sudo /usr/bin/sha256sum -c -
printf '%s  %s\n' '<승인된 rollback SHA-256>' /root/seoul-dashboard-release/rollback-root.sh | sudo /usr/bin/sha256sum -c -
```

세 주소는 2026-11-27 확인값이며 배포 직전에 다시 대조한다. 설치 스크립트도 이름과 주소를 대조한다. tar는 root 소유 임시 폴더에서 승인된 해시를 다시 검증하고 일반 파일만 펼친다. root는 Git이나 작업공간의 Python 파일을 실행하지 않는다. 코드와 설정은 root 소유 `/opt/seoul-dashboard`, `/etc/seoul-dashboard`에 두며 DB 폴더는 orca 권한으로 만든다.

```sh
sudo /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin /bin/sh /root/seoul-dashboard-release/install-root.sh --first-device /tmp/seoul-dashboard-release.tar '<승인된 tar SHA-256>' {폰-tailscale-IP} {노트북-tailscale-IP} {학원컴-tailscale-IP}
```

첫 기기 성공 신호는 30분 안에 아이폰에서 상태 표본이 1분 간격으로 두 번 갱신되고 허용 작업공간을 읽기 전용으로 열며, 나머지 기기와 허용 밖 기기는 접속하지 못하는 것이다. 이 신호와 기한은 실행 전 사용자님 확인이 필요하다. 실패하거나 기한을 넘기면 확대하지 않고 아래 복구를 실행한다. 앱 자체도 허용 주소를 확인하고 첫 기기 단계에서는 아이폰만 허용한다.

첫 기기 검증 성공 후 사용자님이 세 기기 확대를 승인한 뒤에만 다음 명령을 실행한다. 확대 스크립트는 세 주소와 Tailscale 이름을 다시 비교하고 nftables 규칙을 한 트랜잭션으로 교체한다.

```sh
sudo /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin /bin/sh /root/seoul-dashboard-release/promote-root.sh {폰-tailscale-IP} {노트북-tailscale-IP} {학원컴-tailscale-IP}
```

확대 직후 나머지 두 기기 접속과 허용 밖 기기·공인 주소의 차단을 확인한다. 실패하면 다음 복구를 실행한다. DB는 남기고 root 소유 코드와 설정은 `/var/lib/seoul-dashboard-backups/rollback.*`로 옮기므로 조사와 재설치가 가능하다.

```sh
sudo /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin /bin/sh /root/seoul-dashboard-release/rollback-root.sh
```

실제 root 설치, 신호 중단 복구, 첫 기기 제한, 확대와 되돌리기는 아직 실행하지 않았다. `sudo -n true`는 실패하므로 실제 실행에는 root 인증이 필요하다. TC-311·TC-312와 실제 iPhone Safari·Windows 확인은 미실행이다.
