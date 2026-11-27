# FL-002 디스크를 늘려야 하는지 판단하기

Serves: REQ-043, REQ-044, REQ-026, REQ-020, REQ-005, REQ-006, REQ-032, REQ-033

Screens: SCR-004, SCR-005, SCR-006 (07단계 사이트맵)

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  A([디스크 카드 누르기]) e1@--> B[사용률·여유·inode<br/>REQ-020]
  DB[(대시보드 DB)] e2@==> B
  B e3@--> C{지난 디스크 기록이<br/>3일 이상?}
  C e4@-->|아니오| D[소진 예상일<br/>판단 보류<br/>REQ-044]
  C e5@-->|예| E{7일 추세가<br/>늘고 있나?}
  E e6@-->|아니오| F[늘지 않음<br/>REQ-044]
  E e7@-->|예| G[90% 도달 예상일<br/>REQ-043]
  D e8@--> H[무엇이 쓰나 내역<br/>작업공간·봇·대화 기록<br/>/tmp·시스템<br/>REQ-026]
  F e9@--> H
  G e10@--> H
  H e11@--> I[마지막 서버 정리<br/>시각·지운 양<br/>REQ-032·033]
  I e12@--> J{큰 항목이<br/>프로젝트인가?}
  J e13@-->|예| K[프로젝트 풋프린트로<br/>FL-004]
  J e14@-->|귀속 불명·시스템| L[크기만 보기<br/>REQ-006]
  K e15@--> Z([판단 끝])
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
  class B,D,F,G,I,K,L,COL proc
  class H proc
  class H,G key
  class C,E,J decide
  class DB store
  class ew write
  class e1,e3,e4,e5,e6,e7,e8,e9,e10,e11,e12,e13,e14,e15,e16 pass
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

- 실패 경로: 기록이 짧으면 "판단 보류", 줄거나 그대로면 "늘지 않음"(REQ-044). 폴더 크기 측정이 실패한 항목은 마지막 측정값과 측정 시각을 같이 보입니다(04단계 SPEC). 실제 삭제한 정리 기록(`apply: true`)이 없으면 "아직 실제 정리 없음"(REQ-033).
