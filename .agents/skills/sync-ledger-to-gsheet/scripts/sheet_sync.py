"""로컬 증빙(스냅샷·등록원부 파싱·문서 점검·비용 내역)에서 구글 시트용 행 배열을 만들고 마지막 반영본과 비교한다.

명령
  build               탭별 행 배열을 <evidence>/_index/gsheet_target.json 으로 저장하고 요약만 출력
  diff                build를 다시 실행한 뒤 gsheet_state.json(마지막 반영본)과 셀 단위로 비교해 바뀐 구간만 출력
  mark-pushed         현재 target을 state로 확정(커넥터 쓰기 성공 뒤에 실행)

patches의 각 항목은 {"tab", "range", "values"}이며 시트 커넥터 update_values에 그대로 넣는다. 바뀐 셀이 있는 열은 세로로,
같은 행 범위의 인접 열은 직사각형으로 합친다. new_rows는 수식 열을 아래로 채워야 할 새 행이다.
spreadsheet_id는 설정 `gsheet.spreadsheet_id`(선택)다.
값은 UTF-8 한글 그대로 출력한다(이스케이프하지 않는다). 수식 열(작업대장 AD~AT, 이력 I, 비용 J, 기한 E·G·H·I)은 다루지 않는다.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
from document_catalog import configured_path, load_config  # noqa: E402
from procedure_deadlines import compute as compute_procedure, load_data as load_procedure_data  # noqa: E402

TAB_LEDGER, TAB_FEES, TAB_COSTS, TAB_DUE = "권리별 작업대장", "연차료 납부이력", "비용 내역", "기한 일정"
LEDGER_VALUE_COLUMNS = 29  # 권리별 작업대장에서 스크립트가 쓰는 값 열 수(머리글 `번호(h)`~`최종확인일`). 수식·입력 열은 그 오른쪽이다
NUMERIC_ID = re.compile(r"^[\d.]+$")  # 숫자로만 된 식별번호(해외 번호 등)는 앞에 '를 붙여 문자열로 보존


def cost_skipped(status: str) -> bool:
    """비용 내역 '확정 여부'가 연차료 이력과 중복(`연차료 이력에 포함`)이거나 자사 권리가 아닌(`… 외`) 건은 시트에서 뺀다."""
    return status == "연차료 이력에 포함" or status.endswith(" 외")


def keep_text(value):
    if isinstance(value, str) and NUMERIC_ID.match(value):
        return "'" + value
    return value


def col_letter(index: int) -> str:
    letters = ""
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def paths():
    config = load_config()
    evidence = configured_path(config["paths"]["evidence_root"]).resolve()
    return config, evidence, evidence / "_index"


def doc_states(audit: dict, rights: list[dict]) -> dict[int, list[str]]:
    by_h: dict[int, dict[str, list[dict]]] = {}
    for entry in audit.get("files", []):
        if "h" in entry:
            by_h.setdefault(entry["h"], {}).setdefault(entry["kind"], []).append(entry)
    out = {}
    for r in rights:
        h, country, status = int(r["h_number"]), r.get("country"), r.get("status")
        docs = by_h.get(h, {})
        reg = docs.get("등록원부")
        body = docs.get("특허본문")
        cert = docs.get("특허증")
        app = docs.get("출원증")
        if reg:
            reg_state = "보유(최신 %s)" % max(e.get("ymd") or "" for e in reg)
        else:
            reg_state = "미보유" if country == "KR" and status in ("등록", "소멸") else ("해당 없음(해외)" if status in ("등록", "소멸") else "해당 없음")
        if body:
            t = body[0].get("doctype", "")
            body_state = {"등록공보": "공고전문", "공개공보": "공개전문", "출원서": "출원서 원본", "명세서만": "명세서만(공보 아님)", "이미지": "스캔 이미지"}.get(t, "기타(통지서·접수증·해외공보)")
        else:
            body_state = "미보유"
        if cert:
            cert_state = "스캔본(전자등록증 교체 필요)" if cert[0].get("doctype") == "이미지" else "전자등록증"
        elif country == "KR" and status == "등록":
            cert_state = "미보유"
        else:
            cert_state = "해당 없음"
        if app:
            app_state = "보유"
        else:
            app_state = "미보유" if country in ("KR", "PCT") and status in ("출원", "기한만료") else "해당 없음"
        out[h] = [reg_state, body_state, cert_state, app_state]
    return out


def build() -> dict:
    _, evidence, index = paths()
    snapshot = json.loads((index / "ledger_snapshot.json").read_text(encoding="utf-8"))
    rights = snapshot["rights"]
    audit_files = sorted((evidence / "전수조사").glob("*/문서점검.json"))
    register_files = sorted((evidence / "전수조사").glob("*/등록원부_파싱.json"))
    audit = json.loads(audit_files[-1].read_text(encoding="utf-8")) if audit_files else {"files": []}
    register = json.loads(register_files[-1].read_text(encoding="utf-8")) if register_files else {}
    costs_path = index / "비용내역.json"
    costs = json.loads(costs_path.read_text(encoding="utf-8")) if costs_path.exists() else []
    costs = [c for c in costs if not cost_skipped(c[11])]
    docs = doc_states(audit, rights)

    fee_filed = {int(h) for h, item in register.items() if (item or {}).get("pending_annual_fee")}
    procedure = compute_procedure(rights, load_procedure_data(evidence), fee_filed=fee_filed)

    ledger = []
    for r in sorted(rights, key=lambda x: int(x["h_number"])):
        h = int(r["h_number"])
        step = procedure[h]
        ledger.append([
            h, r.get("country"), r.get("status"), r.get("portal_status") or "", r.get("title") or "",
            keep_text(r.get("application_number") or ""), keep_text(r.get("registration_number") or ""),
            r.get("application_date") or "", r.get("registration_date") or "", r.get("expiration_date") or "",
            r.get("claim_count") or (register.get(str(h)) or {}).get("claims") or "",
            r.get("owner") or (register.get(str(h)) or {}).get("owner") or "", r.get("agent") or "", r.get("patent_grade") or "",
            r.get("grade_source") or "", step["family"], step["priority"], step["step"], step["step_date"],
            r.get("application_field") or "", r.get("expected_effect") or "",
            r.get("annuity_due_date") or "", r.get("annuity_year") or "", r.get("annuity_amount") or "",
            *docs[h], r.get("last_confirmed") or "",
        ])

    for row in ledger:
        if len(row) != LEDGER_VALUE_COLUMNS:
            raise SystemExit(f"작업대장 값 열 수가 LEDGER_VALUE_COLUMNS({LEDGER_VALUE_COLUMNS})와 다르다: h{row[0]}는 {len(row)}열")

    fees = []
    for h, item in sorted(register.items(), key=lambda x: int(x[0])):
        reg_no = "'" + (item.get("file", "").split("_")[2] if item.get("file") else "")
        for f in item["fees"]:
            note = f["note"].replace("(", " ").replace(")", "").strip()
            fees.append([int(h), reg_no, f["years"] + "년분", f["period_start"], f["period_end"], f["amount"], note, f["paid"]])

    today = datetime.date.today()
    due = []
    for r in rights:
        if r.get("status") == "등록" and r.get("annuity_due_date"):
            d = datetime.date.fromisoformat(str(r["annuity_due_date"])[:10])
            if (d - today).days <= 180:
                pend = (register.get(str(r["h_number"])) or {}).get("pending_annual_fee") or ""
                due.append([int(r["h_number"]), "'" + (r.get("registration_number") or ""), r.get("annuity_year") or "",
                            d.isoformat(), r.get("annuity_amount") or "", f"{pend} 접수" if pend else ""])
    due.sort(key=lambda x: x[3])
    return {TAB_LEDGER: ledger, TAB_FEES: fees, TAB_COSTS: costs, TAB_DUE: due}


def tab_layout(tab: str, row: list) -> list[tuple[str, list]]:
    """행 배열을 시트의 값 열 구간(수식 열 제외)으로 자른다: [(시작열 문자, 값 목록)]."""
    if tab == TAB_LEDGER:
        return [("A", row[:LEDGER_VALUE_COLUMNS])]
    if tab == TAB_FEES:
        return [("A", row[:8])]
    if tab == TAB_COSTS:
        return [("A", row[:9]), ("K", row[10:13])]
    if tab == TAB_DUE:
        return [("A", row[:4]), ("F", row[4:5]), ("J", row[5:6])]
    return [("A", row)]


def command_build(_args) -> int:
    _, _, index = paths()
    target = build()
    (index / "gsheet_target.json").write_text(json.dumps(target, ensure_ascii=False), encoding="utf-8")
    for tab, rows in target.items():
        print(f"{tab}: {len(rows)}행")
    return 0


FORMULA_COLUMNS = {TAB_LEDGER: "AD:AT", TAB_FEES: "I", TAB_COSTS: "J", TAB_DUE: "E, G:I"}
GAP_BRIDGE = 2  # 바뀐 셀 사이에 바뀌지 않은 행이 이만큼 이하이면 한 구간으로 합친다(값은 target과 같아 안전하다)


def row_cells(tab: str, row: list) -> dict[int, object]:
    cells: dict[int, object] = {}
    for start, values in tab_layout(tab, row):
        first = ord(start) - 65
        for offset, value in enumerate(values):
            cells[first + offset] = value
    return cells


def cell_patches(tab: str, target: list[list], old: list[list]) -> tuple[list[dict], list[int]]:
    """target과 old(마지막 반영본)를 셀 단위로 비교해 최소 patch와 새 행 번호를 낸다."""
    changed: dict[tuple[int, int], object] = {}
    new_rows: list[int] = []
    for i, row in enumerate(target):
        cells = row_cells(tab, row)
        if i >= len(old):
            new_rows.append(i + 2)
            continue
        before = row_cells(tab, old[i])
        changed.update({(i, col): value for col, value in cells.items() if before.get(col) != value})
    for i in range(len(target), len(old)):  # 줄어든 행은 비운다
        changed.update({(i, col): "" for col in row_cells(tab, old[i])})

    def value_at(i: int, col: int):
        return row_cells(tab, target[i]).get(col, "") if i < len(target) else ""

    runs: dict[int, list[list[int]]] = {}
    for col in sorted({col for _, col in changed}):
        rows = sorted(i for i, c in changed if c == col)
        merged = [[rows[0], rows[0]]]
        for i in rows[1:]:
            if i - merged[-1][1] - 1 <= GAP_BRIDGE:
                merged[-1][1] = i
            else:
                merged.append([i, i])
        runs[col] = merged
    blocks: list[tuple[int, int, int, int]] = []  # (첫 열, 끝 열, 첫 행, 끝 행)
    for col in sorted(runs):
        for r1, r2 in runs[col]:
            if blocks and blocks[-1][1] == col - 1 and blocks[-1][2:] == (r1, r2):
                blocks[-1] = (blocks[-1][0], col, r1, r2)
            else:
                blocks.append((col, col, r1, r2))
    patches = []
    for c1, c2, r1, r2 in blocks:
        values = [[value_at(i, col) for col in range(c1, c2 + 1)] for i in range(r1, r2 + 1)]
        patches.append({"tab": tab, "range": f"'{tab}'!{col_letter(c1)}{r1 + 2}:{col_letter(c2)}{r2 + 2}", "values": values})
    if new_rows:  # 새 행은 값 열 구간별로 한 번에 쓴다
        first, last = new_rows[0] - 2, new_rows[-1] - 2
        for start, values in tab_layout(tab, target[first]):
            c1 = ord(start) - 65
            block = [tab_layout(tab, target[i]) for i in range(first, last + 1)]
            index = [seg for seg, _ in tab_layout(tab, target[first])].index(start)
            rows = [item[index][1] for item in block]
            patches.append({"tab": tab, "range": f"'{tab}'!{start}{first + 2}:{col_letter(c1 + len(values) - 1)}{last + 2}", "values": rows})
    return patches, new_rows


def command_diff(args) -> int:
    config, _, index = paths()
    target = build()
    (index / "gsheet_target.json").write_text(json.dumps(target, ensure_ascii=False), encoding="utf-8")
    state_path = index / "gsheet_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    patches, new_rows = [], []
    for tab, rows in target.items():
        tab_patches, rows_added = cell_patches(tab, rows, state.get(tab, []))
        patches += tab_patches
        if rows_added:
            new_rows.append({"tab": tab, "rows": rows_added, "formula_columns": FORMULA_COLUMNS.get(tab, "")})
    shown = patches[: args.limit] if args.limit else patches
    print(json.dumps({"spreadsheet_id": (config.get("gsheet") or {}).get("spreadsheet_id"), "patch_count": len(patches),
                      "patches": shown, "new_rows": new_rows}, ensure_ascii=False))
    return 0


def command_mark(_args) -> int:
    _, _, index = paths()
    (index / "gsheet_state.json").write_text((index / "gsheet_target.json").read_text(encoding="utf-8"), encoding="utf-8")
    print("state 갱신")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build").set_defaults(func=command_build)
    d = sub.add_parser("diff")
    d.add_argument("--limit", type=int, default=0, help="출력할 최대 patch 수(0은 전부)")
    d.set_defaults(func=command_diff)
    sub.add_parser("mark-pushed").set_defaults(func=command_mark)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
