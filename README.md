# 대한민국 특허관리 자동화 스킬 모음

이 저장소는 **AI 에이전트(Claude Code, Codex)가 특허로와 KIPRIS를 이용해 회사의 국내 특허 목록과 공식 문서를 정리하도록 돕는 프로젝트**입니다. 개발자가 아니어도 폴더를 내려받고 회사 정보를 한 번 설정한 뒤 자연어로 작업을 요청할 수 있습니다.

완전 무인 RPA나 법률 서비스는 아닙니다. 로그인·인증서·보안창처럼 사람만 처리할 수 있는 단계는 사용자에게 맡기고, 나머지 조회·검증·파일명·보관 작업을 이어서 수행합니다.

## 자동화 동작과 책임 범위

이 저장소는 재사용 가능한 작업 절차와 검증 도구를 제공하지만, **현재 또는 미래의 웹 환경에서 중단 없이 동작하거나 모든 결과가 정확하다고 보장하지 않습니다.** 특허로·KIPRIS·Chrome·에이전트 도구 및 보안·통합뷰어의 화면, URL, HTML 구조, 입력 필드, 다운로드 방식, 이용정책과 수수료는 예고 없이 바뀔 수 있습니다.

실제 화면이나 공식 안내가 저장소의 절차와 다르면 자동화를 중단하고 최신 공식자료와 사용자 확인을 우선해야 합니다. 자동 검증을 통과했더라도 권리 상태, 법정기한, 수수료, 신청·제출 결과와 최종 파일의 적합성은 사용자 또는 담당 전문가가 확인해야 합니다. 이 소프트웨어는 MIT 라이선스에 따라 별도의 보증 없이 제공됩니다.

## 제공 기능

특허 현황 갱신, 마감 점검, 공식 문서 확보, 대장·증빙 관리의 지원 범위와 남은 일은 [로드맵 기능표](docs/roadmap.md#기능표)에서 확인할 수 있습니다.

지원 범위와 사용자에게 맡기는 단계는 [작업 라우터](PROJECT.md#작업-라우터)와 [운영 규칙](AGENTS.md#실행-예산과-사용자-인계)을 참고하세요.

## 준비할 것

### 공통

- 이 저장소를 열 수 있는 에이전트 환경(Claude Code 또는 Codex)
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (Python 의존성과 버전 관리)
- 회사의 최신 특허 목록 또는 기존 관리대장
- 최종 파일을 보관할 회사 폴더
- 회사명과 특허권자 표기를 입력한 로컬 설정

규칙의 정본은 루트 `AGENTS.md`, 스킬의 정본은 `.agents/skills/`입니다.

- **Codex**: `AGENTS.md`와 `.agents/skills/`를 직접 읽습니다. [AGENTS.md 안내](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [스킬 안내](https://learn.chatgpt.com/docs/build-skills)
- **Claude Code**: `CLAUDE.md`가 `AGENTS.md`를 가져오고, 스킬은 `.claude/skills/`에서 읽습니다. 이 폴더는 `python scripts/sync_claude_skills.py`가 `.agents/skills/`에서 복사해 만들며(세션 시작 때 자동 실행) Git에는 올라가지 않습니다. 스킬을 고칠 때는 `.agents/skills/`만 고칩니다.

### 특허로 로그인이 필요한 작업

- Windows PC
- Google Chrome
- 에이전트가 로그인된 Chrome을 조작할 수 있는 연결: Claude Code는 Claude in Chrome 확장 프로그램, Codex는 ChatGPT 데스크톱 앱의 Chrome 플러그인과 공식 Chrome 확장 프로그램
- 회사 사건에 접근할 수 있는 특허로 계정·인증서
- 특허로가 공식 제공하는 보안·문서출력 프로그램

확장 프로그램은 특허로에 로그인할 Chrome 프로필에서 활성화합니다. 전자등록증 PDF를 내려받을 때는 사용자가 공인인증서 로그인을 한 번 더 합니다. [Codex Chrome 확장 프로그램 안내](https://learn.chatgpt.com/docs/chrome-extension)

KIPRIS 공개공보 검색은 일반적으로 로그인 없이 진행할 수 있습니다.

## 처음 사용하는 방법

### 1. 저장소 받기

GitHub에서 **Code → Download ZIP**을 눌러 압축을 풀거나 Git으로 복제합니다. 숨김 폴더인 `.agents`가 함께 있는지 확인합니다.

### 2. 의존성 설치

저장소 폴더에서 한 번 실행합니다. `.venv`가 이 폴더 안에 만들어지며 폴더를 지우면 함께 사라집니다.

```powershell
uv sync --locked
```

### 3. 회사별 설정 만들기

Claude Code 또는 Codex에서 이 폴더를 연 뒤 다음처럼 요청합니다.

> README를 읽고 config/local.example.json을 바탕으로 local/config.json 초기 설정을 도와줘.

설정에는 회사명, 권리자 확인어, 최종 배포 폴더, 필요할 때만 특허고객번호 네 구간과 공개 금지 식별어를 넣습니다.

**비밀번호, 인증서 파일 위치, 개인키, OTP는 설정에 넣지 마세요.** `local/` 전체는 Git에서 제외됩니다.

설정 확인:

```powershell
uv run python scripts/project_check.py setup
```

필요한 로컬·배포 폴더까지 만들기:

```powershell
uv run python scripts/project_check.py setup --create-dirs
```

### 4. 자연어로 요청하기

- “우리 회사 특허 현황을 오늘 기준으로 최신화해줘.”
- “등록된 국내 특허의 공고전문 누락분을 KIPRIS에서 받아줘.”
- “이 등록번호 두 건의 등록원부를 신청하고 검증해줘.”
- “전자등록증 두 건을 신청해서 등록증 폴더에 정리해줘.”
- “외부 사이트는 열지 말고 현재 폴더의 중복 문서와 과거 대장만 정리해줘.”

원하면 `$organize-patent-repository`(Claude Code는 `/organize-patent-repository`), `$update-patent-ledger`, `$download-kipris-publications`, `$patentgo-issue-register-copy`, `$patentgo-issue-patent-certificate`, `$patentgo-issue-application-certificate`, `$research-foreign-patents`처럼 스킬을 직접 지정할 수 있습니다. 로컬 정리는 첫 번째 스킬만 사용하고, 실제 사이트 조회·발급이 필요할 때만 해당 외부 작업 스킬로 전환합니다.

대장을 구글 시트에 둔다면 `$sync-ledger-to-gsheet`로 변경분만 반영합니다.

마감 점검은 `$check-patent-deadlines`(Claude Code는 `/check-patent-deadlines`)로 요청할 수 있습니다.

발급 신청 전 확인 사항과 무료 신청을 미리 허용하는 방법은 [운영 규칙](AGENTS.md#실행-예산과-사용자-인계)에 있습니다.

### 저장된 상표 조회 반영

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

### 5. 빠른 현황 조회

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

### 로컬 문서 점검

다음 명령으로 새 대장 이름을 확인하거나 문서 점검·등록원부 파싱 결과를 증빙 폴더에 저장할 수 있습니다.

```powershell
uv run python scripts/document_catalog.py next-ledger --proposed "회사명_특허리스트_20260817_agent.xlsx"
uv run python scripts/audit_documents.py
uv run python scripts/parse_register.py
```

특정 권리의 원부만 다시 파싱하려면 `--h 12 15`처럼 번호를 지정하세요. 같은 출력 파일에 있는 다른 권리의 파싱 결과는 보존됩니다.

보관, 파일명, 대장 시트와 검증 기준은 [`AGENTS.md`](AGENTS.md)에 있습니다.

## 저장 위치

| 위치 | 내용 | GitHub 공개 |
|---|---|---|
| 배포 루트 | 최종 관리대장, 등록원부, 특허본문, 등록증, 출원증, 상표와 관련 문서 | 금지 |
| `local/evidence/` | 원본 XLS·PDF·ZIP, 검증 JSON, 실행 증빙 | 금지 |
| `local/reference/` | 사내 참고문서 | 금지 |
| `docs/` | 회사 정보가 없는 일반 특허 기초지식 | 가능 |
| `.agents/skills/` | 회사 중립 스킬·검증 코드 | 가능 |
| `config/local.example.json` | 가짜 값만 있는 설정 예시 | 가능 |

## GitHub에 올리기 전 확인

```powershell
uv run python scripts/project_check.py public
```

검사는 `local/`의 Git 추적 여부, 설정에 등록된 회사명·식별어, 개인 절대경로, PDF·Office·ZIP·인증서 파일, 스킬 구조와 내부 링크를 확인합니다.

검사가 실패하면 표시된 파일을 정리한 뒤 다시 실행합니다. 이미 Git에 추가한 민감 파일은 `.gitignore`만으로 빠지지 않으므로 Git 추적에서도 제거해야 합니다.

## 참고문서

`docs/특허현황조사_기초지식_국내_PCT.md`는 상태·기간·PCT·비용·조사 모델을 정리할 때 사용할 수 있습니다. 문서에 적힌 기준일 이후 법령·수수료·사이트 안내가 바뀔 수 있으므로 실제 업무 전 최신 공식자료를 다시 확인하세요.

## 문제 발생 시

- 같은 단계가 두 번 실패하면 반복을 멈추고 재개 지점을 알려줍니다.
- 인증서·CAPTCHA·보안뷰어는 사용자가 해당 단계만 완료한 뒤 “완료했어”라고 알려주면 됩니다. 전자등록증 다운로드 중 화면이 멈춘 것처럼 보이면 인증서 창이 떠 있는 것이니 인증서 선택·비밀번호를 입력해 주세요.
- 특허로에서 붙여넣기 경고가 뜨면 사용자가 팝업을 닫고 알려주세요.
- 화면이 완료로 보여도 실제 로컬 파일이 없으면 성공으로 처리하지 않습니다.
- Chrome 연결 문제는 사용하는 에이전트의 공식 Chrome 확장 프로그램 안내를 확인합니다.

## 저장소 관리자에게

로컬 검증 명령과 기능별 확인 조건·결과는 [검증표](docs/verification.md)에 있습니다.

## 라이선스

이 프로젝트는 [MIT License](LICENSE)로 배포됩니다.
