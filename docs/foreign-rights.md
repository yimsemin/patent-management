# 해외 권리 조회 (보조 수단)

기준일 2026-10-14. 특허로는 국내 출원·등록과 PCT 국제단계까지 보여 주고, 미국·유럽·일본·중국 등 개별 국가 권리의 상태는 보여 주지 않는다. 해외 권리는 [해외 특허 조사 스킬](../.agents/skills/research-foreign-patents/SKILL.md)로 조회한다.

## 확인한 수단

| 수단 | 로그인 | 결과 | 한계 |
|---|---|---|---|
| Google Patents 번호 조회(`/patent/<공개·등록번호>/en`, `scripts/foreign_lookup.py`) | 불필요 | 서지, 패밀리, 국내단계 국가, 법적 이벤트, 청구항 수. 페이지가 HTML로 내려와 스크립트로 읽힘 | 상태·만료일은 Google이 추정이라 밝힘. 공개 전 건은 없음 |
| Google Patents 번호 검색(`/xhr/query?url=q=<번호>`) | 불필요 | 출원번호에서 공개번호를 얻음 | 비공식 경로라 변경될 수 있고 짧은 시간의 다수 요청은 503 |
| Google Patents 출원인 검색(`?assignee=<영문명>`) | 불필요 | 출원인명 기준 목록 | 출원인 표기가 영문·국문·발명자 개인명으로 갈려 일부 누락 |
| 각 관청 공식 사이트·API(USPTO, EPO, J-PlatPat, CNIPA) | 관청별 | 정본 상태 | 비용·로그인 요약은 [수단 비교](../.agents/skills/research-foreign-patents/references/sources.md) |

## 사용 원칙

- 해외 건은 대장의 번호를 기준으로 개별 조회한다. 출원인 검색은 대장에 없는 건이 있는지 보는 용도다.
- 조회 결과의 해석(상태 불일치, 공개 전 건, PCT 국내단계)과 차단 방지 규칙은 [해외 특허 조사 스킬](../.agents/skills/research-foreign-patents/SKILL.md)이 정본이다. Google Patents 결과를 대장의 상태 값으로 바로 쓰지 않는다.
- 미국은 등록 후 3.5·7.5·11.5년 차에 유지료가 있으므로 등록일에서 계산한 기한을 확인 필요 항목으로 둘 수 있다. 실제 납부 가능일과 유예는 공식 자료로 확인한다.
