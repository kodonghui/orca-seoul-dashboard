# FL-007 수집기의 주기 작업 (시스템 흐름)

Serves: REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-028, REQ-029, REQ-030, REQ-032, REQ-040, REQ-041, REQ-042, REQ-043, REQ-008, REQ-063

Screens: SCR-010(수집 상태 표시만) (07단계 사이트맵)

사용자님 동작이 아니라 수집기가 정해진 간격으로 하는 일입니다. 화면이 보여 주는 값이 어디서 오는지 04단계 SPEC과 05단계 표가 이 흐름을 따릅니다.

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  subgraph L1["① 1분마다"]
    A1([타이머]) e1@--> A2[호스트 표본 읽기<br/>/proc·PSI·statvfs<br/>네트워크<br/>REQ-020·029]
    A2 e2@--> A3[프로세스 cwd로<br/>작업공간 귀속<br/>environ 안 읽음<br/>REQ-021·022·023]
    A3 e3@--> A4[경고 규칙 평가<br/>REQ-040·041·042]
  end
  subgraph L2["② 5분·30분마다"]
    B1([타이머]) e4@--> B2[Orca 목록 갱신<br/>5분, REQ-008]
    B2 e5@--> B3[실패 서비스·<br/>정리 기록 읽기<br/>5분, REQ-030·032]
    B1 e6@--> B4[폴더 크기 측정<br/>30분, 낮은 I/O<br/>REQ-025]
  end
  subgraph L3["③ 1시간·1일마다"]
    C1([타이머]) e7@--> C2[1시간 평균·최대<br/>집계, REQ-024]
    C2 e8@--> C3[소진 예상일<br/>다시 계산<br/>REQ-043]
    C1 e9@--> C4[보관 기간 지난<br/>표본 지우기<br/>1일, REQ-024]
  end
  DB[(대시보드 DB)]
  A2 e10@==> DB
  A3 e11@==> DB
  A4 e12@==> DB
  B2 e13@==> DB
  B3 e14@==> DB
  B4 e15@==> DB
  DB e16@==> C2
  C2 e17@==> DB
  C3 e18@==> DB
  C4 e19@==>|delete| DB
  A2 e20@-->|읽기 실패| A5([빈 구간으로 남김<br/>REQ-027])
  %% legend: below
  classDef term fill:#e7f5ff,stroke:#1c7ed6,color:#212529
  classDef proc fill:#f8f9fa,stroke:#495057,color:#212529
  classDef decide fill:#f3f0ff,stroke:#7048e8,color:#212529
  classDef store fill:#e6fcf5,stroke:#0c8599,color:#212529
  classDef key stroke:#e03131,stroke-width:4px
  classDef pass stroke:#868e96,stroke-width:1.5px
  classDef read stroke:#1971c2,stroke-width:3px
  classDef write stroke:#e8590c,stroke-width:3px
  class A1,B1,C1,A5 term
  class A2,A4,B2,B3,B4,C2,C3,C4 proc
  class A3 proc
  class A3 key
  class DB store
  class e1,e2,e3,e4,e5,e6,e7,e8,e9,e20 pass
  class e10,e11,e12,e13,e14,e15,e17,e18,e19 write
  class e16 read
```

| 모양 | 뜻 |
| --- | --- |
| 둥근 끝 상자 | 흐름의 시작이나 끝 |
| 사각형 | 한 단계(화면이 보여 주는 것 또는 사용자님 동작) |
| 마름모 | 갈림길, 가지마다 이름 |
| 원통 | 저장소(대시보드 DB) |
| 굵은 빨간 테두리 | 이 흐름의 핵심 단계 |
| 회색 선 / 파란 굵은 선 / 주황 굵은 선 | 넘김 / 저장소에서 읽기 / 저장소에 쓰기 |

- 수집기 자신의 자원 예산은 REQ-063(1시간 평균 vCPU 1개의 2% 이하, RSS 150MB 이하)입니다. 처음 실행 때 sysstat으로 지난 7일을 채우는 일(REQ-028, Could)은 한 번만 하므로 그림에서 뺐습니다.
