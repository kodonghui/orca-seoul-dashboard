# FL-001 서버가 지금 괜찮은지 보기

Serves: REQ-071, REQ-045, REQ-067, REQ-040, REQ-041, REQ-042, REQ-020, REQ-050, REQ-051, REQ-052, REQ-060, REQ-061, REQ-066, REQ-068

Screens: SCR-001, SCR-009, SCR-002, SCR-010 (07단계 사이트맵)

사용자님이 휴대폰이나 노트북으로 대시보드를 열어 한 줄 판정과 현재값을 봅니다. 지원 브라우저에서 홈 화면에 추가하고 아이콘을 눌러 같은 `/`에 진입할 수 있습니다(REQ-071, 2026-11-28 승인).

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  A([대시보드 주소 열기]) e1@--> B{허용 기기에서<br/>Tailscale로?<br/>REQ-050·051}
  B e2@-->|아니오| X([연결 안 됨<br/>방화벽이 버림])
  B e3@-->|예| C[상태 요약 요청]
  DB[(대시보드 DB)] e4@==> C
  C e5@--> D{마지막 표본이<br/>3분 이내?<br/>REQ-067}
  D e6@-->|아니오| E[확인 불가 판정<br/>n분 전 값 표시]
  D e7@-->|예| F[한 줄 판정<br/>괜찮음·주의·위험<br/>REQ-045]
  F e8@--> G[CPU·메모리·디스크<br/>현재값 카드<br/>REQ-020]
  E e9@--> G
  G e10@--> H{열린 경고가<br/>있나?}
  H e11@-->|없음| Z([판단 끝])
  H e12@-->|있음| I[경고 목록<br/>규칙·등급·시작 시각<br/>REQ-040·042]
  I e13@--> J[경고를 눌러<br/>그 지표 추이 보기<br/>FL-003]
  J e14@--> Z
  C e15@-->|요청 실패| K[불러오지 못함<br/>다시 시도]
  K e16@--> C
  COL[수집기가 기록<br/>FL-007] ew@==> DB
  %% legend: below
  classDef term fill:#e7f5ff,stroke:#1c7ed6,color:#212529
  classDef proc fill:#f8f9fa,stroke:#495057,color:#212529
  classDef decide fill:#f3f0ff,stroke:#7048e8,color:#212529
  classDef store fill:#e6fcf5,stroke:#0c8599,color:#212529
  classDef key stroke:#e03131,stroke-width:4px
  classDef pass stroke:#868e96,stroke-width:1.5px
  classDef read stroke:#1971c2,stroke-width:3px
  classDef write stroke:#e8590c,stroke-width:3px
  class A,X,Z term
  class C,E,G,I,J,K,COL proc
  class F proc
  class F key
  class B,D,H decide
  class DB store
  class ew write
  class e1,e2,e3,e5,e6,e7,e8,e9,e10,e11,e12,e13,e14,e15,e16 pass
  class e4 read
```

| 모양 | 뜻 |
| --- | --- |
| 둥근 끝 상자 | 흐름의 시작이나 끝 |
| 사각형 | 한 단계(화면이 보여 주는 것 또는 사용자님 동작) |
| 마름모 | 갈림길, 가지마다 이름 |
| 원통 | 저장소(대시보드 DB) |
| 굵은 빨간 테두리 | 이 흐름의 핵심 단계 |
| 회색 선 / 파란 굵은 선 / 주황 굵은 선 | 넘김 / 저장소에서 읽기 / 저장소에 쓰기 |

- 실패 경로: 허용 기기가 아니면 대시보드는 아무 응답도 주지 않습니다(nftables가 버림, 화면 없음). 수집기가 멈추면 "확인 불가"가 되고 오래된 값으로 "괜찮음"이라 하지 않습니다(REQ-067). 요청이 실패하면 다시 시도할 수 있습니다.
- 화면은 30초마다 요약을 다시 읽습니다(04단계에서 정함).
