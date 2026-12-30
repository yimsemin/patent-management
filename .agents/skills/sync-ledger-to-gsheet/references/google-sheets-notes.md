# 구글 시트 커넥터 메모

## 도구 구분
- Drive 커넥터는 파일 생성·이름 변경·읽기만 한다. 셀 쓰기에는 Sheets 커넥터(`update_values`, `update_formulas`, `update_spreadsheet`, `get_values`, `get_spreadsheet`)가 필요하다.
- 쓰기 권한은 커넥터 계정 기준이다. 브라우저에 로그인된 계정과 다를 수 있다.

## 쓰기 규칙
- `update_values`와 `update_formulas`는 입력을 시트 UI처럼 해석한다. 숫자처럼 보이는 식별번호(`12345678`, `201110123456.7`)는 앞에 `'`를 붙인다. `10-2011-0123456` 같은 하이픈 번호는 그대로 문자열이다.
- 날짜 문자열(`2026-10-13`)은 날짜로 저장된다. 날짜 열에 `yyyy-mm-dd` 서식을 따로 준다.
- `1, 2, 3`처럼 숫자를 쉼표로 나열한 값은 날짜(`2001, 2, 3`)로 바뀐다. 앞에 `'`를 붙인다.
- 수식은 상대 참조와 `A2:A1000`처럼 끝 행을 적는다(`A2:A` 열린 범위는 XLSX 백업과 호환되지 않을 수 있다).
- `null`은 건너뛰고 `""`은 지운다.
- 수식은 한 행에 쓴 뒤 `update_spreadsheet`의 `copyPaste`(`PASTE_FORMULA`)로 아래로 채운다.
- 범위가 그리드를 넘으면 실패한다. 열이 모자라면 먼저 `appendDimension`으로 늘린다(기본 26열).

## 서식 요청의 함정
- `fields` 마스크에 괄호를 쓰지 않는다. `userEnteredFormat(backgroundColor)`는 거절되고 `userEnteredFormat.backgroundColor,userEnteredFormat.textFormat`처럼 쓴다.
- 요청 묶음은 원자적이다. 하나라도 틀리면 전체가 적용되지 않는다.
- 조건부 서식 한 규칙의 `ranges`는 같은 시트만 가능하다. 시트마다 규칙을 따로 만든다.
- 색은 `red/green/blue` 0~1 값이다.

## 토큰 절약
- 시트 값은 파일에서 만든 배열을 그대로 쓴다. 대화에 다시 타이핑하거나 `\u` 이스케이프로 바꾸지 않는다.
- 갱신은 `sheet_sync.py diff`의 변경 구간만 쓴다. 한 호출은 약 25행 이하로 나눈다.
- 읽기 검증은 필요한 구간만 `get_values`로 읽는다. `get_spreadsheet`는 `fields`를 지정하지 않으면 크다.

## 반영 때 확인할 것
- 행을 추가하면 같은 행의 수식 열을 `copyPaste`(`PASTE_FORMULA`)로 채운다. 연차료 납부이력 I열과 기한 일정 E·G~I열을 빠뜨리기 쉽다. 쓴 뒤 수식 열 값을 읽어 빈 칸이 없는지 본다.
- `확인 필요` 탭 열은 구분·우선순위·번호(h)·출원국·식별번호·확인 사항·권장 조치·근거다. 행 추가는 `append_values`, 해결된 항목은 `deleteDimension`으로 행을 지운다.
- 설정에 시트 ID가 없으면 Drive 커넥터 `search_files`(사용자가 알려 준 제목, 스프레드시트 형식)로 찾아 사용자 확인을 받고 `gsheet.spreadsheet_id`에 저장한다.
