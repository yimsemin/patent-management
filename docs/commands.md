# 명령 사용법

저장소 폴더의 PowerShell에서 실행합니다. 보통은 에이전트가 대신 실행합니다.

## 설치와 설정 확인

```powershell
uv sync --locked
uv run python scripts/project_check.py setup
```

`setup`에 `--create-dirs`를 붙이면 로컬·배포 폴더도 만듭니다. 설정 파일은 `config/local.example.json`을 `local/config.json`으로 복사해 작성합니다. 비밀번호, 인증서 위치, 개인키, OTP는 넣지 마세요.

## 빠른 현황 조회

대장을 한 번 최신화한 뒤에는 단순 질문을 위해 XLSX와 배포 폴더를 다시 전수 조사하지 않습니다.

```powershell
uv run python scripts/document_catalog.py current-ledger
uv run python scripts/document_catalog.py rights-summary
uv run python scripts/document_catalog.py right h12
uv run python scripts/document_catalog.py missing
uv run python scripts/document_catalog.py missing --kind 등록원부 --country KR --status 등록
uv run python scripts/document_catalog.py find h12
```

문서 `find`와 `summary`에 과거 대장도 포함하려면 `--include-history`를 추가하세요.

## 로컬 문서 점검

다음 명령으로 새 대장 이름을 확인하거나 문서 점검·등록원부 파싱 결과를 증빙 폴더에 저장할 수 있습니다.

```powershell
uv run python scripts/document_catalog.py next-ledger --proposed "회사명_특허리스트_20260817_agent.xlsx"
uv run python scripts/audit_documents.py
uv run python scripts/parse_register.py
```

`audit_documents.py`는 확보된 문서를 스냅샷의 `missing_documents`에서 빼서 저장합니다. 특정 권리의 원부만 다시 파싱하려면 `--h 12 15`처럼 번호를 지정하세요. 다른 권리의 값은 가장 최근 파싱 결과에서 이어받습니다.

## 저장된 상표 조회 반영

특허로에서 보존한 국내 상표 출원·심사 및 등록 목록을 아래 JSON 형식으로 정리하면 로그인 없이 반영할 수 있습니다. 예시의 번호는 테스트용입니다.

```json
{
  "checked_on": "2099-02-01",
  "applications": [
    {
      "application_number": "40-2099-0000001",
      "registration_number": "40-0000001-0000",
      "title": "표본 상표",
      "classes": "09, 42",
      "status": "등록",
      "application_date": "2099-01-01"
    }
  ],
  "registrations": [
    {"registration_number": "40-0000001-0000", "registration_date": "2099-01-28"}
  ]
}
```

두 목록을 각각 배열로 넣습니다. 출원·심사 행에는 출원번호가, 등록 행에는 등록번호가 필요합니다. 출원·심사 목록에 연결 등록번호가 표시되면 함께 넣습니다. 명칭·지정상품류·상태·날짜는 확인된 값만 입력하며 지정상품류는 쉼표로 구분합니다. 조회일에는 두 목록을 확인한 날짜를 씁니다.

```powershell
uv run python scripts/trademark_ledger.py "조회.json"
uv run python scripts/trademark_ledger.py "조회.json" --save
```

첫 명령은 현재 대장과 대조한 건수를 보여 줍니다. `--save`는 변경이 있을 때 `상표` 시트를 포함하는 새 대장을 저장합니다. 등록번호는 비교와 표기를 위해 뒤의 `-0000`을 생략하며, 연결은 식별번호를 기준으로 합니다. 조회에서 빠진 기존 행과 새 자료에서 비어 있는 기존 값은 보존합니다. 저장한 파일을 확인한 뒤 `uv run python scripts/document_catalog.py use-ledger "새 대장 파일명.xlsx"`으로 현재 대장을 지정할 수 있습니다.

## GitHub에 올리기 전 확인

```powershell
uv run python scripts/project_check.py public
```

`local/`의 Git 추적 여부, 설정에 등록한 회사명·식별어, 로컬 대장의 출원·등록번호, 접수·발송번호 형식, 개인 절대경로, PDF·Office·ZIP·인증서 파일, 스킬 구조와 링크를 검사합니다. 작업 폴더의 파일만 보므로 지난 커밋의 내용은 걸러지지 않습니다. 이미 Git에 추가한 파일은 `.gitignore`만으로 빠지지 않으므로 추적에서도 제거해야 합니다.
