# 기능별 검증표

[로드맵 기능표](roadmap.md#기능표)와 코드·순서가 같다. **확인**은 제공 범위에 필요한 결과가 있고, **일부 확인**은 근거와 남은 확인이 함께 있으며, **근거 없음**은 적용할 결과를 찾지 못한 경우다. 검증 결과가 기대와 다르면 **실패**로 기록한다.

## 공통 검증

저장소 루트에서 `uv sync --locked` 후 실행한다. 자동 테스트는 임시 입력을 쓴다. 실제 배포 문서와 회사 증빙은 사내 기록에 보존한다.

```powershell
uv run python scripts/project_check.py setup
uv run python scripts/project_check.py public
uv run --locked python -X utf8 -m unittest discover -s tests -v
```

코드 변경은 로컬에서 `uv run --locked python -X utf8 -m unittest discover -s tests -v`로 검증한다. 외부 공개 전에는 `uv run python scripts/project_check.py public`을 실행한다. 포털과 문서 내용은 아래 기준으로 따로 대조한다.

**이번 로컬 점검**은 2026-12-02, Windows, Python 3.14.10에서 실행했다. 합성 사례는 해당 검증 절차와 연결했다. 이전 운영 기록의 실행일·버전은 출처에 남은 경우에만 적는다.

## A. 현황과 마감

| 코드 | 기능 | 재현 방법과 통과 기준 | 최근 근거 | 상태와 빈틈 |
| --- | --- | --- | --- | --- |
| A1 | 국내 특허·PCT 현황 갱신 | 로그인된 특허로에서 [전체 기간 조회](../.agents/skills/update-patent-ledger/references/patentgo-runbook.md) 후 포털 건수·번호를 수집본과 대조한다. 새 대장과 스냅샷의 건수·중복·상태 충돌 및 과거 권리 보존을 확인한다. | [화면 참조](patentgo-site.md#조회-화면-사용법)에 목록과 XLS 저장 결과가 있다. 특허/실용·디자인 메뉴는 화면에서 확인했다. 실행일·버전 기록 없음. | 일부 확인 · 조회부터 새 대장 지정까지 연속 실행 근거 필요. 실용신안·디자인 사건의 실제 결과는 미확인. |
| A2 | 상표 현황 조회 | 같은 관련인으로 [상표 출원·심사와 등록](../.agents/skills/update-patent-ledger/references/patentgo-runbook.md)을 조회한다. 두 목록의 번호·지정류·건수와 보고가 일치해야 한다. | [현황 조회 절차](../.agents/skills/update-patent-ledger/references/patentgo-runbook.md)에 조회 결과와 상표 전용 열이 나와 있다. 실행일·버전 기록 없음. | 일부 확인 · 두 목록과 보고의 건별 대조 근거 필요. |
| A3 | 특허로 마감 점검 | [나의 할일](../.agents/skills/check-patent-deadlines/SKILL.md)에서 대상 건의 기한·금액을 읽어 정렬된 보고와 대조한다. 기한이 지난 연차는 접수 이력도 확인한다. | [화면 참조](patentgo-site.md#나의-할일-마감-확인의-시작점)에 연차 목록의 열, 납입예정일과 마감기한이 다른 사례가 있다. 실행일·버전 기록 없음. | 일부 확인 · 갱신·심사청구·우선권증명서류·통지서 대상 및 보고 전체 확인 필요. |
| A4 | 해외 권리 보조 조회 | 공개번호·출원번호로 [해외 조회](../.agents/skills/research-foreign-patents/SKILL.md)를 실행한다. 서지·패밀리·이벤트를 원문과 대조하고 결과 없음과 차단을 구분한다. | [조회 사례](../.agents/skills/research-foreign-patents/references/lessons.md)에 EP·PCT 결과 없음, 중국 법적 이벤트, PCT 국내단계와 503 중단 관찰이 있다. 실행일·버전 기록 없음. | 일부 확인 · 지원 국가별 표본에서 필드와 종료 상태 확인 필요. |
| A5 | 포털 조회값과 스냅샷 대조 | [회귀 테스트](../tests/test_compare_ledger.py)에서 사용자 지정 증빙 경로와 기한 차이 1건을 확인한다. 파일이 없으면 설정 경로를 알리고 종료해야 한다. | 이번 로컬 점검 · 합성 스냅샷으로 등록번호 접미 처리, 기한 차이와 파일 누락 테스트 통과. | 일부 확인 · 출원 상태, 등록·PCT 번호 누락과 금액 차이 검증 필요. |

## B. 공식 문서

| 코드 | 기능 | 재현 방법과 통과 기준 | 최근 근거 | 상태와 빈틈 |
| --- | --- | --- | --- | --- |
| B1 | 등록·공개 공보 확보 | 등록·공개 각 1건을 [공보 절차](../.agents/skills/download-kipris-publications/references/kipris-publication-workflow.md)로 받는다. 표제·식별번호·페이지·해시가 일치한 PDF만 배포해야 한다. | 이번 로컬 점검 · [합성 PDF](../tests/test_document_verification.py)에서 공개공보 일치 시 통과, 번호나 종류 불일치 시 실패. 공보 절차에 등록공보 다운로드 관찰이 있다(실행일·버전 기록 없음). | 일부 확인 · 등록·공개 각각의 다운로드·검증·배포 결과 및 이미지 PDF 예외 기록 필요. |
| B2 | 미공개 출원원본 확보 | [통합뷰어 절차](../.agents/skills/update-patent-ledger/references/patentgo-runbook.md#미공개-출원원본)로 사용자가 저장한 PDF의 서류명·접수번호·출원인·접수일·해시를 확인한다. | [화면 참조](patentgo-site.md#조회-화면-사용법)에 저장한 PDF의 접수번호 대조 방법과 임시명세서 표시 사례가 있다. 실행일·버전 기록 없음. | 일부 확인 · 저장 이후 필수 항목 검증과 배포까지 연결된 기록 필요. |
| B3 | 등록원부 사본 발급 | 승인된 단건 PDF·다건 ZIP의 신청 번호와 수신 파일, 등록원부 표제·번호·해시와 배포 건수를 [발급 절차](../.agents/skills/patentgo-issue-register-copy/references/patent-portal-workflow.md)로 대조한다. | [화면 참조](patentgo-site.md#증명서-발급)에 단건 사본 신청 조건과 PDF 수령 관찰이 있다. 실행일·버전 기록 없음. | 일부 확인 · 다건 ZIP과 실용신안 사본의 실제 수령·검증 필요. |
| B4 | 특허증·상표등록증 전자발급 | 승인된 특허·상표 각 1건에서 [전자등록증 절차](../.agents/skills/patentgo-issue-patent-certificate/references/patent-certificate-workflow.md)를 따라 접수·발송번호·다운로드와 PDF의 권리자·등록번호·문서 종류를 대조한다. | [화면 참조](patentgo-site.md#전자등록증-3-등록증-폴더의-특허증-원본-형식)에 재다운로드 특허증과 보관본의 해시 일치, 상표등록증 발급·수신함·PDF 관찰이 있다. 실행일·버전 기록 없음. | 일부 확인 · 두 유형의 신청부터 배포까지 연결된 건별 기록 필요. |
| B5 | 출원사실증명원 발급 | 승인된 국내·PCT 출원 각 1건을 [신청·수령](../.agents/skills/patentgo-issue-application-certificate/references/application-certificate-workflow.md)해 출원번호·신청인·발급번호·발급일·기관과 해시를 대조한다. | [발급 절차](../.agents/skills/patentgo-issue-application-certificate/references/application-certificate-workflow.md)에 국내 건의 수수료, 발급과 PDF 수령 관찰이 있다. 실행일·버전 기록 없음. | 일부 확인 · PCT 증명원 발급·수령과 배포 근거 필요. |

## C. 대장과 증빙

| 코드 | 기능 | 재현 방법과 통과 기준 | 최근 근거 | 상태와 빈틈 |
| --- | --- | --- | --- | --- |
| C1 | 대장 편집과 버전 관리 | [회귀 테스트](../tests/test_ledger_edit.py)로 겹치는 셀 편집의 미리보기와 별도 저장을 확인한다. [가드 테스트](../tests/test_document_verification.py)에서 기대값이 틀리면 원본을 보존하고 새 파일 생성을 중단해야 한다. 현재 버전 지정 시 설정과 스냅샷이 같은 파일을 가리켜야 한다. | 이번 로컬 점검 · 합성 XLSX의 미리보기·차수 파일·수식과 가드 동작 확인. 임시 배포 폴더의 `use-ledger` 실행 후 설정과 스냅샷의 파일명 일치. | 확인 · 합성 파일과 임시 설정. |
| C2 | 문서 색인과 빠른 조회 | 같은 내용을 가진 h번호 파일 2개로 [카탈로그](../scripts/document_catalog.py)의 `refresh`를 두 번 실행한다. 중복 그룹 1개, 두 번째 해시 재사용 2건, h번호 검색 일치를 확인한다. 권리 요약과 미확보 필터는 합성 스냅샷과 대조한다. | 이번 로컬 점검 · 파일 해시 2건, 재사용 2건, 중복 그룹 1개, h번호 검색 일치. 권리 요약 2건과 등록원부 미확보 KR 필터 1건 일치. | 확인 · 합성 파일과 스냅샷. |
| C3 | 배포 문서 점검과 정리 | 시험 폴더에 이름 오류, 내용 중복, 오배치 공보를 넣는다. [문서 점검](../scripts/audit_documents.py)과 정리 후 경로·해시·미확보 값이 기대와 같아야 한다. | 기록 없음. | 근거 없음 · 탐지와 정리 전후를 대조한 기록 필요. |
| C4 | 등록원부 파싱 | [파서](../scripts/parse_register.py) 결과의 연차료 이력·존속기간·청구항·이전·미반영 접수를 원부 표본과 대조한다. | 파서 결과 대조 기록 없음. 원부의 미반영 접수 표시 위치는 [화면 참조](patentgo-site.md#증명서-발급)에 있다. | 근거 없음 · 주요 필드와 접수 중인 연차료 표본의 파싱 검증 필요. |
| C5 | 우선일·패밀리·다음 절차 계산 | [절차 계산](../scripts/procedure_deadlines.py)에 우선권·분할·PCT 연결·미확인 입력을 넣는다. 우선일·패밀리 ID·기한 또는 확인 필요 결과를 기대값과 대조한다. | 기록 없음. | 근거 없음 · 대표 사례별 결과와 미확인 처리 검증 필요. |
| C6 | 구글 시트 대장 반영 | [시트 반영](../.agents/skills/sync-ledger-to-gsheet/SKILL.md)으로 승인된 기존 행 한 곳과 새 행 하나를 반영한다. 값과 수식을 읽어 기대값과 대조하고 같은 입력의 재실행에서 변경이 0건인지 확인한다. | [커넥터 메모](../.agents/skills/sync-ledger-to-gsheet/references/google-sheets-notes.md)에 값 해석과 수식 복사 사례, [해외 조회 사례](../.agents/skills/research-foreign-patents/references/lessons.md)에 기준 반영본 없는 diff 관찰이 있다. 실행일·버전 기록 없음. | 일부 확인 · 값 변경, 수식 복사와 재실행을 묶은 기록 필요. |

## D. 운영 기반

| 코드 | 기능 | 재현 방법과 통과 기준 | 최근 근거 | 상태와 빈틈 |
| --- | --- | --- | --- | --- |
| D1 | 로컬 설정·공개 검사 | `setup`, `public`이 정상 설정과 공개 후보에서 통과해야 한다. 격리 사본의 금지 파일·잘못된 설정은 진단 후 실패해야 한다. | 이번 로컬 점검 · 운영 설정과 공개 검사 통과. 시험 PDF와 필수 항목 누락 설정이 각각 검출됐다. | 확인 · 로컬 정상 입력과 격리 실패 입력. |
| D2 | Claude Code 스킬 복사 | [복사 명령](../scripts/sync_claude_skills.py)을 시험 폴더에서 실행해 본문을 비교한다. 실제 Claude Code 세션에서도 훅 실행과 스킬 선택을 확인한다. | 이번 로컬 점검 · 합성 스킬 1개 복사 후 본문 일치. | 일부 확인 · 실제 세션 시작 훅과 스킬 선택 검증 필요. |
| D3 | KIPRIS Plus 조회 준비 | 합성 스냅샷에서 [호출기](../scripts/kipris_plus.py)의 `targets`, `budget`을 실행한다. 키가 없으면 요청을 중단하고 카운터를 유지해야 한다. 승인된 키로 실제 응답과 이후 캐시 재사용을 확인한다. | 이번 로컬 점검 · 후보 1건, 예산 800, 키 없이 중단, 카운터 0 유지. | 일부 확인 · 실제 응답·캐시 재사용·예산 도달 시 중단 검증 필요. |

같은 조건으로 다시 검증하면 해당 행을 최신 결과로 갱신한다. 제공 범위나 환경이 바뀌면 두 표를 함께 갱신한다.
