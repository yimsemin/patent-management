"""특허로 조회 결과를 로컬 스냅샷과 대조한다.

입력은 표준입력의 한 줄 한 건 `종류,식별번호,값`이다. 종류와 값:
  app,<출원번호>,<상태>        출원/심사 조회
  reg,<등록번호>,             등록 조회
  pct,<국제출원번호>,<상태>    PCT 조회
  due,<등록번호>,<마감기한 YYYY.MM.DD>,<금액>   연차등록대상
금액에는 천 단위 쉼표를 써도 된다. 형식이 틀리거나 해석하지 못한 상태는 차이로 보고한다.
국내 식별번호는 숫자를 비교하고 등록번호의 `-00-00` 접미는 무시한다.
PCT 국제출원번호는 수리관청 코드를 포함하며 대소문자와 구분자는 무시한다.
스냅샷은 설정의 `paths.evidence_root/_index/ledger_snapshot.json`에서 읽는다.
"""
from __future__ import annotations

import json
import re
import sys

from document_catalog import configured_path, load_config


def digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def reg_key(value: str | None) -> str:
    """등록번호를 `10-1234567`(포털 `10-1234567-00-00` 포함) 숫자 키로 정규화한다."""
    return digits(re.sub(r"-00-00$", "", (value or "").strip()))


def pct_key(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def portal_status(text: str) -> str | None:
    if text.startswith("취하"):
        return "거절/취하"
    if "재심사중" in text:
        return "출원"
    if text.startswith("거절"):
        return "거절/취하"
    if text.startswith(("등록결정", "진행중")):
        return "출원"
    if text.startswith("등록"):
        return "등록"
    return None


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    config = load_config()
    snapshot_path = configured_path(config["paths"]["evidence_root"]) / "_index" / "ledger_snapshot.json"
    if not snapshot_path.is_file():
        print(f"스냅샷이 없습니다: {snapshot_path}", file=sys.stderr)
        return 1
    rights = json.loads(snapshot_path.read_text(encoding="utf-8"))["rights"]
    by_app = {digits(r.get("application_number")): r for r in rights if r.get("application_number")}
    by_reg = {reg_key(r.get("registration_number")): r for r in rights if r.get("registration_number")}
    pct_numbers = {pct_key(r["application_number"]) for r in rights
                   if r["country"] == "PCT" and r.get("application_number")}
    rows = [[cell.strip() for cell in line.split(",", 3)] for line in sys.stdin if line.strip()]
    seen_app: set[str] = set()
    seen_reg: set[str] = set()
    out: list[str] = []
    for row in rows:
        if len(row) < 2 or not row[1] or row[0] not in ("app", "reg", "pct", "due"):
            out.append(f"입력 형식 오류로 대조하지 않음: {','.join(row)}")
            continue
        kind, number = row[:2]
        value = row[2] if len(row) > 2 else ""
        if kind == "app":
            ident = digits(number)
            seen_app.add(ident)
            right = by_app.get(ident)
            if right is None:
                out.append(f"대장에 없는 출원 {number} ({value})")
            elif portal_status(value) is None:
                out.append(f"해석하지 못한 상태 h{right['h_number']} {number}: 대장 {right['status']} / 포털 {value or '(빈 값)'}")
            elif right["status"] != portal_status(value) \
                    and not (portal_status(value) == "등록" and right["status"] == "소멸"):
                out.append(f"상태 차이 h{right['h_number']} {number}: 대장 {right['status']} / 포털 {value}")
        elif kind == "reg":
            ident = reg_key(number)
            seen_reg.add(ident)
            if ident not in by_reg:
                out.append(f"대장에 없는 등록 {number}")
        elif kind == "pct":
            if pct_key(number) not in pct_numbers:
                out.append(f"대장에 없는 PCT {number}")
        elif kind == "due":
            right = by_reg.get(reg_key(number))
            if right is None:
                out.append(f"대장에 없는 연차 대상 {number}")
                continue
            due = digits(value)
            ledger_due = digits(right.get("annuity_due_date"))
            amount = digits(row[3]) if len(row) > 3 else ""
            if ledger_due != due:
                out.append(f"연차 기한 차이 h{right['h_number']}: 대장 {right.get('annuity_due_date')} / 포털 마감 {value}")
            if not amount:
                out.append(f"연차 금액이 없어 대조하지 않음 h{right['h_number']}")
            elif digits(str(right.get("annuity_amount"))) != amount:
                out.append(f"연차 금액 차이 h{right['h_number']}: 대장 {right.get('annuity_amount')} / 포털 {row[3]}")
    domestic = [r for r in rights if r["country"] == "KR" and r.get("application_number")]
    if seen_app:
        missing = [f"h{r['h_number']} {r['application_number']}" for r in domestic
                   if digits(r["application_number"]) not in seen_app and r["status"] in ("출원",)]
        out.extend(f"포털 출원/심사 조회에 없는 대장 출원 {m}" for m in missing)
    if seen_reg:
        missing = [f"h{r['h_number']} {r['registration_number']}" for r in domestic
                   if r.get("registration_number") and r["status"] == "등록"
                   and reg_key(r["registration_number"]) not in seen_reg]
        out.extend(f"포털 등록 조회에 없는 대장 등록 {m}" for m in missing)
    print(f"대조 {len(rows)}행, 차이 {len(out)}건")
    for line in out:
        print("- " + line)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
