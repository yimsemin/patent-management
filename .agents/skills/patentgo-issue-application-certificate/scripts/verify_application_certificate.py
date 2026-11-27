#!/usr/bin/env python3
"""Validate an Internet-issued Korean certificate of application PDF."""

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
    raise SystemExit("pypdf is required to verify application certificate PDFs") from exc


def compact(value: str) -> str:
    return re.sub(r"[^0-9A-Z가-힣]", "", (value or "").upper())


def application_tokens(value: str) -> list[str]:
    normalized = compact(value)
    if normalized.startswith("PCTKR"):
        if not re.fullmatch(r"PCTKR\d{4}\d{6}", normalized):
            raise ValueError(f"Invalid PCT application number {value!r}.")
        return [normalized]
    digits = re.sub(r"\D", "", value)
    if not re.fullmatch(r"10\d{11}", digits):
        raise ValueError(
            f"Invalid application number {value!r}; expected 10-YYYY-NNNNNNN or PCT/KRYYYY/NNNNNN."
        )
    return [digits, digits[2:]]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--expected-application", required=True)
    parser.add_argument("--expected-applicant", required=True)
    parser.add_argument("--json", dest="json_path", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = args.pdf.resolve()
    if not path.is_file():
        print(json.dumps({"valid": False, "errors": ["file_not_found"]}, ensure_ascii=False))
        return 2
    try:
        expected_tokens = application_tokens(args.expected_application)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    raw = path.read_bytes()
    try:
        reader = PdfReader(str(path))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:
        print(json.dumps({"valid": False, "errors": [f"pdf_read_error:{exc}"]}, ensure_ascii=False))
        return 2

    normalized_text = compact(text)
    applicant = compact(args.expected_applicant)
    issue_match = re.search(r"발급번호(\d\d\d{4}\d+)", normalized_text)
    dates = re.findall(r"(20\d{2})년\s*(\d{1,2})월\s*(\d{1,2})일", text)
    issued_date = None
    if dates:
        year, month, day = dates[-1]
        issued_date = f"{int(year):04d}-{int(month):02d}-{int(day):02d}"

    text_layer = bool(normalized_text)
    required_checks = {
        "pdf_header": raw.startswith(b"%PDF"),
        "has_pages": len(reader.pages) >= 1,
        "text_layer": text_layer,
        "certificate_title": "출원사실증명원" in normalized_text and "CERTIFICATEOFAPPLICATION" in normalized_text,
        "application_number": any(token in normalized_text for token in expected_tokens),
        "applicant": applicant in normalized_text,
        "issue_number": bool(issue_match),
        "issue_date": bool(issued_date),
    }
    advisory_checks = {
        "issuer": "지식재산처장" in normalized_text or "특허청장" in normalized_text,
        "internet_security_notice": "인터넷으로발급" in normalized_text and "PATENTGOKR" in normalized_text,
    }
    checks = {**required_checks, **advisory_checks}
    errors = [name for name, passed in required_checks.items() if not passed]
    warnings = [name for name, passed in advisory_checks.items() if not passed]
    result = {
        "valid": not errors,
        "visual_review_required": not text_layer,
        "file_name": path.name,
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest().upper(),
        "pages": len(reader.pages),
        "expected_application": args.expected_application,
        "detected_issue_number": issue_match.group(1) if issue_match else None,
        "detected_issue_date": issued_date,
        "metadata": {str(key): str(value) for key, value in (reader.metadata or {}).items()},
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_path:
        record = args.json_path.resolve()
        if record.exists():
            print(f"Refusing to overwrite existing record: {record}", file=sys.stderr)
            return 2
        if not record.parent.is_dir():
            print(f"Record directory does not exist: {record.parent}", file=sys.stderr)
            return 2
        record.write_text(rendered + "\n", encoding="utf-8")
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
