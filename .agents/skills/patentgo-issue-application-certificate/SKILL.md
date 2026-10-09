---
name: patentgo-issue-application-certificate
description: "특허로에서 미등록 국내·PCT 출원의 출원사실증명원을 신청·검증·배포한다. 출원증 누락분과 증명서수신함 다운로드에 사용하며 등록·종결·해외관청 사건이나 출원원본에는 사용하지 않는다."
---

# 특허로 출원사실증명 발급

프로젝트 `AGENTS.md`와 로컬 설정을 따른다. 후보가 있을 때만 [출원사실증명 절차](references/application-certificate-workflow.md)를 읽고 브라우저를 연다.

## 빠른 경로

1. `python scripts/document_catalog.py missing --kind 출원증 --country KR --country PCT --status 출원`으로 후보를 한 번에 가져온다.
2. 후보별 `find h번호`로 정식 출원사실증명원이 없는지 확인한다. 후보가 없으면 종료한다.

사용자가 특정 출원을 지정한 경우에는 `missing` 대신 `right`로 현재 상태와 번호를 확인한다.

## 발급

1. 특허로 `출원사실증명신청`에서 국내는 `출원`, PCT는 `PCT출원번호`를 선택하고 실제 키 입력값·대상표를 대조한다.
2. 사건별 1부·확인용·온라인수령과 현재 수수료를 확인한 뒤 사용자 승인 후 한 번만 제출한다.
3. 신청결과와 증명서수신함의 접수·발송번호에 연결된 PDF/ZIP을 한 번 수령한다.
4. `scripts/verify_application_certificate.py`로 번호·신청인·발급정보·SHA-256을 검증한다. `visual_review_required`이거나 필수 텍스트를 확인하지 못한 파일만 렌더링한다.
5. `AGENTS.md`의 표준 파일명으로 배포하고 원본·검증 JSON을 보존한 뒤 카탈로그를 갱신한다. 대장·스냅샷은 묶음 최신화가 요청된 경우에만 바꾼다.

## 제외·중단

- 출원원본·출원번호통지서·전자접수증은 출원증을 대체하지 않는다.
- KR·PCT 이외 해외 출원증은 해당국 관청 또는 현지대리인을 통해 확보한다.
- 재시도·사용자 인계·보고는 `AGENTS.md` 공통 규칙을 적용한다. 제출 응답이 불명확하면 신청결과조회부터 확인한다.
