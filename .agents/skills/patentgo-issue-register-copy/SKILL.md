---
name: patentgo-issue-register-copy
description: "특허로에서 특허·실용신안 등록원부 사본을 신청하고 수령 ZIP(다건) 또는 PDF(단건)를 검증·배포한다. 등록원부 누락·일괄 발급·재다운로드에 사용하며 특허본문·특허증에는 사용하지 않는다."
---

# 특허로 등록원부 발급

프로젝트 `AGENTS.md`와 로컬 설정을 따른다. 후보가 있을 때만 [등록원부 절차](references/patent-portal-workflow.md)를 읽고 브라우저를 연다.

## 빠른 경로

1. `python scripts/document_catalog.py missing --kind 등록원부 --country KR --status 등록`으로 후보를 가져온다.
2. 후보별 `find h번호`로 현재 등록원부를 대조하고 권리자 관계를 확인한다. 후보가 없으면 종료한다.

사용자가 발급·재다운로드 대상을 지정한 경우에는 `missing` 대신 `right`로 국내 등록·권리자 관계·등록번호를 확인한다.

## 발급

1. 기본값을 확인하고 신청서당 최대 20건으로 나눠 등록번호 네 구간·대상표·총건수를 대조한다.
2. 공개 여부·수취방법·현재 수수료를 확인하고 사용자 승인 후 한 번만 제출한다.
3. 수신함에서 ZIP을 한 번 받고 `.agents/skills/patentgo-issue-register-copy/scripts/verify_delivery.py`로 무결성·등록번호별 누락/추가·PDF 헤더·SHA-256을 검증한다(단건은 PDF 1개로 도착하며 같은 스크립트가 처리한다). ZIP은 사용자가 미리 풀지 않는다.
4. 원본 ZIP·검증 JSON을 보존하고 성공 PDF만 발급일 기반 표준 이름으로 배포한 뒤 카탈로그를 갱신한다.

## 중단·보고

재시도·사용자 인계·보고는 `AGENTS.md` 공통 규칙을 적용한다. 제출 여부가 불명확하면 접수 내역부터 확인하고, 등록번호별 누락·추가·비정상 PDF를 결과에 포함한다.
