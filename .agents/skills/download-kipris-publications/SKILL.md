---
name: download-kipris-publications
description: "KIPRIS의 국내 등록·공개 공보 PDF를 검증해 특허본문으로 배포한다. 공고전문 교체·공개전문 누락 정리에 사용하며 미공개 출원, 특허증, 등록원부, 상태 최신화에는 사용하지 않는다."
---

# KIPRIS 공개공보 다운로드

프로젝트 `AGENTS.md`와 로컬 설정을 따른다. 로컬 조회만 할 때는 아래 빠른 경로로 끝내고, 실제 다운로드가 필요할 때만 [KIPRIS 절차](references/kipris-publication-workflow.md)를 읽는다.

## 빠른 경로

1. `python scripts/document_catalog.py missing --kind 특허본문 --country KR --status 등록 --status 출원`으로 현재 유효 후보를 한 번에 가져온다.
2. 후보별 `find h번호`로 현재 정본을 대조한다. 추가 상세값이 필요할 때만 `right h번호`, 그래도 없을 때만 `current-ledger`를 사용한다.
3. 검증된 정본이 이미 있으면 재다운로드하지 않는다. 후보가 없으면 브라우저를 열지 않고 종료한다.

사용자가 h번호·식별번호를 지정하거나 교체를 요청한 경우에는 `missing` 대신 `right`로 그 대상만 확인한다.

## 다운로드

1. 프로젝트 `AGENTS.md`의 특허본문 정본 기준으로 공고전문·공개전문·출원원본을 구분한다.
2. 출원번호로 한 번 검색하고 번호가 정확히 일치하는 공식 결과만 다운로드한다.
3. 이 스킬 폴더의 `scripts/verify_publication_pdf.py`로 문서종류·식별번호·페이지·SHA-256을 검증한다. 텍스트 추출이나 표제 확인이 실패한 파일만 첫 페이지를 렌더링한다.
4. 성공본만 표준 파일명으로 배포하고 원본·검증 JSON은 증빙 폴더에 둔 뒤 카탈로그를 갱신한다.

## 중단·보고

재시도·사용자 인계·결과 보고는 `AGENTS.md` 공통 규칙을 적용한다. KIPRIS 결과가 없으면 검색어 변형을 반복하지 않고, 공식 PDF 저장만 사용자가 하는 편이 빠르면 그 단계만 요청한 뒤 검증부터 재개한다.
