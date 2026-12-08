# 개발 규칙

코드 실행, 테스트, 패키지 설치는 반드시 이 작업공간에서 `./dev run <명령>`으로 컨테이너 안에서 수행한다. SQLite 시험 DB는 임시 경로에 만들고 운영 DB와 운영 서비스를 사용하거나 변경하지 않는다.

`git`, `gh`, `orca`는 호스트에서 실행한다.

기본 테스트: `./dev run setpriv --reuid=65534 --regid=65534 --clear-groups python3 -B -m unittest discover -s tests -v`.

예외: `tests/browser_walk.mjs`는 Orca CLI와 실제 카탈로그가 필요하므로 서버에서 실행한다. 서버에서 확인한 Node와 Chromium 경로로는 `SEOUL_DEV_HOST=1 CHROME_BIN=/home/orca/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome /home/orca/.local/opt/node/bin/node tests/browser_walk.mjs`를 사용한다. 이 명령은 브라우저 실행에 필요한 공유 라이브러리와 글꼴 환경이 준비되어 있어야 한다.
