# 대한민국 특허관리 자동화 프로젝트

## 목적

에이전트(Claude Code, Codex)가 대한민국 특허로와 KIPRIS를 사용해 조직의 국내 특허 현황과 공식 문서를 반복적으로 정리하도록 돕는다. 회사별 정보와 실제 증빙은 로컬 영역에 두고, 공개 저장소에는 재사용 가능한 스킬과 검증 로직만 둔다.

## 구조

```text
.
├─ .agents/skills/                 에이전트 공용 업무별 스킬 정본(Codex는 직접, Claude Code는 .claude/skills 복사본으로 발견)
├─ config/local.example.json       회사별 설정 예시
├─ docs/                           공개 가능한 특허 기초지식, 특허로 화면 참조, IP 관리 범위, 해외 권리 조회, KIPRIS Plus 인계
├─ scripts/project_check.py        로컬 설정·공개 후보 검사
├─ scripts/compare_ledger.py       특허로 조회 결과와 로컬 스냅샷 대조
├─ scripts/sync_claude_skills.py   .agents/skills를 .claude/skills로 복사(Git 제외)
├─ scripts/document_catalog.py     배포 문서 증분 색인·중복·빠른 검색
├─ scripts/ledger_edit.py          현재 대장의 셀을 고쳐 새 대장 XLSX로 저장·검증(openpyxl, 파일명은 next-ledger가 결정)
├─ scripts/trademark_ledger.py     저장된 국내 상표 출원·등록 조회를 대장의 상표 시트에 대조·반영
├─ scripts/audit_documents.py      배포 문서 전수 점검(파일명·식별번호·문서 유형·중복·공보 오배치)과 스냅샷 missing 정리
├─ scripts/parse_register.py       등록원부 파싱(연차료 이력·존속기간·청구항·권리 이전·미반영 접수)
├─ scripts/procedure_deadlines.py  권리별 우선일·패밀리 ID·다음 절차 기한 계산(입력: _index/priority_procedure.json)
├─ scripts/kipris_plus.py          KIPRIS Plus Open API 호출기(예산·캐시, 개발 중: docs/KIPRIS_Plus_개발_인계.md)
├─ scripts/foreign_lookup.py       해외 권리 번호별 Google Patents 조회(서지·패밀리·법적 이벤트, 캐시·간격·중단 규칙)
├─ tests/                          합성 PDF·스냅샷·통합문서를 사용하는 회귀 테스트
├─ pyproject.toml · uv.lock        의존성(pypdf, openpyxl)과 잠금. `.python-version`이 Python 버전
├─ local/                          회사 설정·증빙·사내 참고자료, Git 제외
├─ LICENSE                         MIT 라이선스
├─ AGENTS.md                       공통 보안·보관·실행 규칙
├─ PROJECT.md                      설계와 작업 라우터
├─ CLAUDE.md                       Claude Code 진입점(AGENTS.md를 가져옴)
└─ README.md                       첫 방문자용 소개와 시작 안내
```

## 작업 라우터

| 요청 | 스킬 | 기본 방법 |
|---|---|---|
| 로컬 문서·대장 구조 정리 | `organize-patent-repository` | 설정·스냅샷·카탈로그와 파일시스템만 사용 |
| 전체 현황·대장 최신화 | `update-patent-ledger` | 로그인된 특허로 관련인 조회 |
| 연차·갱신·심사청구 등 마감 점검 | `check-patent-deadlines` | 특허로 나의 할일 읽기 전용, 대장과 대조 |
| 등록·공개 특허본문 | `download-kipris-publications` | KIPRIS 공고전문·공개전문 |
| 등록원부 | `patentgo-issue-register-copy` | 특허로 교부신청·증명서수신함 |
| 특허증·상표등록증 | `patentgo-issue-patent-certificate` | 특허로 전자등록증 신청·수신함 다운로드(공인인증서 필요) |
| 미등록 국내·PCT 출원증 | `patentgo-issue-application-certificate` | 특허로 출원사실증명 발급 |
| 대장을 구글 시트에 반영 | `sync-ledger-to-gsheet` | 로컬 증빙에서 행을 만들어 변경분만 시트 커넥터로 쓰기 |
| 미공개 출원원본(공개 전 취하 포함) | `update-patent-ledger` | 특허로 이력 조회 후 사용자가 통합뷰어에서 PDF 저장 |
| 사건 이력의 서류(출원서·의견서·보정서·통지서) 받기 | (스킬 없음) | [특허로 화면 참조](docs/patentgo-site.md#사건-이력의-서류-받기-출원서의견서보정서통지서) |
| 상표 현황 | `update-patent-ledger` | 권리별 `상표`로 조회하고 구조화 JSON을 [상표 시트에 반영](docs/commands.md#저장된-상표-조회-반영) |
| 해외 권리 조사 | `research-foreign-patents` | 대장 번호별 Google Patents 조회(`scripts/foreign_lookup.py`), 상태는 추정이며 공식 확인 대상. 수단은 [해외 권리 조회](docs/foreign-rights.md) |

특허로에서 얻는 정보와 그 밖의 정보(계약·인력·비용·분석)의 구분은 [IP 관리 범위](docs/ip-management-scope.md)를 따른다. 특허로 화면 주소·열 위치·조작 주의는 [특허로 화면 참조](docs/patentgo-site.md)가 정본이다.

## 책임 분리

- `AGENTS.md`: 설정, 공개·비공개 경계, 파일명, 재시도, 사용자 인계
- 각 `SKILL.md`: 작업 선택과 최소 실행 흐름
- 각 `references/`: 사이트별 경로·필드·확인된 실패
- 스킬 폴더의 `scripts/`: 받은 PDF·ZIP의 결정적 검증과 시트 반영 행 생성
- 루트 `scripts/`: 설정·공개 점검, 문서 색인·점검, 대장 편집·대조, 기한 계산, 외부 조회
- `local/config.json`: 회사명, 권리자 확인어, 특허고객번호, 배포 경로
- `local/evidence/`: 공식 원본과 검증 기록
- `docs/`: 공개 가능한 일반 지식과 기준일이 명시된 참고자료. 특허로 화면 참조·IP 관리 범위·해외 조회 포함, 회사 사건 식별번호는 넣지 않음
- 제공 범위와 남은 일은 [로드맵](docs/roadmap.md), 재현 방법과 확인 결과는 [검증표](docs/verification.md)
- 명령 사용법은 [docs/commands.md](docs/commands.md)

## 범위 밖

- 특허 출원서 작성·제출, 중간사건 대응, 연차료 납부
- 법률 의견, 유효성·침해·권리범위 판단
- 해외 관청별 자동화
- 인증서 비밀번호·개인키 취급
- CAPTCHA나 제어할 수 없는 보안창 우회
- 사람 확인 없는 유료 신청 또는 외부 상태 변경

## 완료 기준

- 대상과 결과 건수가 일치한다.
- 공식 파일 형식, 식별번호, 문서종류와 SHA-256이 검증된다.
- 최종본은 배포 루트, 원본과 검증 기록은 로컬 증빙 영역에 있다.
- 공개 후보 검사에 회사명·개인 경로·민감 파일이 잡히지 않는다.
- 미완료·검토·사용자 인계와 재개 지점이 명확하다.
