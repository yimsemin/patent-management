# 특허 현황 조사 자동화를 위한 기초지식 — 대한민국·PCT 중심

> 작성일: 2026-08-09
> 법령·수수료 기준일: 2026-08-09 (대한민국 표준시)
> 최종 검증일: 2026-08-09
> 대상: 특허 현황을 조사·관리하는 사람과 AI
> 범위: 대한민국 특허와 PCT 국제출원. 실용신안·디자인·상표는 원칙적으로 제외한다.
> 주의: 이 문서는 운영 기준서이지 개별 사건에 대한 법률의견이 아니다. 실제 마감일은 통지서, 등록원부, 적용 법령과 대리인의 확인을 우선한다. 법령·수수료·환율은 변경될 수 있다.

## 1. 먼저 기억할 핵심

1. **출원은 특허권이 아니다.** 독점·배타적인 특허권은 특허결정만으로 생기지 않고, 설정등록이 완료되어야 발생한다.
2. **특허는 속지권이다.** 한국 특허는 원칙적으로 한국에서만 효력이 있다. 해외 보호에는 각 국가 또는 지역의 특허가 필요하다.
3. **PCT는 국제특허가 아니다.** 하나의 국제출원으로 여러 PCT 체약국에 국내출원한 것과 같은 출원효과를 확보하고, 조사·공개 후 어느 국가에 진입할지를 늦춰 결정하는 제도다. WIPO가 세계 공통 특허권을 허여하지는 않는다.
4. **한국 특허권의 최장 존속 기준은 출원일 후 20년**이다. 실제 권리는 설정등록일부터 발생하며, 연차료 미납·포기·무효 등으로 더 일찍 끝날 수 있다. 제한적인 존속기간 연장 제도가 있다.
5. **국내 심사청구 기한은 원칙적으로 출원일부터 3년**이다. 기한 내 심사청구가 없으면 출원은 취하한 것으로 본다.
6. **PCT 국제단계의 실무상 결정 창구는 대체로 우선일부터 30~31개월**이다. 대한민국 국내단계 진입은 31개월이다. 이 기간은 특허권의 존속기간이 아니다.
7. **공개 데이터만으로 회사의 전체 출원을 찾을 수 없다.** 통상 우선일 또는 출원일로부터 18개월 전인 미공개 출원, 취하되어 공개되지 않은 출원 등은 KIPRIS/PATENTSCOPE에 나타나지 않을 수 있다. 자사 전체 현황은 로그인된 특허로·ePCT 또는 대리인 사건목록과 대조해야 한다.
8. **권리범위는 발명의 명칭이나 요약이 아니라 청구범위가 정한다.** 조사 자동화가 제목·요약만으로 동일성, 침해 또는 가치 판단을 확정해서는 안 된다.

공식 근거: [특허법 제59조 — 심사청구 3년](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0059&lsiSeq=279827&urlMode=lsScJoRltInfoR), [특허법 제88조 — 존속기간](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0088&lsiSeq=279827&urlMode=lsScJoRltInfoR), [특허로 등록절차 안내](https://kporc.kipo.go.kr/smart/jsp/ka/menu/guide/main/GuideMain0202.do), [WIPO PCT 안내](https://www.wipo.int/en/web/pct-system/introduction), [PCT 제11조 — 국제출원의 효과](https://www.wipo.int/en/web/pct-system/texts/articles/a11)

## 2. 어디에서 무엇을 확인하는가

| 목적 | 우선 사용할 사이트 | 확인 내용과 한계 |
|---|---|---|
| 국내 공개 특허 검색 | [KIPRIS](https://www.kipris.or.kr/khome/main.do) | 공개·등록공보, 서지정보, 행정상태, 통합행정정보, 패밀리 등을 검색한다. 대량 조사 시작점이지만 미공개 출원은 보이지 않는다. |
| 국내 자동화용 데이터 | [KIPRIS Plus](https://plus.kipris.or.kr/) | 공개공보, 등록공보, 통합이력, 법적상태, 기한, 등록사항, 권리자 변동 등 API·벌크 데이터를 제공한다. 이용계약, 상품별 갱신주기와 비용을 확인해야 한다. |
| 자사 미공개 사건·통지서·납부·등록원부 | [특허로](https://www.patent.go.kr/) | 로그인 후 My특허로, 통지서, 제출결과, 수수료, 등록원부를 확인한다. 권리의 현재 소유·소멸·질권 등 중요한 등록사항은 등록원부로 최종 확인한다. |
| 국내 법령 | [국가법령정보센터 — 특허법](https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%ED%8A%B9%ED%97%88%EB%B2%95) | 법정기간·효력·구제 규정을 확인한다. 사건의 출원일에 따라 구법이 적용될 수 있으므로 연혁도 확인한다. |
| 국내 관납료 | [특허로 수수료정보](https://kporc.kipo.go.kr/smart/jsp/ka/menu/fee/main/FeeMain01.do) | 출원료, 심사청구료, 등록·연차료, PCT 국제출원료 및 감면을 확인한다. 납부 직전 다시 조회한다. |
| 공개된 PCT 국제출원 | [WIPO PATENTSCOPE](https://patentscope.wipo.int/search/en/search.jsf) | WO 공개공보, 국제출원 서지, ISR·서면견해 등 공개 문서를 확인한다. 국가단계 정보는 누락·지연될 수 있어 각 국가 관청에서 재검증한다. |
| 자사 PCT 비공개 파일·통지·마감 | [WIPO ePCT](https://pct.wipo.int/ePCT/) | 국제출원 작성·제출, 공개 전 문서, 통지, 변경, 기한 알림, 수수료 등을 관리한다. 권한이 있는 사건만 보인다. |
| 국가별 PCT 진입기한·요건 | [WIPO 국가단계 기한표](https://www.wipo.int/en/web/pct-system/texts/time_limits), [PCT Applicant's Guide](https://pctlegal.wipo.int/eGuide/) | 국가별 30/31개월 등 기한, 번역, 대리인, 관납료, 지연구제 가능 여부를 확인한다. |
| PCT 국내단계 이후 | 각 국가·지역 관청 | PCT 국제단계가 아니라 해당 국가의 출원번호, 심사, 등록, 연차료, 소멸을 조사한다. |

### 조사 증거의 우선순위

한 소스가 모든 사실의 최상위 증거는 아니다.

- **국내 권리의 현재 소유·설정·이전·소멸:** 등록원부 > 특허로 사건서류 > KIPRIS 집계정보
- **국내 출원 절차와 마감:** 실제 통지서·접수증 > 특허로 사건이력 > KIPRIS
- **PCT 국제단계의 비공개·실시간 상태:** ePCT 통지·파일 > 공개 후 PATENTSCOPE
- **해외 국가단계의 현재 상태:** 해당 국가 관청의 등록부·파일 > PATENTSCOPE의 국가단계 표시
- **기한과 비용:** 적용 법령·관청 공식 안내 > 데이터베이스 계산값 > 제3자 사이트

모든 자동 조사 결과에는 `source`, `source_checked_at`, `evidence_url 또는 evidence_file`, `confidence`를 남긴다.

## 3. 번호와 날짜를 혼동하지 않는 법

| 항목 | 뜻 | 자동화 주의점 |
|---|---|---|
| 우선일 `priority_date` | 신규성·선행기술과 PCT 주요 기한의 기준이 되는 가장 이른 우선권 기초일 | 여러 우선권이 있으면 목록과 최우선일을 모두 저장한다. |
| 출원일 `filing_date` | 해당 국내출원을 접수한 날 | 한국 특허 20년 만료와 심사청구 3년의 기본 기준이다. |
| 출원번호 | 심사 중 사건을 식별하는 번호 | 등록번호와 다르다. 한국 특허 출원번호의 권리구분은 통상 `10`이다. |
| 공개번호·공개일 | 공개공보의 번호와 공개된 날 | 공개되었다고 등록된 것은 아니다. |
| 등록번호·설정등록일 | 허여 후 설정등록된 권리를 식별하는 번호와 권리 발생일 | 등록결정일과 설정등록일을 분리한다. |
| 국제출원번호 | 예: `PCT/KR....` | WO 공개번호와 별개다. |
| WO 공개번호·국제공개일 | 예: `WO20../......` | WO 공개는 국제특허 허여가 아니다. |
| 국내단계 번호 | PCT가 각 국가에 진입해 부여받은 현지 출원번호 | 국가별로 별도 상태와 연차료를 관리한다. |

`priority_date`, `filing_date`, `publication_date`, `decision_date`, `registration_date`를 하나의 “특허일” 필드에 섞지 않는다.

## 4. 특허성의 최소 개념

현황 조사는 법적 상태만 보는 작업이지만, 다음 개념은 기본으로 알아야 한다.

- **산업상 이용가능성:** 산업에서 만들거나 사용할 수 있는 발명이어야 한다.
- **신규성:** 기준일 전에 공중에게 알려진 동일한 발명이 없어야 한다.
- **진보성:** 선행기술로부터 통상의 기술자가 쉽게 발명할 수 없어야 한다.
- **선출원:** 같은 발명에 여러 출원이 있으면 원칙적으로 먼저 출원한 자가 유리하다.
- **기재요건:** 명세서는 발명을 실시할 수 있을 정도로 설명하고, 청구범위는 명확하며 명세서의 뒷받침을 받아야 한다.
- **신규사항 추가 금지:** 출원 후 보정으로 최초 명세서·도면에 없던 기술내용을 새로 넣을 수 없다.
- **발명자·출원인·특허권자:** 발명자는 창작자, 출원인은 출원 당시 권리취득을 구하는 자, 특허권자는 등록 후 현재 권리자다. 셋이 항상 같지는 않다.

따라서 AI는 공보의 제목·요약·대표도면만으로 “등록 가능”, “침해”, “무효”를 확정하지 않고, 청구항과 선행기술 및 절차기록을 검토 대상으로 표시한다.

## 5. 대한민국 특허의 단계와 핵심 기한

### 5.1 표준 흐름

`발명 정리 → 선행기술 조사 → 출원 → 방식심사 → 출원공개 → 심사청구 → 실체심사 → 의견제출통지/대응 → 특허결정 또는 거절결정 → 설정등록 → 연차료 납부 → 만료·소멸`

출원공개와 심사 순서는 사건에 따라 겹칠 수 있다. 조기공개·우선심사·심사유예·분할출원·재심사·심판 등 가지가 존재한다.

### 5.2 기한표

| 사건 | 원칙적 기준 | 기산점 | 놓치면 생기는 일 | 자동화 규칙 |
|---|---:|---|---|---|
| 국내우선권을 주장한 후출원 | 1년 이내 | 선출원일 | 우선권 주장 불가 | `priority_deadline = first_filing_date + 1 year`로 경보. 후출원 시 선출원은 원칙적으로 선출원일부터 1년 3개월 후 취하간주됨도 표시한다. |
| 파리조약 우선권 또는 PCT 출원 | 통상 12개월 이내 | 최초 기초출원일 | 최초 출원일의 우선권을 잃을 수 있음 | 해외 계획이 없어도 9·10·11개월에 단계 경보를 둔다. PCT 우선권 회복은 별도 요건이므로 정상기한 대체수단으로 보지 않는다. |
| 출원공개 | 통상 18개월 후 | 우선권 있으면 최우선일, 없으면 출원일 | 비공개 사건이 공개 데이터에 나타나기 시작 | 공개 전에는 KIPRIS 미발견을 “출원 없음”으로 결론 내리지 않는다. |
| 출원심사청구 | 3년 이내 | 국내 출원일. PCT 한국단계는 국제출원일 | 미청구 시 취하간주 | 심사청구일·청구인·청구항 수·납부완료를 함께 확인한다. |
| 의견제출통지 대응 | 통지서가 정한 지정기간. 실무상 2개월인 경우가 많고 연장 가능 여부가 있음 | 통지서의 송달·지정 기준 | 미대응 시 거절 가능성이 큼 | **추정 마감보다 통지서에 적힌 실제 만료일이 우선**이다. 통지서 원문 없으면 `deadline_unverified`로 둔다. |
| 거절결정 후 재심사 청구 | 3개월 이내 | 거절결정등본 송달일 | 재심사 기회 상실 | 보정과 함께 청구하는 절차다. 심판과 전략 선택이 필요하므로 자동 제출하지 않는다. |
| 거절결정불복심판 | 3개월 이내 | 거절결정등본 송달일 | 불복 기회 상실 위험 | 재심사 여부·법정기간 연장 여부·심판번호를 연결한다. |
| 최초 1~3년분 설정등록료 | 3개월 이내 일시납 | 특허결정 또는 등록심결 등본 수령일 | 정상기간 경과. 이후 6개월 추가납부 가능 | 결정 상태를 곧바로 `registered`로 바꾸지 않는다. 설정등록일·등록번호 발생을 확인한다. |
| 설정·연차료 추가납부 | 정상기간 경과 후 6개월 이내 | 정상납부기간 만료 다음 단계 | 월별 3%씩, 최대 18% 가산. 끝까지 미납 시 출원 포기 또는 권리 소멸 | 정상기한 경과 즉시 `payment_overdue_in_grace`로 표시하고 `active`를 확정하지 않는다. |
| 제4년분 이후 연차료 | 매년, 설정등록일 기준 해당 연차 개시 전 정상납부 | 설정등록일과 납부연차 | 미납 시 추가납부 후 소급 소멸 가능 | 관청이 산출한 정상납부만료일과 `paid_through_year`를 저장한다. |
| 특허취소신청 가능기간 | 등록공고일 후 6개월까지 | 등록공고일 | 취소신청 기간 종료. 무효심판 가능성과는 별개 | 등록 초기 6개월은 `post_grant_challenge_window` 플래그를 둘 수 있다. |
| 법정 존속기간 만료 | 출원일 후 20년 | 국내 출원일 | 권리 만료 | 설정등록일부터 20년이 아니라는 점에 주의한다. PCT 한국단계는 국제출원일을 한국 출원일로 본다. |

근거: [특허법 제55조·제56조 — 국내우선권](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0055&lsiSeq=279827&urlMode=lsScJoRltInfoR), [제64조 — 18개월 공개](https://law.go.kr/LSW/lsLinkCommonInfo.do?chrClsCd=010202&lsJoLnkSeq=1029340129), [제59조 — 심사청구](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0059&lsiSeq=279827&urlMode=lsScJoRltInfoR), [제67조의2 — 재심사](https://www.law.go.kr/LSW/lsInfoP.do?ancNo=21065&ancYd=20251001&efYd=20251001&lsiSeq=277209), [제132조의17 — 거절결정불복](https://www.law.go.kr/LSW/lsPdfPrint.do?ancYnChk=0&bylChaChk=N&efGubun=Y&efYd=20221018&joAllCheck=Y&joEfOutPutYn=on&lsiSeq=244995), [특허료 등의 징수규칙 제8조](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0008&lsiSeq=283819&urlMode=lsScJoRltInfoR), [특허법 제81조 — 추가납부](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0081&lsiSeq=279827&urlMode=lsScJoRltInfoR), [제132조의2 — 취소신청](https://www.law.go.kr/LSW/lsInfoP.do?ancYnChk=0&chrClsCd=010202&efYd=20251111&lsiSeq=279827&urlMode=lsInfoP)

### 5.3 기간 계산 시 주의

- 법정기간은 보통 첫날을 산입하지 않고, 월·연은 달력으로 계산한다.
- 월·연의 대응일이 없으면 그 달의 마지막 날이 된다.
- 기간 말일이 공휴일 등에 해당하면 다음 근무일까지 연장되는 규정이 있으나, 시스템 점검·전자접수 가능시간까지 자동으로 보장하는 것은 아니다.
- `발송일`, `송달일`, `수령일`, `통지서에 표시된 만료일`은 서로 다를 수 있다.
- 자동화는 자체 산출일과 관청 표시 마감일을 모두 보관하고, 서로 다르면 사람 검토를 요청한다.

근거: [특허법 제14조 기간 계산이 포함된 법령 원문](https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%ED%8A%B9%ED%97%88%EB%B2%95)

## 6. 권리 유지기간과 “살아 있는 권리”의 판정

### 6.1 존속기간

- 특허권은 **설정등록일부터 발생**한다.
- 일반적인 법정 만료일은 **특허출원일 후 20년이 되는 날**이다.
- 의약품 등 허가에 장기간이 걸린 제한된 발명이나 등록지연은 법정 요건 아래 존속기간 연장이 가능하다.
- PCT로 한국에 진입한 출원은 국제출원일에 한국에 출원된 것으로 보므로, 한국 특허의 20년 기준도 원칙적으로 국제출원일이다.

근거: [특허법 제88조](https://www.law.go.kr/LSW/lsSideInfoP.do?docCls=jo&joBrNo=00&joNo=0088&lsiSeq=279827&urlMode=lsScJoRltInfoR), [특허법 제199조](https://www.law.go.kr/LSW/lsLawLinkInfo.do?chrClsCd=010202&lsJoLnkSeq=900484053), [특허법 제89조 등 존속기간 연장 규정](https://www.law.go.kr/LSW/LsiJoLinkP.do?docType=&joNo=&languageType=KO&lsNm=%ED%8A%B9%ED%97%88%EB%B2%95&paras=1)

### 6.2 다음 조건을 모두 봐야 “등록·유효”라고 할 수 있다

1. 등록번호와 설정등록일이 존재한다.
2. 법정 만료일이 지나지 않았다.
3. 연차료가 필요한 연차까지 납부되었다. 정상기한을 지났다면 추가납부·회복 여부를 확인한다.
4. 포기, 소멸, 무효 확정, 취소 확정 기록이 없다.
5. 권리 전부가 아니라 일부 청구항만 취소·무효·정정된 사건은 살아 있는 청구항을 따로 본다.
6. 존속기간 연장등록이 있으면 연장된 만료일을 반영한다.

KIPRIS의 한 단어 상태만으로 확정하지 말고 등록원부의 권리란·등록료란·변동란과 심판 결과를 함께 본다.

## 7. PCT의 개념, 단계와 효력기간

### 7.1 PCT가 해 주는 것과 해 주지 않는 것

PCT 국제출원은 국제출원일에 각 지정국에 정규 국내출원을 한 것과 같은 출원효과를 갖는다. 국제단계에서 방식심사, 국제조사, 서면견해, 국제공개, 선택적인 국제예비심사를 거친다. 그 뒤 원하는 국가·지역에 번역문과 수수료 등을 제출해 국내단계로 진입하고, 각 관청이 자국법으로 특허 여부를 판단한다.

주요 기관 약어는 다음과 같다.

- `RO`(Receiving Office): 국제출원을 접수하는 수리관청
- `IB`(International Bureau): 국제출원 기록·공개 등을 담당하는 WIPO 국제사무국
- `ISA`(International Searching Authority): 국제조사보고서와 서면견해를 작성하는 국제조사기관
- `IPEA`(International Preliminary Examining Authority): 선택적 국제예비심사를 하는 기관
- `DO/EO`(Designated/Elected Office): 국내·지역단계를 처리하는 지정·선택관청

즉 PCT는 다음을 제공한다.

- 여러 국가에 대한 최초 출원효과의 일괄 확보
- 국제조사보고서 `ISR`와 서면견해 `WO/ISA`
- 해외국가 선택과 큰 비용 지출을 대체로 우선일부터 30~31개월까지 늦출 시간
- 선택적인 국제예비심사와 국제예비특허성보고서

다음은 제공하지 않는다.

- 전 세계에서 즉시 행사할 수 있는 하나의 특허권
- 국제조사 결과에 따른 자동 등록
- 30/31개월 이후에도 아무 조치 없이 유지되는 세계적 권리
- 국내단계의 번역·현지대리인·심사·등록·연차료 면제

근거: [WIPO PCT 출원 안내](https://www.wipo.int/en/web/pct-system/filing/file), [PCT는 출원제도라는 WIPO 설명](https://www.wipo.int/en/web/pct-system/article-7), [WIPO 국가단계 안내](https://www.wipo.int/en/web/pct-system/national-phase)

### 7.2 PCT 주요 타임라인

| 우선일부터의 시점 | 단계·조치 | 필수 여부 | 자동화 포인트 |
|---:|---|---|---|
| 0개월 | 최초 국내·지역 출원 | 전략에 따라 | 가장 이른 우선일 확정 |
| 12개월 이내 | 우선권을 주장하는 PCT 국제출원 | 우선권을 유지하려면 사실상 필수 | 9·10·11개월 사전경보. 국제출원일도 별도 저장 |
| 국제출원 접수 후 1개월 | 송달료, 국제출원료, 국제조사료 납부 | 필수 | 접수일 기준. 미납 초청과 가산료가 있을 수 있으나 정상기한에 납부 |
| 16개월 이내 | 우선권서류 제출·송부 요청 | 해당 시 필수 | DAS 이용 여부와 IB 수령 확인 |
| 약 16개월 | ISR 및 서면견해 수령 | 통상 자동 | 발행일과 인용문헌·청구항별 판단 저장. 구속력 없는 예비의견임 |
| 18개월 직후 | 국제공개 | 원칙적으로 자동 | WO 공개번호·공개일 생성. 공개 전 취하 등 예외 존재 |
| ISR 송부일부터 2개월 또는 우선일부터 16개월 중 늦은 날 | PCT 제19조 청구항 보정 | 선택 | 청구항만 보정. 실제 통지일로 계산 |
| ISR·서면견해 송부일부터 3개월 또는 우선일부터 22개월 중 늦은 날 | 국제예비심사 청구 `Demand` | 선택 | 제34조 보정·답변 전략과 비용 검토 |
| 약 28개월 | 국제예비특허성보고서 `IPRP Chapter II` | Demand 시 | 국가단계 진입 결정자료. 각 관청을 구속하지 않음 |
| 통상 30 또는 31개월 | 원하는 국가·지역의 국내단계 진입 | 보호를 원하는 국가별 필수 | 국가별 기한·번역·수수료·대리인 요건을 별도 테이블로 관리 |

근거: [WIPO PCT 타임라인 설명](https://www.wipo.int/en/web/pct-system/article-7), [WIPO 공식 기한 계산기](https://pct.wipo.int/ePCTExternal/pages/PctTimeline.xhtml), [PCT 규칙 17 — 우선권서류 16개월](https://www.wipo.int/en/web/pct-system/texts/rules/r17), [PCT 수수료 1개월 안내](https://www.wipo.int/en/web/pct-system/article-9), [국제공개 18개월](https://www.wipo.int/en/web/pct-system/faqs/faqs)

### 7.3 PCT “효력기간”을 정확히 표현하는 법

- 국제출원일이 부여되면 그 날 각 지정국에 국내출원한 것과 같은 효과가 생긴다.
- 국제단계는 해당 국가에 조기 진입한 때 또는 그 국가의 진입기한이 끝날 때까지 이어진다.
- 진입기한까지 필요한 번역·수수료·서류를 내지 않으면 그 국가에서 국제출원의 효과가 소멸할 수 있다.
- 일반적인 국가단계 진입기한은 우선일부터 30개월이나, 국가는 31개월 또는 다른 기한을 정할 수 있다.
- **대한민국은 Chapter I·II 모두 우선일부터 31개월**이다.
- 국내단계에서 특허가 등록된 뒤의 존속기간은 그 국가법에 따른다. 한국에서는 국제출원일을 국내 출원일로 보아 원칙적으로 국제출원일 후 20년까지다.

근거: [PCT Applicant's Guide — 국제단계와 국가단계](https://pctlegal.wipo.int/eGuide/view-doc.xhtml?doc-code=pctip&doc-lang=en&doc-type=guide), [WIPO 국가별 진입기한표](https://www.wipo.int/en/web/pct-system/texts/time_limits), [대한민국 PCT 국가단계 안내](https://pctlegal.wipo.int/eGuide/view-doc.xhtml?doc-code=KR&doc-lang=en&doc-type=annex)

### 7.4 대한민국 국내단계 진입

- 기본 기한: **우선일부터 31개월**.
- 외국어 PCT 출원: 발명의 설명, 청구범위, 도면의 문자 및 요약서의 국어번역문을 제출한다.
- 번역문 제출 연장: 법이 정한 방식으로 31개월 만료 전 1개월 구간에 연장 취지를 적어 제출하면, 만료일부터 1개월까지 연장할 수 있다. 이미 번역문을 제출한 경우 등 제한이 있으므로 자동 적용하지 않는다.
- 한국 심사청구: **국제출원일부터 3년 이내**. 국내단계 진입기한과 별개의 시계다. 국제출원 후 31개월에 진입하면 심사청구 3년 마감까지 약 5개월만 남을 수 있다.
- 대한민국은 PCT Rule 49.6에 따른 국내단계 진입권 회복을 허용하지 않는다고 WIPO 국가편이 안내하므로 31개월을 하드 데드라인으로 관리한다.

근거: [특허법 제201조 — 31개월과 번역문 연장](https://law.go.kr/LSW/lsLinkCommonInfo.do?chrClsCd=010202&lsJoLnkSeq=1030489367), [WIPO 대한민국 국가편](https://pctlegal.wipo.int/eGuide/view-doc.xhtml?doc-code=KR&doc-lang=en&doc-type=annex)

## 8. 지출되어야 하는 비용

아래 금액은 **관납료 중심**이며 2026-08-09 기준이다. 변리사 보수, 선행기술조사, 명세서·도면 작성, 번역, 해외 현지대리인, 의견제출·심판 비용은 별도다.

### 8.1 대한민국 국내 특허 관납료

| 단계 | 관납료 산식 |
|---|---:|
| 전자출원, 국어 | 46,000원 |
| 전자출원, 영어 | 73,000원 |
| 서면출원, 국어 | 66,000원 + 명세서·도면·요약서 합계 20면 초과분 1면당 1,000원 |
| 심사청구 | 166,000원 + 청구항 1항마다 51,000원 |
| 최초 1~3년분 설정등록료 | 매년 13,000원 + 청구항 1항마다 매년 12,000원; 3년분 일시납 |
| 4~6년차 연차료 | 매년 36,000원 + 청구항 1항마다 20,000원 |
| 7~9년차 연차료 | 매년 90,000원 + 청구항 1항마다 34,000원 |
| 10~12년차 연차료 | 매년 216,000원 + 청구항 1항마다 49,000원 |
| 13~25년차 연차료 | 매년 324,000원 + 청구항 1항마다 49,000원 |

표의 21~25년차는 존속기간 연장 등이 있는 경우를 위한 구간이다. 일반 특허의 법정 만료는 출원일 후 20년이다.

추가 규칙:

- 설정·연차료 추가납부는 정상기한 경과 후 1개월마다 3%씩, 최대 18% 가산된다.
- 정상납부기간이 지나지 않은 연차료를 3년분 이상 일괄 납부하면 총액의 10%를 차감하는 제도가 있다.
- 전자등록증을 선택한 신규 설정등록은 현재 안내상 2029-12-31까지 설정등록료에서 최대 10,000원을 차감한다.
- 개인·중소기업·공공연구기관 등은 조건에 따라 면제·감면이 가능하다. 감면은 출원인의 명칭이나 법인 규모만으로 추정하지 말고 아래 기준과 증명서류를 확인한다.

공식표: [특허로 수수료정보](https://kporc.kipo.go.kr/smart/jsp/ka/menu/fee/main/FeeMain01.do), [특허료 등의 징수규칙 별표 1](https://www.law.go.kr/LSW/flDownload.do?bylClsCd=110201&flSeq=140032169&gubun=)

#### 중소기업 및 조건부 감면

2026-08-09 현재 대한민국 특허 관납료에는 중소기업 감면이 있다. **중소기업이라는 이유만으로 모든 비용이 같은 비율로 자동 감면되는 것은 아니며**, 절차·연차·증빙·한시 제도의 종료일을 각각 확인해야 한다.

| 대상 절차 | 감면율 | 핵심 요건과 적용 범위 |
|---|---:|---|
| 중소기업의 출원료·심사청구료·최초 3년분 특허료 | 70% | 「중소기업기본법」 제2조제1항의 중소기업이어야 하고 감면 신청 및 증명이 필요하다. |
| 중소기업의 4년분부터 존속기간까지의 연차료 | 50% | 각 연차료 납부 시점에 감면대상과 증빙을 확인한다. |
| 직무발명보상 우수기업 또는 지식재산 경영인증을 받은 중소기업의 4~9년분 연차료 | 70% | 한시 제도. **납입개시일이 2029-02-28까지인 건**에 적용한다. 일반 중소기업 50% 감면보다 우대되는 구간이다. |
| 사업 개시일부터 3년 이내에 한 특허출원의 우선심사 신청료 | 70% | 중소기업, 연간 10건 한도. **2027-12-31까지 우선심사를 신청하는 경우**에 적용한다. 사업 개시 전의 출원도 규정상 포함될 수 있다. |
| 중소기업과 비중소기업이 계약에 따라 수행한 공동연구 결과물의 출원료·심사청구료·최초 3년분 특허료 | 50% | 계약에 따른 공동연구와 결과물의 공동출원·공동절차임을 증명해야 한다. 단순 공동출원이라는 이유만으로 적용하지 않는다. |

공식 근거: [특허료 등의 징수규칙 별표 5 — 상시 감면](https://www.law.go.kr/LSW/flDownload.do?bylClsCd=110201&flSeq=157343787), [별표 6 — 한시 감면](https://www.law.go.kr/LSW/flDownload.do?bylClsCd=110201&flSeq=161936905&gubun=), [특허로 수수료정보](https://kporc.kipo.go.kr/smart/jsp/ka/menu/fee/main/FeeMain01.do)

감면 적용 시 주의사항:

- 중소기업 여부는 [중소기업현황정보시스템](https://sminfo.mss.go.kr/)의 중소기업확인서 등 공식 증명서류로 확인한다. 사업자등록증, 중소기업확인서, 재무자료 등 실제로 요구되는 서류는 절차 시점의 특허로 안내를 따른다.
- 과거에 증명서류를 제출하여 첨부를 생략할 수 있는 경우에도 지식재산처가 재확인을 요구할 수 있다. **증명서류 제출 생략과 중소기업 자격의 영구 보장은 서로 다르다.** 기업 규모·독립성·관계기업 변동이나 인증 만료를 계속 추적한다.
- 공동출원·공동권리는 **모든 공동출원인 또는 공동권리자가 해당 비용의 면제·감면 대상일 때만** 각자의 감면율을 평균한 평균감면율을 적용한다. 계산 중 소수점은 올림 처리한다.
- 감면은 출원서·심사청구서·특허료 납부서 등 해당 절차에서 감면 사유를 표시하고 필요한 증빙을 갖추어 적용받는 방식으로 관리한다. 시스템이 알아서 항상 최저 금액을 부과한다고 가정하지 않는다.
- 정상납부기간을 넘긴 추가납부·권리회복 단계, 수년분 일괄납부, 여러 감면 사유가 겹치는 경우에는 단순히 할인율을 더하지 말고 특허로에서 산출된 고지액을 최종값으로 사용한다.
- 중소기업 요건을 벗어난 뒤 일정 기간 중소기업으로 보는 법정 유예가 적용될 수 있지만, 제외사유와 관계기업 조건이 있으므로 자동으로 3년 유예라고 판정하지 않는다.

자동화에는 최소한 다음 정보를 별도 저장한다.

```text
discount_eligibility_type
discount_rate_expected
discount_rate_applied
eligibility_checked_at
eligibility_effective_from
eligibility_valid_until
proof_document_type
proof_issued_at
proof_valid_until
joint_applicant_discount_rates[]
official_fee_before_discount
official_fee_after_discount
discount_rule_version
discount_source
```

#### 청구항 10개인 국내출원 예시

- 전자 국어출원: 46,000원
- 심사청구: 166,000 + 51,000×10 = 676,000원
- 최초 3년 설정등록료: `(13,000 + 12,000×10)×3 = 399,000원`
- 출원부터 설정등록까지 관납료 합계: **약 1,121,000원**
- 전자등록증 10,000원 차감이 적용되면 **약 1,111,000원**
- 등록 후 청구항 10개를 그대로 유지해 일반 존속기간인 20년까지 모든 연차료를 납부한다고 단순 합산하면, 출원·심사·1~20년분 관납료는 **약 11,749,000원**이다. 감면, 일괄납부 10% 차감, 전자등록증 차감, 가산료 및 청구항 변동은 반영하지 않은 값이다.

동일한 예시에서 출원부터 각 납부 시점까지 중소기업 요건을 계속 충족하고, 현재 감면 제도가 바뀌지 않는다고 가정하면 다음과 같다.

- 출원료 70% 감면: 46,000원 → 13,800원
- 심사청구료 70% 감면: 676,000원 → 202,800원
- 최초 3년분 특허료 70% 감면: 399,000원 → 119,700원
- 출원부터 설정등록까지 감면 후 관납료: **약 336,300원**
- 4~20년분 연차료에 50% 감면을 계속 적용한 단순 합계: **약 5,314,000원**
- 출원·심사·1~20년분 전체 단순 합계: **약 5,650,300원**

이 중소기업 예시는 전자등록증 최대 10,000원 차감, 3년분 이상 연차료 일괄납부 10% 차감, 직무발명보상 우수기업·지식재산 경영인증의 4~9년분 우대, 가산료 및 청구항 변동을 반영하지 않았다. 실제 장기비용은 매 납부 시점의 중소기업 자격과 당시 규정으로 다시 계산한다.

이는 우선권, 보정, 기간연장, 우선심사, 재심사, 심판 및 대리인 보수 등을 제외한 단순 예시다.

### 8.2 PCT 국제단계 관납료 — 한국 지식재산처를 수리관청으로 하는 예

| 비용 | 2026-08-09 기준 |
|---|---:|
| 송달료 | 45,000원 |
| 국제출원료 | 30매까지 1,330 CHF |
| 30매 초과료 | 초과 1매당 15 CHF |
| 국제조사료 — 한국지식재산처, 한국어 | 450,000원 |
| 국제조사료 — 한국지식재산처, 영어 | 1,200,000원 |
| 선택적 국제예비심사 — 한국 | 심사료 450,000원 + 취급료 377,000원 = 827,000원 |

국제출원료는 전자출원 형식에 따른 감액이 있을 수 있고, CHF 환산액·취급료·다른 국제조사기관의 조사료는 변동될 수 있다. **대한민국 중소기업이라는 사실만으로 PCT 국제단계 수수료가 일괄 감면되는 것은 아니다.** WIPO의 국제출원료 90% 감면은 신청인의 국적·거주지와 국가별 소득·출원 건수 등 별도 기준에 따른 제도이며, 중소기업 여부와는 다른 기준이다. 국제단계에는 연차료가 없고, 이후 국가별 국내단계 비용이 발생한다.

한국어로 출원하고 한국지식재산처를 ISA로 선택한 단순 기본합계는 **495,000원 + 1,330 CHF**이며, 30매 초과료와 전자출원 감액 전 금액이다. 국제예비심사까지 한국에 청구하면 여기에 827,000원을 더한다.

공식표: [특허로 PCT 국제출원 수수료](https://kporc.kipo.go.kr/smart/jsp/ka/menu/fee/main/FeeMain01.do), [WIPO PCT Fees](https://www.wipo.int/en/web/pct-system/fees/index)

### 8.3 PCT 한국 국내단계 비용

- 국내단계 전자 국어번역문 제출에 따른 국가수수료: 46,000원
- 심사청구: 166,000원 + 청구항당 51,000원
- 이후 설정등록료·연차료: 국내출원과 동일한 표
- PCT 국제출원이 대한민국 국내단계에 진입한 뒤에는 국내출원의 중소기업 감면 규칙을 동일하게 검토한다. 국제단계에서 감면받지 못했더라도 국내단계의 출원료·심사청구료·특허료는 별도로 감면대상이 될 수 있다.
- 별도 민간비용: 국어 번역, 한국대리인, 보정·의견서 대응 등

공식 근거: [WIPO 대한민국 국가편 수수료표](https://pctlegal.wipo.int/eGuide/view-doc.xhtml?doc-code=KR&doc-lang=en&doc-type=annex)

### 8.4 실제 예산에서 빠뜨리기 쉬운 민간비용

- 발명 인터뷰와 선행기술조사
- 명세서, 청구항, 도면 작성
- 국내·PCT·각 국가의 대리인 수임료
- 번역 및 번역 검수
- 의견제출통지 대응, 보정, 면담
- 우선심사, 기간연장, 재심사, 심판, 무효·취소 대응
- 양도·명의변경·실시권·질권 등록
- 국가별 설정등록료와 매년 연차료

따라서 예산은 `관납료`, `국내대리인`, `해외대리인`, `번역`, `기타절차`를 분리하고, `예상`, `고지`, `납부`, `환급` 금액을 각각 저장한다.

## 9. 자동화용 상태 모델

관청의 원문 상태를 보존하면서 다음과 같이 정규화하면 관리가 쉽다.

| 정규화 상태 | 의미 | 권리 행사 가능 여부 |
|---|---|---|
| `unpublished_pending` | 미공개 출원 계속 중 | 특허권 없음. 자사 로그인 자료에서만 확인될 수 있음 |
| `published_unexamined` | 공개됐으나 심사 미청구 또는 심사 전 | 특허권 없음 |
| `under_examination` | 심사청구 후 심사 중 | 특허권 없음 |
| `response_due` | 의견제출통지 등 대응 필요 | 특허권 없음, 마감 위험 |
| `grant_fee_due` | 특허결정 후 설정등록료 미납 | 아직 특허권 없음 |
| `registered_active` | 설정등록되고 유지 확인 | 원칙적으로 행사 가능. 청구항·심판·실시권 제한은 별도 확인 |
| `payment_overdue_in_grace` | 연차료 정상기한 경과, 추가납부 가능기간 | 법적 효과가 소급 변동할 수 있는 위험상태. 단순 `active` 금지 |
| `appeal_or_trial_pending` | 거절불복, 취소, 무효 등 계속 중 | 원출원·권리 상태와 심판을 병행 표시 |
| `withdrawn` | 자진 취하 또는 심사미청구 취하간주 | 출원 계속 아님 |
| `abandoned_or_forfeited` | 포기·등록료 미납 등으로 권리취득 중단 | 권리 없음 |
| `rejected_final` | 거절 확정 | 권리 없음 |
| `expired_term` | 법정 존속기간 만료 | 권리 없음 |
| `lapsed_nonpayment` | 연차료 미납으로 소멸 | 회복 기록 여부 확인 |
| `invalidated_or_cancelled` | 무효·취소 확정 | 전부 또는 청구항별 범위 확인 |

`등록`, `소멸`, `거절` 같은 한글 원문값을 덮어쓰지 말고 `status_raw`와 `status_normalized`를 함께 저장한다.

## 10. 최소 데이터 스키마

### 10.1 국내 사건

```text
jurisdiction
right_type
application_number
filing_date
priority_claims[]
earliest_priority_date
publication_number
publication_date
applicants[]
inventors[]
current_right_holders[]
examination_request_date
examination_request_deadline
latest_office_action_type
latest_office_action_date
response_deadline_official
response_deadline_calculated
decision_type
decision_date
decision_service_date
registration_number
registration_date
grant_publication_date
claim_count_current
discount_eligibility_type
discount_rate_applied
discount_eligibility_checked_at
discount_proof_valid_until
discount_rule_version
annuity_paid_through_year
next_annuity_normal_deadline
annuity_grace_deadline
statutory_expiry_date
extended_expiry_date
status_raw
status_normalized
terminal_reason
terminal_date
appeal_trial_numbers[]
source
source_checked_at
evidence
confidence
```

### 10.2 PCT와 국가단계

```text
pct_application_number
international_filing_date
wo_publication_number
international_publication_date
earliest_priority_date
priority_document_deadline
isr_transmittal_date
written_opinion_date
article19_deadline
demand_deadline
iprp_date
target_countries[]
national_phase_deadline_by_country{}
national_phase_entries[] {
  country,
  local_application_number,
  entry_date,
  translation_filed,
  local_status,
  local_registration_number,
  local_annuity_deadline,
  source_checked_at
}
```

## 11. 자동 판정에서 금지할 추론

- 공개 검색 결과가 0건이라고 “출원이 없다”고 단정하지 않는다.
- `특허결정`을 `등록·유효`로 바꾸지 않는다.
- `등록`만 보고 연차료, 무효·취소, 법정만료를 생략하지 않는다.
- WO 공개를 해외 특허 등록으로 세지 않는다.
- PCT 지정국 전체를 실제 국가단계 진입국으로 간주하지 않는다.
- PATENTSCOPE에 국가단계 표시가 없다고 미진입을 확정하지 않는다.
- 한 국가의 패밀리 상태를 다른 국가에 복사하지 않는다.
- 발명의 명칭이 같다고 동일 권리로 합치지 않는다.
- 출원인 표기만 보고 현재 권리자를 확정하지 않는다.
- 통지서 원문 없이 의견서 마감일을 확정하지 않는다.
- 수수료를 전년도 표나 제3자 블로그 값으로 자동 납부하지 않는다.

## 12. 권장 조사 절차

1. 조사 대상 법인의 정확한 명칭, 특허고객번호, 과거 상호, 관계회사, 양도인·양수인 후보를 정리한다.
2. KIPRIS에서 공개된 국내 출원·등록을 찾고 출원번호를 기준키로 만든다.
3. 로그인된 특허로의 관련 사건목록과 대조하여 미공개·공개 전 종료 사건을 보완한다.
4. 각 등록권리는 등록원부로 현재 권리자, 소멸, 이전, 질권 등 핵심 사실을 확인한다.
5. 우선권·패밀리·PCT 번호를 연결한다.
6. PATENTSCOPE/ePCT에서 국제단계 문서와 기한을 확인한다.
7. 목표 국가마다 현지 관청에서 국내단계 진입과 현재 상태를 확인한다.
8. 모든 통지서 기반 마감과 연차료 마감에 사전경보를 생성한다.
9. 충돌·누락·불확실성은 자동으로 숨기지 말고 예외목록으로 사람에게 올린다.
10. 결과물에 조회일과 증거 파일 또는 URL을 남겨 재현 가능하게 만든다.

## 13. 운영 경보 권장값

법정기한을 바꾸는 값이 아니라 내부 업무경보다.

- 국내우선권·PCT 12개월: D-120, D-90, D-60, D-30, D-14, D-7, D-1
- 심사청구 3년: D-180, D-90, D-30, D-14, D-7
- 의견제출·보정: 공식 통지서 등록 즉시 + D-30, D-14, D-7, D-3, D-1
- 설정등록료: 결정서 수령 즉시 + D-30, D-14, D-7, D-1
- 연차료: D-180, D-90, D-30, D-14, D-7, D-1; 정상기한 경과 시 매주 위험경보
- PCT 국가단계: D-270, D-180, D-120, D-90, D-60, D-30, D-14, D-7, D-1

마감일 하루 전 한 번만 알리는 방식은 번역·해외대리인 선임·의사결정에 필요한 시간을 확보하지 못한다.

## 14. 공식 참조 링크 모음

- [KIPRIS](https://www.kipris.or.kr/khome/main.do)
- [KIPRIS 검색 도움말 — 특허](https://www.kipris.or.kr/khome/board/help/searchByRights.do?tab=patent)
- [KIPRIS Plus](https://plus.kipris.or.kr/)
- [특허로](https://www.patent.go.kr/)
- [특허로 수수료정보](https://kporc.kipo.go.kr/smart/jsp/ka/menu/fee/main/FeeMain01.do)
- [특허로 등록절차 안내](https://kporc.kipo.go.kr/smart/jsp/ka/menu/guide/main/GuideMain0202.do)
- [국가법령정보센터 — 특허법](https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%ED%8A%B9%ED%97%88%EB%B2%95)
- [WIPO PCT 개요](https://www.wipo.int/en/web/pct-system/introduction)
- [PATENTSCOPE](https://patentscope.wipo.int/search/en/search.jsf)
- [ePCT](https://pct.wipo.int/ePCT/)
- [WIPO PCT 공식 기한 계산기](https://pct.wipo.int/ePCTExternal/pages/PctTimeline.xhtml)
- [WIPO 국가별 국내단계 진입기한](https://www.wipo.int/en/web/pct-system/texts/time_limits)
- [WIPO PCT Applicant's Guide](https://pctlegal.wipo.int/eGuide/)
- [WIPO 대한민국 국가단계편](https://pctlegal.wipo.int/eGuide/view-doc.xhtml?doc-code=KR&doc-lang=en&doc-type=annex)
- [WIPO PCT 수수료](https://www.wipo.int/en/web/pct-system/fees/index)

---

### 문서 갱신 규칙

이 문서는 최소 분기 1회, 그리고 다음 사건이 있을 때 즉시 재검증한다.

- 특허법·시행령·시행규칙·특허료 등의 징수규칙 개정
- 지식재산처 수수료표 갱신
- WIPO PCT Fee Table 또는 대한민국 National Chapter 갱신
- 자동화 결과와 통지서·등록원부가 불일치한 사례 발견

문서의 금액과 기한을 코드에 직접 복사해 영구 상수로 두지 말고, `rule_version`, `effective_from`, `checked_at`, `official_source`가 있는 규칙 테이블로 관리한다.
