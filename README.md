# orca-seoul-dashboard

서울 서버(corthex-seoul)의 프로젝트 폴더와 CPU·메모리·디스크를 보는 읽기 전용 대시보드. Tailscale 안에서만 열립니다.

진행: /corthex 단계(DDD → … → 목업 → 구현).

서버에서 사용하는 실제 주소와 허용 기기 값은 `/etc/seoul-dashboard/config.toml`에서 관리합니다.

개발 컨테이너는 악성 코드에 대한 완전한 격리 장치가 아니다. 없던 최상위 단일 설정 파일은 생성될 수 있고 Git 무시 규칙에 따라 보이지 않을 수 있으며, 추적되는 실행기와 Compose 파일은 수정 가능하므로 git diff를 확인해야 한다. 하위 폴더의 중첩 Git 저장소는 루트 git status에 안 보일 수 있으므로 모르는 하위 저장소에서 호스트 Git을 실행하지 않는다.
