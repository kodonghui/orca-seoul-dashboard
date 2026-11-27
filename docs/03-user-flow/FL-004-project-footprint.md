# FL-004 프로젝트를 접으면 무엇을 떼어내는지 보기

Serves: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-016

Screens: SCR-005, SCR-006, SCR-007 (07단계 사이트맵)

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  A([프로젝트 화면 열기]) e1@--> B{보기 고르기}
  B e2@-->|프로젝트별| C[프로젝트 목록<br/>풋프린트 크기순<br/>REQ-001·005]
  B e3@-->|봇별| D[봇 목록<br/>홈 크기·연결 프로젝트<br/>REQ-002·003·004]
  DB[(대시보드 DB)] e4@==> C
  DB e5@==> D
  C e6@--> E[프로젝트 하나 누르기]
  E e7@--> F[풋프린트 경로 목록<br/>작업공간·repository.git<br/>대화 기록 크기<br/>REQ-005·016]
  F e8@--> G{보관된 작업공간<br/>펼치기?}
  G e9@-->|예| H[보관·history 보이기<br/>REQ-007]
  G e10@-->|아니오| I[경로 하나 누르기]
  H e11@--> I
  I e12@--> J[폴더 보기로<br/>FL-005]
  D e13@--> K[봇 하나 누르기]
  K e14@--> J
  C e15@--> L[귀속 불명 묶음<br/>크기만<br/>REQ-006]
  J e16@--> Z([끝])
  L e17@--> Z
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
  class C,D,E,H,I,J,K,L,COL proc
  class F proc
  class F key
  class B,G decide
  class DB store
  class ew write
  class e1,e2,e3,e6,e7,e8,e9,e10,e11,e12,e13,e14,e15,e16,e17 pass
  class e4,e5 read
```

| 모양 | 뜻 |
| --- | --- |
| 둥근 끝 상자 | 흐름의 시작이나 끝 |
| 사각형 | 한 단계(화면이 보여 주는 것 또는 사용자님 동작) |
| 마름모 | 갈림길, 가지마다 이름 |
| 원통 | 저장소(대시보드 DB) |
| 굵은 빨간 테두리 | 이 흐름의 핵심 단계 |
| 회색 선 / 파란 굵은 선 / 주황 굵은 선 | 넘김 / 저장소에서 읽기 / 저장소에 쓰기 |

- 봇이 설정 파일의 봇→프로젝트 표에 없으면 "연결 안 됨"으로 보입니다(REQ-004). 새로 생긴·사라진 작업공간은 5분 안에 반영됩니다(REQ-008).
