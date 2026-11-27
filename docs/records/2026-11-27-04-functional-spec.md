# 진행 기록 · 2026-11-27 · 04 기능 명세 초안

- 한 일: `docs/04-functional-spec/spec.md`에 SPEC 26줄(상태 판정·경고 8, 자원 수집 10, 카탈로그 3, 파일 열람 3, 접속 통제 2)과 경우의 종류 점검표를 썼습니다.
- 결과: functional Must REQ마다 SPEC이 있습니다. 요구사항에 직접 없는 보안 동작 SPEC-041(Host 이름 확인, DNS rebinding 막기)을 명세에 더했습니다. AI 호출은 없습니다.
- 확인한 것: `term-check.py` "No coined words found.". 포트 8790이 지금 비어 있음(`ss -ltn`, 87xx~89xx에서는 8787만 사용 중).
- 체크포인트: 04단계 명세 확정 대기(외주가에게 ask).
- 다음 행동: 답을 받으면 05 ERD.
