# 서울 서버 대시보드: API 계약 (06)

상태: **06단계 확정**(2026-11-27, 오랑이 위임 승인(추천안), 4절). 원천은 `api/openapi.yaml`(OpenAPI 3.1.0)입니다. 입력: `docs/04-functional-spec/spec.md`(04 확정), `db/schema.sql`(05 확정).

## 1. Operation 목록

| ID | 요청 | 무엇 | SPEC | 응답 |
| --- | --- | --- | --- | --- |
| API-001 | `GET /api/summary` | 상태 요약, 현재값 카드, 열린 경고 | SPEC-001, 002, 005, 019 | 200, 421, 503, default |
| API-002 | `GET /api/metrics?range&group` | 호스트 추이 | SPEC-010, 013, 016 | 200, 400, 421, 503, default |
| API-003 | `GET /api/usage?range&sort` | 작업공간별 자원 순위 | SPEC-011, 014 | 200, 400, 421, 503, default |
| API-004 | `GET /api/usage/{bucketId}?range` | 버킷 하나의 추이 | SPEC-014 | 200, 400, 404, 421, 503, default |
| API-005 | `GET /api/disk` | 디스크 현재값, 소진 예상, 무엇이 쓰나, 마지막 서버 정리 | SPEC-007, 008, 015, 018 | 200, 421, 503, default |
| API-006 | `GET /api/alerts?state&limit` | 열린 경고와 지난 90일 이력 | SPEC-003~006 | 200, 400, 421, 503, default |
| API-007 | `GET /api/services/failed` | 실패한 systemd 서비스 | SPEC-017 | 200, 421, 503, default |
| API-008 | `GET /api/projects` | 프로젝트 목록, 귀속 불명 그룹 | SPEC-020, 021 | 200, 421, 503, default |
| API-009 | `GET /api/projects/{repoId}` | 프로젝트 풋프린트 | SPEC-021, 022 | 200, 400, 404, 421, 503, default |
| API-010 | `GET /api/bots` | 봇 목록, 연결 프로젝트 | SPEC-022 | 200, 421, 503, default |
| API-011 | `GET /api/browse/{rootId}?path` | 폴더 목록 | SPEC-030 | 200, 400, 404, 421, 503, default |
| API-012 | `GET /api/preview/{rootId}?path` | 파일 미리보기 | SPEC-031 | 200, 400, 404, 421, 503, default |
| API-013 | `GET /api/image/{rootId}?path` | 이미지 바이트(`<img>` 전용) | SPEC-031 | 200, 400, 404, 415, 421, 503, default |
| API-014 | `GET /api/collector` | 수집 작업 상태, 수집기 자신의 자원 | SPEC-019 | 200, 421, 503, default |

API가 없는 SPEC: SPEC-012(집계·삭제, 수집기 안 작업). SPEC-032(GET·HEAD만, 그 밖은 405)·SPEC-040·041(바인딩·방화벽·Host 확인)은 모든 operation에 걸리는 규칙이라 `info.description`과 421 응답에 적었습니다.

## 2. 결정 (DEC)

| ID | 결정 | 이유 |
| --- | --- | --- |
| DEC-06-1 | 없는 경로·제외 경로·루트 밖 경로는 모두 같은 404 `path_unavailable` | 제외한 파일이 있는지도 알리지 않기(SPEC-030) |
| DEC-06-2 | 미리보기 상한 초과·바이너리는 200 `kind: none`과 이유 | 파일이 있다는 것 자체는 정상 응답, 화면이 이름·크기를 보임(REQ-013) |
| DEC-06-3 | 수집기가 멈춘 상태는 200 `status: unknown` | 오래된 값과 그 시각을 같이 보여야 함(REQ-067) |
| DEC-06-4 | DB가 아직 없거나 열 수 없으면 503 `data_not_ready`와 `Retry-After` | 설치 직후와 잠금 |
| DEC-06-5 | 입력 오류는 400 하나(422 쓰지 않음) | 몸체가 있는 요청이 없음 |

401·403·409는 어느 operation에도 없고, 각 operation의 `x-corthex.omit`에 이유를 적었습니다(로그인 없음, 보는 사람 한 명, 읽기 전용).

## 3. 검사 결과

- operation 14개 모두 API ID와 SPEC ID가 있습니다. ID 중복 없음.
- 응답 표(200, 400, 401, 403, 404, 409, default)를 operation마다 응답으로 두거나 `omit`에 이유를 적었습니다. 0 errors.
- JSON 응답 예시마다 그 스키마로 검증(Python `jsonschema` 4.10.3, Draft 2020-12): 0 errors. 검증기가 잘못된 예시를 잡는지 따로 넣어 확인했습니다.
- 오류 응답은 모두 Problem 모양(`application/problem+json`)이고, 예시의 `code`는 오류 목록에 있으며 상태 번호가 같습니다.
- 요청 값마다 한계를 적었습니다(`enum`, `maxLength`, `pattern`, `minimum`·`maximum`). 경로 매개변수 `path`는 `..` 조각·NUL·앞의 `/`를 패턴으로 막습니다.
- 확인하지 못한 것: Prism 모의 서버와 Schemathesis 계약 시험(이 서버에 Node.js가 없어 돌리지 않음). 11단계 개발 환경에서 돌립니다.
- 이전 계약이 없어 깨지는 변경 목록은 없습니다.

## 4. 체크포인트 기록 (2026-11-27)

오랑이 위임 승인(추천안). 근거: 사용자님 위임 "추천 모두 승인"(2026-11-23), "DDD랑 목업때만"(2026-11-27), 05~08 진행 방식 오랑이 지시(2026-11-27, 외주가 전달). 질문과 추천안:

1. 계약 확정: operation 14개와 응답 → 추천 "이대로"
2. DEC-06-1~5 → 추천 "이대로"

01·02 승인 항목을 바꾸지 않고, 삭제·배포·병합·외부 발송에 닿지 않습니다.
