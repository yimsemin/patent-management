# 대한민국 특허관리 자동화 스킬 모음

이 저장소는 **AI 에이전트(Claude Code, Codex)가 특허로와 KIPRIS를 이용해 회사의 국내 특허 목록과 공식 문서를 정리하도록 돕는 프로젝트**입니다. 개발자가 아니어도 폴더를 내려받고 회사 정보를 한 번 설정한 뒤 자연어로 작업을 요청할 수 있습니다.

완전 무인 RPA나 법률 서비스는 아닙니다. 로그인·인증서·보안창처럼 사람만 처리할 수 있는 단계는 사용자에게 맡기고, 나머지 조회·검증·파일명·보관 작업을 이어서 수행합니다.

## 자동화 동작과 책임 범위

이 저장소는 재사용 가능한 작업 절차와 검증 도구를 제공하지만, **현재 또는 미래의 웹 환경에서 중단 없이 동작하거나 모든 결과가 정확하다고 보장하지 않습니다.** 특허로·KIPRIS·Chrome·에이전트 도구 및 보안·통합뷰어의 화면, URL, HTML 구조, 입력 필드, 다운로드 방식, 이용정책과 수수료는 예고 없이 바뀔 수 있습니다.

실제 화면이나 공식 안내가 저장소의 절차와 다르면 자동화를 중단하고 최신 공식자료와 사용자 확인을 우선해야 합니다. 자동 검증을 통과했더라도 권리 상태, 법정기한, 수수료, 신청·제출 결과와 최종 파일의 적합성은 사용자 또는 담당 전문가가 확인해야 합니다. 이 소프트웨어는 MIT 라이선스에 따라 별도의 보증 없이 제공됩니다.

## 할 수 있는 일

| 작업 | 결과 |
|---|---|
| 특허 현황 최신화 | 국내 출원·등록·소멸·거절·취하·PCT, 상표 조회를 조정한 새 관리대장(상표 대장 반영은 미구현) |
| 마감기한 점검 | 특허로 나의 할일의 연차등록·갱신·심사청구 등 마감 대상을 읽고 대장과 대조(읽기 전용) |
| 공개 특허본문 수집 | 등록특허의 공고전문, 공개출원의 공개전문 PDF |
| 등록원부 발급 보조 | 특허로 교부신청, 수령 ZIP/PDF 검증, 발급일별 보관 |
| 특허증·상표등록증 발급 보조 | 특허로 전자등록증 신청, 수신함 다운로드(공인인증서 한 번 더 필요), PDF 내용·해시 검증 |
| 출원사실증명 발급 보조 | 미등록 국내·PCT 출원의 출원증 신청, PDF 검증·정리 |
| 기존 문서 정리 | 최신 대장의 h번호와 식별번호에 맞춘 표준 파일명과 폴더 |
| 문서·원부 전수 점검 | 파일명·식별번호·문서 유형·중복 점검, 등록원부의 연차료 이력·존속기간·청구항·권리 이전·미반영 접수 파싱 |
| 구글 시트 반영 | 로컬 증빙의 권리 현황을 구글 시트에 변경분만 반영(`sync-ledger-to-gsheet`) |
| 해외 권리 보조 조회 | 대장의 해외·PCT 번호를 Google Patents에서 조회해 서지·패밀리·법적 이벤트를 수집(비공식 추정, `research-foreign-patents`) |
| 공개 전 검사 | 회사명, 사용자 절대경로, 인증서·Office·PDF·ZIP 같은 위험 파일 탐지 |

## 할 수 없는 일

- 특허 출원서나 의견서를 작성·제출하거나 관납료를 자동 결제하지 않습니다.
- 특허의 유효성, 침해 여부, 권리범위에 관한 법률 판단을 제공하지 않습니다.
- 인증서 비밀번호, 개인키, OTP를 받거나 저장하지 않습니다.
- CAPTCHA, 인증서 선택창, 일부 통합뷰어·보안창을 우회하지 않습니다.
- 화면이 바뀐 상태에서 버튼이나 내부 URL을 추측해 계속 진행하지 않습니다.
- 해외 권리는 Google Patents 번호 조회로 서지·패밀리·법적 이벤트를 모으는 보조 수단만 제공하며 해외 관청별 절차와 법적 상태의 확정은 포함하지 않습니다.
- 미공개 출원원본은 통합뷰어에서 PDF를 저장하는 한 단계를 사용자가 직접 해야 하며, 나머지(조회·검증·배포)는 에이전트가 처리합니다.

중요한 법률·권리 상태는 변리사 또는 담당 전문가와 최종 확인해야 합니다.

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

확장 프로그램은 특허로에 로그인할 Chrome 프로필에서 활성화합니다. 설치 절차는 각 도구의 공식 안내를 확인하세요(Codex: [Chrome 확장 프로그램 안내](https://learn.chatgpt.com/docs/chrome-extension)). Claude in Chrome으로 현황 조회, 등록원부 사본 발급, 전자등록증 신청까지 확인했고 권리별 지원 상태는 아래 표에 있습니다. 전자등록증 PDF를 내려받을 때는 공인인증서 로그인이 한 번 더 필요하며 이 단계는 사용자가 직접 처리합니다.

KIPRIS 공개공보 검색은 일반적으로 로그인 없이 진행할 수 있습니다.

## 처음 사용하는 방법

### 1. 저장소 받기

GitHub에서 **Code → Download ZIP**을 눌러 압축을 풀거나 Git으로 복제합니다. 숨김 폴더인 `.agents`가 함께 있는지 확인합니다.

### 2. 의존성 설치

저장소 폴더에서 한 번 실행합니다. `.venv`가 이 폴더 안에 만들어지며 폴더를 지우면 함께 사라집니다.

```powershell
uv sync --locked
```

이 문서의 `python scripts/…` 명령은 `uv run python scripts/…`로 실행합니다(에이전트는 알아서 처리합니다).

### 3. 회사별 설정 만들기

Claude Code 또는 Codex에서 이 폴더를 연 뒤 다음처럼 요청합니다.

> README를 읽고 config/local.example.json을 바탕으로 local/config.json 초기 설정을 도와줘.

설정에는 회사명, 권리자 확인어, 최종 배포 폴더, 필요할 때만 특허고객번호 네 구간과 공개 금지 식별어를 넣습니다.

**비밀번호, 인증서 파일 위치, 개인키, OTP는 설정에 넣지 마세요.** `local/` 전체는 Git에서 제외됩니다.

설정 확인:

```powershell
python scripts/project_check.py setup
```

필요한 로컬·배포 폴더까지 만들기:

```powershell
python scripts/project_check.py setup --create-dirs
```

### 4. 자연어로 요청하기

- “우리 회사 특허 현황을 오늘 기준으로 최신화해줘.”
- “등록된 국내 특허의 공고전문 누락분을 KIPRIS에서 받아줘.”
- “이 등록번호 두 건의 등록원부를 신청하고 검증해줘.”
- “전자등록증 두 건을 신청해서 등록증 폴더에 정리해줘.”
- “외부 사이트는 열지 말고 현재 폴더의 중복 문서와 과거 대장만 정리해줘.”

원하면 `$organize-patent-repository`(Claude Code는 `/organize-patent-repository`), `$update-patent-ledger`, `$download-kipris-publications`, `$patentgo-issue-register-copy`, `$patentgo-issue-patent-certificate`, `$patentgo-issue-application-certificate`, `$research-foreign-patents`처럼 스킬을 직접 지정할 수 있습니다. 로컬 정리는 첫 번째 스킬만 사용하고, 실제 사이트 조회·발급이 필요할 때만 해당 외부 작업 스킬로 전환합니다.

대장을 구글 시트에 둔다면 `$sync-ledger-to-gsheet`로 변경분만 반영합니다.

마감 점검은 `$check-patent-deadlines`(Claude Code는 `/check-patent-deadlines`)로 요청하며, 특허로 나의 할일의 연차등록·갱신·심사청구 등 마감 대상을 읽기만 합니다.

신청·제출·수수료가 있는 동작은 최종 버튼을 누르기 전에 에이전트가 대상과 조건을 다시 확인합니다. 요청 문장에 "수수료가 0원이면 신청 클릭까지 해도 돼"를 넣으면 무료 발급은 한 번에 진행됩니다(그 대화에서만 유효). 에이전트 도구가 `신청` 클릭을 거부하면 입력을 채운 상태에서 사용자가 직접 클릭합니다.

### 권리 종류별 지원 상태

| 권리 | 현황 조회 | 마감 점검 | 문서 발급 |
|---|---|---|---|
| 특허 | 검증됨 | 검증됨 | 전자등록증(특허증)·등록원부 사본 무료 발급·저장 검증됨 |
| 실용신안 | 특허와 같은 화면, 미검증 | 미검증 | 미검증 |
| 디자인 | 화면 확인, 보유 건 없어 미검증 | 미검증 | 미검증 |
| 상표 | 조회 검증됨, 대장 반영 미구현 | 갱신 대상은 미검증 | 상표등록증 전자등록증 신청·수신함 도착·다운로드·검증 확인(공인인증서 비밀번호는 사용자 입력) |
| 해외(US·EP·JP·CN) | [보조 조회만](docs/foreign-rights.md) | 미제공 | 미제공 |

계약·인력·비용처럼 특허로에 없는 정보는 [IP 관리 범위](docs/ip-management-scope.md)를 따릅니다. 특허로 화면 주소와 조작 주의는 [특허로 화면 참조](docs/patentgo-site.md)에 있습니다.

### 5. 빠른 현황 조회

대장을 한 번 최신화한 뒤에는 단순 질문을 위해 XLSX와 배포 폴더를 다시 전수 조사하지 않습니다.

```powershell
python scripts/document_catalog.py current-ledger
python scripts/document_catalog.py rights-summary
python scripts/document_catalog.py right h12
python scripts/document_catalog.py missing
python scripts/document_catalog.py missing --kind 등록원부 --country KR --status 등록
python scripts/document_catalog.py find h12
python scripts/document_catalog.py next-ledger --proposed "회사명_특허리스트_20260817_agent.xlsx"
python scripts/audit_documents.py
python scripts/parse_register.py
```

문서 `find`와 `summary`는 현재 대장이 아닌 루트 XLSX를 기본 제외하며, 과거 대장까지 필요한 경우에만 `--include-history`를 추가합니다. `next-ledger`는 XLSX를 열지 않고 다음 파일명을 출력합니다.

보관, 파일명, 대장 시트와 검증 방식의 정책 정본은 [`AGENTS.md`](AGENTS.md)입니다. 이 안내와 정책이 다르면 `AGENTS.md`를 따르며, 세부 정책은 이 문서에 중복해서 관리하지 않습니다.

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
python scripts/project_check.py public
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

- 회사별 데이터는 예시로도 커밋하지 않습니다.
- 공개 전 감사 작업은 `.github/workflows/public-audit.yml`에서도 실행됩니다.
- 법령·수수료·사이트 화면은 바뀔 수 있으므로 참고문서의 확인일과 실제 화면을 함께 검토합니다.

## 라이선스

이 프로젝트는 [MIT License](LICENSE)로 배포됩니다.
