"""저장된 국내 상표 조회 JSON을 현재 대장의 상표 시트에 반영한다."""
from __future__ import annotations

import argparse
import io
import json
import re
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.cell.rich_text import CellRichText
from openpyxl.utils import get_column_letter

from document_catalog import configured_path, current_ledger_path, load_config, next_ledger_filename


SHEET = "상표"
FIELDS = {
    "title": "명칭",
    "application_number": "출원번호",
    "registration_number": "등록번호",
    "classes": "지정상품류",
    "status": "특허로 상태(원문)",
    "application_date": "출원일자",
    "registration_date": "등록일자",
    "checked_on": "최종조회일",
}
IDENTIFIERS = ("application_number", "registration_number")
NUMBER_PATTERNS = {
    "application_number": r"40-?(\d{4})-?(\d{7})",
    "registration_number": r"40-?(\d{7})(?:-?0000)?",
}


def iso_date(value: str) -> str:
    return date.fromisoformat(value).isoformat()


def normalize(row: dict, source: str) -> dict[str, str]:
    if not isinstance(row, dict) or row.keys() - FIELDS.keys():
        raise ValueError(f"{source}의 항목 이름을 확인하세요.")
    result = {}
    for key, value in row.items():
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(f"{source}의 {FIELDS[key]} 값을 문자열로 지정하세요.")
        value = value.strip()
        if not value:
            continue
        if key in NUMBER_PATTERNS:
            match = re.fullmatch(NUMBER_PATTERNS[key], value, flags=re.ASCII)
            if not match or int(match.group(match.lastindex)) == 0:
                raise ValueError(f"{source}의 {FIELDS[key]} 형식을 확인하세요.")
            value = "40-" + "-".join(match.groups())
        elif key.endswith("_date") or key == "checked_on":
            value = iso_date(value)
        elif key == "classes":
            codes = re.split(r"\s*,\s*", value)
            if any(not re.fullmatch(r"[0-9]{1,2}", code) or not int(code) for code in codes):
                raise ValueError(f"{source}의 지정상품류를 쉼표로 구분한 숫자로 지정하세요.")
            value = ", ".join(f"{code:02}" for code in sorted({int(code) for code in codes}))
        result[key] = value
    return result


def merge(rows: list[dict], entry: dict, *, strict: bool = False) -> None:
    matches = [i for i, row in enumerate(rows) if any(
        key in entry and row.get(key) == entry[key] for key in IDENTIFIERS
    )]
    if not matches:
        rows.append(entry)
        return

    existing = sorted((rows[i] for i in matches), key=lambda row: row.get("checked_on", ""))
    linked = [*existing, entry]
    checked_fields = FIELDS if strict else IDENTIFIERS
    for key in checked_fields:
        if len({row[key] for row in linked if key in row}) > 1:
            identifiers = ", ".join(entry[key] for key in IDENTIFIERS if key in entry)
            raise ValueError(f"{identifiers}의 {FIELDS[key]} 값이 서로 다릅니다.")
    if entry.get("checked_on", "") < existing[-1].get("checked_on", ""):
        raise ValueError("기존 상표 행보다 조회일이 오래된 자료입니다.")
    rows[matches[0]] = {key: value for row in linked for key, value in row.items()}
    for i in reversed(matches[1:]):
        del rows[i]


def evidence_rows(payload: dict) -> list[dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("checked_on"), str):
        raise ValueError("조회일 checked_on을 지정하세요.")
    checked_on = iso_date(payload["checked_on"])
    rows = []
    for group, required in (("registrations", "registration_number"), ("applications", "application_number")):
        entries = payload.get(group)
        if not isinstance(entries, list):
            raise ValueError(f"{group}을 배열로 지정하세요.")
        group_rows = []
        for i, entry in enumerate(entries, start=1):
            source = f"{group} {i}행"
            row = normalize(entry, source)
            if required not in row:
                raise ValueError(f"{source}에 {FIELDS[required]}가 없습니다.")
            row["checked_on"] = checked_on
            merge(group_rows, row, strict=True)
        for row in group_rows:
            merge(rows, row)
    return rows


def existing_rows(sheet) -> list[dict]:
    values = sheet.values
    if next(values, ()) != tuple(FIELDS.values()):
        raise ValueError("기존 상표 시트의 머리글이 명령에서 사용하는 형식과 다릅니다.")
    rows = []
    seen = {key: set() for key in IDENTIFIERS}
    for i, values in enumerate(values, start=2):
        if all(value is None for value in values):
            continue
        row = normalize(dict(zip(FIELDS, values)), f"상표 {i}행")
        ids = {key: row[key] for key in IDENTIFIERS if key in row}
        if not ids or any(value in seen[key] for key, value in ids.items()):
            raise ValueError(f"상표 {i}행에 식별번호가 없거나 중복됩니다.")
        for key, value in ids.items():
            seen[key].add(value)
        rows.append(row)
    return rows


def write_rows(workbook, rows: list[dict]) -> None:
    if SHEET in workbook:
        sheet = workbook[SHEET]
    else:
        sheet = workbook.create_sheet(SHEET)
        sheet.append(tuple(FIELDS.values()))
        sheet.freeze_panes = "A2"
        for column, width in enumerate((36, 20, 17, 20, 24, 14, 14, 14), start=1):
            sheet.column_dimensions[get_column_letter(column)].width = width

    for row_number, row in enumerate(rows, start=2):
        for column, key in enumerate(FIELDS, start=1):
            cell = sheet.cell(row_number, column)
            cell.value = row.get(key)
            if cell.value is not None:
                cell.data_type = "s"
    if sheet.max_row > len(rows) + 1:
        sheet.delete_rows(len(rows) + 2, sheet.max_row - len(rows) - 1)
    sheet.auto_filter.ref = sheet.dimensions


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="구조화한 상표 출원·심사와 등록 조회 JSON")
    parser.add_argument("--save", action="store_true", help="새 대장에 저장합니다. 생략하면 건수만 확인합니다.")
    args = parser.parse_args()
    config = load_config()
    root = configured_path(config["paths"]["deployment_root"]).resolve()
    source = current_ledger_path(config, root)
    try:
        incoming = evidence_rows(json.loads(args.evidence.read_text(encoding="utf-8-sig")))
        workbook = load_workbook(source, rich_text=True)
        previous = existing_rows(workbook[SHEET]) if SHEET in workbook else []
        rows = previous.copy()
        for row in incoming:
            merge(rows, row)
        print(f"상표 대조 {len(incoming)}건, 대장 {len(previous)}건 → {len(rows)}건")
        if rows == previous:
            print("변경 0건")
        elif args.save:
            # Preserve explicit empty text through the XLSX writer's round trip.
            for sheet in workbook:
                for cells in sheet.iter_rows():
                    for cell in cells:
                        if cell.value == "":
                            cell.value = CellRichText([""])
            write_rows(workbook, rows)
            stem = re.sub(r"_\d+$", "", source.stem)
            stem = re.sub(r"(?<!\d)20\d{6}(?!\d)", date.today().strftime("%Y%m%d"), stem)
            stem = re.sub(r"_codex$", "_agent", stem)
            if not stem.endswith("_agent"):
                stem += "_agent"
            out = root / next_ledger_filename(root, stem + ".xlsx")
            content = io.BytesIO()
            workbook.save(content)
            with out.open("xb") as file:
                file.write(content.getbuffer())
            print(f"저장 {out}")
        else:
            print("미리보기 결과를 저장하려면 --save를 사용하세요.")
    except (OSError, ValueError) as error:
        parser.exit(2, f"상표 대장 반영 중단. {error}\n")
    return 0


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
