"""특허로 조회 결과를 로컬 스냅샷과 대조한다.

입력은 표준입력의 한 줄 한 건 `종류,식별번호,값`이다. 종류와 값:
  app,<출원번호>,<상태>        출원/심사 조회
  reg,<등록번호>,             등록 조회
  pct,<국제출원번호>,<상태>    PCT 조회
  due,<등록번호>,<마감기한 YYYY.MM.DD>,<금액>   연차등록대상
식별번호는 숫자만 비교한다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "local" / "evidence" / "_index" / "ledger_snapshot.json"
STATUS_MAP = {"등록": "등록", "등록결정": "출원", "진행중": "출원", "재심사": "출원",
              "거절": "거절/취하", "취하": "거절/취하"}


def digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def portal_status(text: str) -> str | None:
    for key, mapped in STATUS_MAP.items():
        if text.startswith(key) or key in text:
            return mapped
    return None


def main() -> int:
    if not SNAPSHOT.is_file():
        print("스냅샷이 없습니다: local/evidence/_index/ledger_snapshot.json", file=sys.stderr)
        return 1
    rights = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["rights"]
    by_app = {digits(r.get("application_number")): r for r in rights if r.get("application_number")}
    by_reg = {digits(r.get("registration_number")): r for r in rights if r.get("registration_number")}
    rows = [line.strip().split(",") for line in sys.stdin if line.strip()]
    seen_app: set[str] = set()
    seen_reg: set[str] = set()
    seen_pct: set[str] = set()
    out: list[str] = []
    for row in rows:
        kind, ident = row[0], digits(row[1])
        value = row[2] if len(row) > 2 else ""
        if kind == "app":
            seen_app.add(ident)
            right = by_app.get(ident)
            if right is None:
                out.append(f"대장에 없는 출원 {row[1]} ({value})")
            elif portal_status(value) and right["status"] != portal_status(value) \
                    and not (portal_status(value) == "등록" and right["status"] == "소멸"):
                out.append(f"상태 차이 h{right['h_number']} {row[1]}: 대장 {right['status']} / 포털 {value}")
        elif kind == "reg":
            seen_reg.add(ident)
            if ident not in by_reg:
                out.append(f"대장에 없는 등록 {row[1]}")
        elif kind == "pct":
            seen_pct.add(ident)
            right = by_app.get(ident)
            if right is None:
                out.append(f"대장에 없는 PCT {row[1]}")
        elif kind == "due":
            right = by_reg.get(ident)
            if right is None:
                out.append(f"대장에 없는 연차 대상 {row[1]}")
                continue
            due = digits(value)
            ledger_due = digits(right.get("annuity_due_date"))
            amount = digits(row[3]) if len(row) > 3 else ""
            if ledger_due != due:
                out.append(f"연차 기한 차이 h{right['h_number']}: 대장 {right.get('annuity_due_date')} / 포털 마감 {value}")
            if amount and digits(str(right.get("annuity_amount"))) != amount:
                out.append(f"연차 금액 차이 h{right['h_number']}: 대장 {right.get('annuity_amount')} / 포털 {row[3]}")
    domestic = [r for r in rights if r["country"] == "KR" and r.get("application_number")]
    if seen_app:
        missing = [f"h{r['h_number']} {r['application_number']}" for r in domestic
                   if digits(r["application_number"]) not in seen_app and r["status"] in ("출원",)]
        out.extend(f"포털 출원/심사 조회에 없는 대장 출원 {m}" for m in missing)
    if seen_reg:
        missing = [f"h{r['h_number']} {r['registration_number']}" for r in domestic
                   if r.get("registration_number") and r["status"] == "등록"
                   and digits(r["registration_number"]) not in seen_reg]
        out.extend(f"포털 등록 조회에 없는 대장 등록 {m}" for m in missing)
    print(f"대조 {len(rows)}행, 차이 {len(out)}건")
    for line in out:
        print("- " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
