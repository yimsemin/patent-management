#!/usr/bin/env python3
"""Verify a KIPRIS grant or application publication PDF."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError as exc:
    raise SystemExit("pypdf is required to verify publication PDFs") from exc


def normalize_number(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", value or "").upper()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--expected-kind", required=True, choices=("grant", "application"))
    parser.add_argument("--application-number", required=True)
    parser.add_argument("--registration-number")
    parser.add_argument("--record", type=Path, help="Optional JSON result path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    errors: list[str] = []
    path = args.pdf.resolve()

    if not path.is_file():
        print(json.dumps({"ok": False, "errors": [f"PDF not found: {path}"]}, ensure_ascii=False, indent=2))
        return 2

    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            errors.append("file does not start with %PDF-")

    try:
        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        first_text = "\n".join((page.extract_text() or "") for page in reader.pages[:3])
    except Exception as exc:
        page_count = 0
        first_text = ""
        errors.append(f"PDF parse failed: {exc}")

    if page_count < 1:
        errors.append("PDF has no pages")

    compact = normalize_number(first_text)
    app_norm = normalize_number(args.application_number)
    reg_norm = normalize_number(args.registration_number or "")

    if app_norm not in compact:
        errors.append(f"application number not found: {args.application_number}")

    if args.expected_kind == "grant":
        detected_kind = "grant" if "등록특허공보" in first_text else "unknown"
        if detected_kind != "grant":
            errors.append("등록특허공보 marker not found")
        if not args.registration_number:
            errors.append("registration number is required for grant publications")
        elif reg_norm not in compact:
            errors.append(f"registration number not found: {args.registration_number}")
    else:
        detected_kind = "application" if "공개특허공보" in first_text else "unknown"
        if detected_kind != "application":
            errors.append("공개특허공보 marker not found")

    result = {
        "ok": not errors,
        "file_name": path.name,
        "expected_kind": args.expected_kind,
        "detected_kind": detected_kind,
        "application_number": args.application_number,
        "registration_number": args.registration_number,
        "page_count": page_count,
        "file_size": path.stat().st_size,
        "sha256": sha256_file(path),
        "extracted_chars_first_3_pages": len(first_text),
        "errors": errors,
    }

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print(payload)
    if args.record:
        record = args.record.resolve()
        if record.exists():
            print(f"Refusing to overwrite existing record: {record}", file=sys.stderr)
            return 2
        if not record.parent.is_dir():
            print(f"Record directory does not exist: {record.parent}", file=sys.stderr)
            return 2
        record.write_text(payload + "\n", encoding="utf-8")
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
