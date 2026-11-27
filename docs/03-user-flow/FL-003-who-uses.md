# FL-003 무엇이 CPU·메모리를 쓰는지 보기

Serves: REQ-021, REQ-022, REQ-024, REQ-027, REQ-029, REQ-031, REQ-009, REQ-066

Screens: SCR-002, SCR-003 (07단계 사이트맵)

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  A([자원 화면 열기]) e1@--> B[기간 고르기<br/>1시간·24시간<br/>7일·14일·90일]
  B e2@--> C[호스트 추이 그래프<br/>CPU·메모리·PSI<br/>네트워크<br/>REQ-024·029]
  DB[(대시보드 DB)] e3@==> C
  C e4@--> D{기간이<br/>14일 넘나?}
  D e5@-->|예| E[1시간 평균·최대로<br/>보이기]
  D e6@-->|아니오| F[1분 값 또는<br/>10분 평균으로 보이기]
  E e7@--> G{빠진 구간이<br/>있나?}
  F e8@--> G
  G e9@-->|있음| H[빈 구간으로 표시<br/>REQ-027]
  G e10@-->|없음| I[작업공간별 순위<br/>CPU·메모리<br/>REQ-021·022]
  H e11@--> I
  I e12@--> J[봇·작업공간 하나 누르기]
  J e13@--> K[그 작업공간 추이<br/>사라진 작업공간 포함<br/>REQ-009]
  I e14@--> L[Orca 공통·시스템·<br/>수집기 자신<br/>REQ-031]
  K e15@--> Z([끝])
  L e16@--> Z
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
  class A,Z term
  class B,C,E,F,H,J,K,L,COL proc
  class I proc
  class I key
  class D,G decide
  class DB store
  class ew write
  class e1,e2,e4,e5,e6,e7,e8,e9,e10,e11,e12,e13,e14,e15,e16 pass
  class e3 read
```

| 모양 | 뜻 |
| --- | --- |
| 둥근 끝 상자 | 흐름의 시작이나 끝 |
| 사각형 | 한 단계(화면이 보여 주는 것 또는 사용자님 동작) |
| 마름모 | 갈림길, 가지마다 이름 |
| 원통 | 저장소(대시보드 DB) |
| 굵은 빨간 테두리 | 이 흐름의 핵심 단계 |
| 회색 선 / 파란 굵은 선 / 주황 굵은 선 | 넘김 / 저장소에서 읽기 / 저장소에 쓰기 |

- 작업공간별 메모리는 RSS 합이라 합이 호스트 사용량보다 클 수 있고, 화면에 그렇게 밝힙니다(domain.md CTX-003 규칙).
