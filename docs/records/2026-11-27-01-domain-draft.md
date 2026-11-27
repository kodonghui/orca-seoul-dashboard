# 진행 기록 · 2026-11-27 · 01 도메인 설계 초안

- 한 일: 저장소를 CORTHEX 프로젝트로 등록(`.corthex/project.json`, 이 기기의 `~/.corthex/projects.json`)하고, 서울 서버를 읽기만 해서 01단계 도메인 설계 초안 `docs/01-domain/domain.md`를 one-pass draft로 썼습니다.
- 왜: 외주가 지시(2026-11-27, 작업 task_b39d68ec7006) "stage 01만 하고 DDD 문서가 나오면 멈추고 보고".
- 결과: 컨텍스트 5개(CTX-001~005, core 3·supporting 1·generic 1), 용어 36개(TERM-001~036), 핫스팟 14개(H-01~14), 결정 질문 4개, 경고 기준 제안 표.
- 확인한 것: 서버 명령 출력(2절 출처 열), `diagram-check.py` 0 findings, `term-check.py` "No coined words found."
- 확인하지 못한 것: 도쿄 서버 성능 문제의 원인, 경고 기준 숫자의 외부 1차 출처(이 서버 측정값만 근거), root 권한이 필요한 값(nftables 실제 적용 규칙, 다른 사용자 프로세스의 cwd).
- 주의: 조사 중 프로세스 환경변수를 읽다가 토큰 값이 세션 출력에 한 번 나왔습니다. 파일·기록·메시지에는 적지 않았고, 설계에 "environ을 읽지 않는다" 규칙으로 넣었습니다.
- 사람 검토: 아직 없음. 체크포인트 1~3을 한 번에 사용자님께 요청할 예정. 보드 편집 0, 댓글 0.
- 다음 행동: 사용자님이 결정 질문 1~4와 H-08(노트북 기기)에 답하면 문서에 반영하고 체크포인트 통과를 기록. 그 전에는 02단계로 가지 않음.

# 진행 기록 · 2026-11-27 20:15 KST · 체크포인트 답 반영과 NEXUS 올리기 시도

- 한 일: 사용자님 답 1~4(외주가 전달, 항목 #223)를 `domain.md` 3절 체크포인트 기록과 7절 핫스팟·결정 질문에 그대로 옮겼습니다. 답 5("넥서스로 작업해 넥서스 안들어가지면 대기해봐")에 따라 `.corthex/project.json`에 `on_nexus: true`, 01단계 human view `nexus`를 적고, 이 기기 프로필 `nexus.push`에 이 프로젝트를 더했습니다. 단계 기록 `.corthex/stages.json`은 `in_progress`입니다.
- 결과: NEXUS에는 올리지 못했습니다. 막힌 것 두 가지:
  1. 이 세션에 NEXUS 서비스 토큰 환경변수 `CORTHEX_NEXUS_CLIENT_ID`, `CORTHEX_NEXUS_CLIENT_SECRET`이 없습니다(`hub.py can-send`: `can_send: false`). 사용자님 설정이라 제가 넣지 않습니다.
  2. NEXUS는 기본 브랜치(main)의 문서로 DDD 보드를 그리는데, 이 문서는 아직 PR #1 브랜치에만 있습니다. `push --dry-run`의 `pictures`가 비어 있습니다. 병합은 사용자님 승인 사항입니다.
- 확인한 것: `https://nexus.corthex-hq.com/`은 200, 프로젝트 주소는 403(로그인 필요로 보임); dry-run 요약 항목 41개(CTX 5, TERM 36), 오류 0.
- 체크포인트: 통과 아님. 답은 질문에 대한 답이고, 통과는 사용자님이 NEXUS에서 합니다.
- 다음 행동: 토큰을 넣은 세션과 PR #1 병합 승인이 있으면 `push --dry-run`을 보여 드린 뒤 첫 업로드(`--first`, GitHub Actions 설정 포함)를 사용자님께 묻고 올립니다. 그 전에는 대기합니다.
