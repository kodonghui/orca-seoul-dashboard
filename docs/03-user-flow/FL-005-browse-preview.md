# FL-005 폴더를 보고 파일 열어 보기

Serves: REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-070

Screens: SCR-007, SCR-008 (07단계 사이트맵)

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TB
  A([폴더 열기]) e1@--> B{열람 루트 안이고<br/>밖을 가리키지 않나?<br/>REQ-015}
  B e2@-->|아니오| X[열 수 없는 경로]
  B e3@-->|예| C{대화 기록 폴더?<br/>REQ-016}
  C e4@-->|예| Y[크기만 보이기]
  C e5@-->|아니오| D[폴더 목록<br/>이름·크기·최근 변경<br/>제외 목록 숨김<br/>REQ-010·014]
  D e6@--> E{무엇을 눌렀나?}
  E e7@-->|폴더| A
  E e8@-->|파일| F{1MB 이하 텍스트·<br/>이미지인가?}
  F e9@-->|텍스트| G[텍스트 미리보기<br/>REQ-011]
  F e10@-->|이미지| H[이미지 미리보기<br/>REQ-012]
  F e11@-->|아니오| I[이름·크기·<br/>변경 시각만<br/>REQ-013]
  G e12@--> Z([끝, 바꾸기·내려받기 없음<br/>REQ-017])
  H e13@--> Z
  I e14@--> Z
  X e15@--> Z
  Y e16@--> Z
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
  class X,Y,G,H,I proc
  class D proc
  class D key
  class B,C,E,F decide
  class e1,e2,e3,e4,e5,e6,e7,e8,e9,e10,e11,e12,e13,e14,e15,e16 pass
```

| 모양 | 뜻 |
| --- | --- |
| 둥근 끝 상자 | 흐름의 시작이나 끝 |
| 사각형 | 한 단계(화면이 보여 주는 것 또는 사용자님 동작) |
| 마름모 | 갈림길, 가지마다 이름 |
| 원통 | 저장소(대시보드 DB) |
| 굵은 빨간 테두리 | 이 흐름의 핵심 단계 |
| 회색 선 / 파란 굵은 선 / 주황 굵은 선 | 넘김 / 저장소에서 읽기 / 저장소에 쓰기 |

- 제외 목록에 맞는 경로는 목록에 없으므로 누를 수 없습니다. 주소를 직접 쳐서 열면 "열 수 없는 경로"와 같은 답을 받습니다(있는지 없는지도 알리지 않음, 04단계 SPEC).
