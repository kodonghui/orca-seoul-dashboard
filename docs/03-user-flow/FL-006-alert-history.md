# FL-006 지난 경고와 실패한 서비스 보기

Serves: REQ-046, REQ-030, REQ-041

Screens: SCR-009, SCR-002 (07단계 사이트맵)

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  A([경고 화면 열기]) e1@--> B[열린 경고<br/>등급·시작·지금 값]
  DB[(대시보드 DB)] e2@==> B
  B e3@--> C[지난 90일 경고 이력<br/>발생·해소·최고값<br/>REQ-046]
  C e4@--> D{이력이 있나?}
  D e5@-->|없음| E[경고 없음 표시]
  D e6@-->|있음| F[경고 하나 누르기<br/>그 구간 추이<br/>FL-003]
  B e7@--> G[실패한 systemd 서비스<br/>목록<br/>REQ-030]
  G e8@--> H{실패 서비스가<br/>있나?}
  H e9@-->|없음| I[없음 표시]
  H e10@-->|있음| J[이름·실패 시각만<br/>경고는 열지 않음]
  E e11@--> Z([끝])
  F e12@--> Z
  I e13@--> Z
  J e14@--> Z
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
  class B,E,F,G,I,J,COL proc
  class C proc
  class C key
  class D,H decide
  class DB store
  class ew write
  class e1,e3,e4,e5,e6,e7,e8,e9,e10,e11,e12,e13,e14 pass
  class e2 read
```

| 모양 | 뜻 |
| --- | --- |
| 둥근 끝 상자 | 흐름의 시작이나 끝 |
| 사각형 | 한 단계(화면이 보여 주는 것 또는 사용자님 동작) |
| 마름모 | 갈림길, 가지마다 이름 |
| 원통 | 저장소(대시보드 DB) |
| 굵은 빨간 테두리 | 이 흐름의 핵심 단계 |
| 회색 선 / 파란 굵은 선 / 주황 굵은 선 | 넘김 / 저장소에서 읽기 / 저장소에 쓰기 |

- systemd 실패 경고(REQ-047)는 다음 버전으로 미뤘으므로 실패 서비스는 목록에만 나옵니다.
