"""현재 대장을 복사해 셀 값을 고치고 새 대장 XLSX로 저장한다.

사용: python scripts/ledger_edit.py <edits.json> [--dry-run] [--out 경로]

edits.json:
  {
    "proposed": "회사명_특허리스트_YYYYMMDD_agent.xlsx",   // 번호 없는 파일명. 생략하면 현재 대장 이름에서 번호를 뺀 이름
    "guards": [{"sheet": "권리별 작업대장", "cell": "F52", "expect": "10-2099-0000001"}],  // 틀리면 쓰기 전에 중단
    "writes": [{"sheet": "권리별 작업대장", "range": "G52", "values": [["10-0000001"]]}]
  }

저장 파일명은 `document_catalog.py next-ledger`와 같은 규칙으로 정한다(--out이 있으면 그 경로). 저장 뒤 시트별 바뀐 셀,
작업대장 중복 번호, 수식 오류를 출력한다. 검증이 끝나면 `document_catalog.py use-ledger <파일명>`으로 현재 대장을 바꾼다.
셀 값만 바꾸며 서식은 openpyxl이 보존하는 범위(글꼴·채움·열 너비·틀 고정·숫자 형식)를 따른다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_catalog import configured_path, current_ledger_path, load_config, next_ledger_filename  # noqa: E402

try:
    from openpyxl import load_workbook
    from openpyxl.utils.cell import range_boundaries
except ImportError:  # pragma: no cover
    raise SystemExit("openpyxl이 없습니다. 프로젝트 루트에서 `uv sync`를 실행하세요.")

ERROR_TOKENS = re.compile(r"#(REF|VALUE|NAME|DIV|N/A)")


def sheet_values(workbook, name: str) -> list[list]:
    return [list(row) for row in workbook[name].iter_rows(values_only=True)]


def apply_write(workbook, write: dict) -> None:
    sheet = workbook[write["sheet"]]
    min_col, min_row, max_col, max_row = range_boundaries(write["range"])
    values = write["values"]
    if len(values) != max_row - min_row + 1 or any(len(row) != max_col - min_col + 1 for row in values):
        raise SystemExit(f"중단: {write['sheet']}!{write['range']}의 크기와 values 크기가 다릅니다.")
    for r, row in enumerate(values):
        for c, value in enumerate(row):
            sheet.cell(row=min_row + r, column=min_col + c).value = value


def count_changes(before: list[list], after: list[list], name: str) -> None:
    changed, sample = 0, []
    for i in range(max(len(before), len(after))):
        old_row = before[i] if i < len(before) else []
        new_row = after[i] if i < len(after) else []
        for j in range(max(len(old_row), len(new_row))):
            old = old_row[j] if j < len(old_row) else None
            new = new_row[j] if j < len(new_row) else None
            if old != new:
                changed += 1
                if len(sample) < 40:
                    sample.append(f"  {name} 행{i + 1} 열{j + 1}: {str(old)[:40]!r} -> {str(new)[:50]!r}")
    print(f"{name}: 바뀐 셀 {changed}개")
    print("\n".join(sample))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("edits")
    parser.add_argument("--dry-run", action="store_true", help="저장하지 않고 검증 결과만 출력")
    parser.add_argument("--out", help="저장 경로(기본은 배포 루트의 next-ledger 이름)")
    args = parser.parse_args()

    edits = json.loads(Path(args.edits).read_text(encoding="utf-8"))
    config = load_config()
    root = configured_path(config["paths"]["deployment_root"]).resolve()
    source = current_ledger_path(config, root)
    workbook = load_workbook(source)

    for guard in edits.get("guards", []):
        actual = workbook[guard["sheet"]][guard["cell"]].value
        if str(actual if actual is not None else "") != str(guard["expect"]):
            raise SystemExit(f"중단: {guard['sheet']}!{guard['cell']} 값이 {actual!r}이며 기대값 {guard['expect']!r}과 다릅니다.")
    before = {}
    for write in edits.get("writes", []):
        name = write["sheet"]
        if name not in before:
            before[name] = sheet_values(workbook, name)
        apply_write(workbook, write)

    if args.out:
        out = Path(args.out).resolve()
    else:
        proposed = edits.get("proposed") or re.sub(r"_\d+(?=\.xlsx$)", "", config["ledger"]["current_filename"], flags=re.IGNORECASE)
        out = root / next_ledger_filename(root, proposed)

    for name, original_values in before.items():
        count_changes(original_values, sheet_values(workbook, name), name)
    ledger = sheet_values(workbook, "권리별 작업대장")
    ids = [row[0] for row in ledger[1:]]
    errors = len(ERROR_TOKENS.findall(json.dumps(ledger, ensure_ascii=False, default=str)))
    print(f"권리별 작업대장: {len(ids)}행, 중복 번호 {len(ids) - len(set(ids))}, 수식 오류 {errors}")

    if args.dry_run:
        print(f"(dry-run) 저장하지 않음. 저장 예정: {out}")
        return 0
    if out.exists():
        raise SystemExit(f"중단: 출력 파일이 이미 있습니다: {out}")
    workbook.save(out)
    print(f"저장: {out}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
