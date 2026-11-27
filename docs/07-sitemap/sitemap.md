# 서울 서버 대시보드: 사이트맵 (07)

원천: [sitemap.yaml](sitemap.yaml). 아래 그림과 표는 YAML에서 그렸습니다(2026-11-27 22:26 KST). 슬라이드를 포함한 세 보기는 [sitemap.html](sitemap.html)에 있습니다.

## 보드

```mermaid
---
config:
  flowchart:
    wrappingWidth: 240
---
flowchart TD
  %% grammar: structure
  SCR001["SCR-001<br/>상태<br/>/ · 탭"]
  SCR002["SCR-002<br/>자원<br/>/resources · 탭"]
  SCR003["SCR-003<br/>자원 상세<br/>/resources/:bucketId"]
  SCR004["SCR-004<br/>디스크<br/>/disk · 탭"]
  SCR005["SCR-005<br/>프로젝트<br/>/projects · 탭"]
  SCR006["SCR-006<br/>프로젝트 풋프린트<br/>/projects/:repoId"]
  SCR007["SCR-007<br/>폴더 보기<br/>/browse/:rootId"]
  SCR008["SCR-008<br/>파일 미리보기<br/>/file/:rootId"]
  SCR009["SCR-009<br/>경고<br/>/alerts · 탭"]
  SCR010["SCR-010<br/>수집기 상태<br/>/collector"]
  SCR001 --> SCR002
  SCR002 --> SCR003
  SCR001 --> SCR004
  SCR001 --> SCR005
  SCR005 --> SCR006
  SCR005 --> SCR007
  SCR007 --> SCR008
  SCR001 --> SCR009
  SCR001 --> SCR010
```

## 목록

| ID | 화면 | 경로 | 접근 | 탭 | 흐름 | API |
| --- | --- | --- | --- | --- | --- | --- |
| SCR-001 | 상태 | `/` | 허용 기기 3대 | 예 | FL-001 | API-001 |
| SCR-002 | 　자원 | `/resources` | 허용 기기 3대 | 예 | FL-003 | API-002, API-003 |
| SCR-003 | 　　자원 상세 | `/resources/:bucketId` | 허용 기기 3대 |  | FL-003 | API-004 |
| SCR-004 | 　디스크 | `/disk` | 허용 기기 3대 | 예 | FL-002 | API-005 |
| SCR-005 | 　프로젝트 | `/projects` | 허용 기기 3대 | 예 | FL-004, FL-002 | API-008, API-010 |
| SCR-006 | 　　프로젝트 풋프린트 | `/projects/:repoId` | 허용 기기 3대 |  | FL-004 | API-009 |
| SCR-007 | 　　폴더 보기 | `/browse/:rootId` | 허용 기기 3대 |  | FL-005, FL-004 | API-011 |
| SCR-008 | 　　　파일 미리보기 | `/file/:rootId` | 허용 기기 3대 |  | FL-005 | API-012, API-013 |
| SCR-009 | 　경고 | `/alerts` | 허용 기기 3대 | 예 | FL-006, FL-001 | API-006, API-007 |
| SCR-010 | 　수집기 상태 | `/collector` | 허용 기기 3대 |  | FL-007, FL-001 | API-014 |
