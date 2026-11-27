#!/usr/bin/env python3
"""Validate a Korean patent or trademark certificate PDF (electronic or Internet-issued)."""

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
    raise SystemExit("pypdf is required to verify patent certificate PDFs") from exc


def normalize(value: str) -> str:
    return re.sub(r"\s+", "", value or "")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--expected-registration", required=True)
    parser.add_argument("--expected-owner", required=True)
    parser.add_argument("--json", dest="json_path", type=Path)
    parser.add_argument("--right", choices=("patent", "trademark"), default="patent")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = args.pdf.resolve()
    if not path.is_file():
        print(json.dumps({"valid": False, "errors": ["file_not_found"]}, ensure_ascii=False))
        return 2
    raw = path.read_bytes()
    errors: list[str] = []
    try:
        reader = PdfReader(str(path))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:
        print(json.dumps({"valid": False, "errors": [f"pdf_read_error:{exc}"]}, ensure_ascii=False))
        return 2
    compact = normalize(text)
    expected_registration = normalize(args.expected_registration)
    expected_owner = normalize(args.expected_owner)
    issue_match = re.search(r"발급번호[:：]?(\d-\d-\d{4}-\d+)", compact)
    dates = re.findall(r"(20\d{2})년(\d{1,2})월(\d{1,2})일", compact)
    issued_date = None
    if dates:
        year, month, day = dates[-1]
        issued_date = f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    titles = {"patent": ("특허증", "CERTIFICATEOFPATENT"),
              "trademark": ("상표등록증", "CERTIFICATEOFTRADEMARKREGISTRATION")}[args.right]
    metadata = {str(key): str(value) for key, value in (reader.metadata or {}).items()}
    # 전자등록증(수신함 PDF)은 발급번호·인터넷 발급 문구가 없고 특허증은 작성자가 KIPI다(상표등록증은 작성자가 담당자 이름). 인터넷 발급본(온라인등록증)은 발급번호·문구가 모두 있다.
    kind = "online" if issue_match else "electronic"
    checks = {
        "pdf_header": raw.startswith(b"%PDF"),
        "has_pages": len(reader.pages) >= 1,
        "certificate_title": titles[0] in compact and titles[1] in compact.upper(),
        "registration_number": expected_registration in compact,
        "issue_date": bool(issued_date),
        "owner": expected_owner in compact,
        "issuer": "지식재산처장" in compact or "특허청장" in compact,
    }
    if kind == "online":
        checks["issue_number"] = True
        checks["internet_security_notice"] = "인터넷으로발급" in compact and "patent.go.kr" in compact.lower()
    elif args.right == "patent":
        checks["electronic_author_kipi"] = metadata.get("/Author", "").upper() == "KIPI"
    errors.extend(name for name, passed in checks.items() if not passed)
    result = {
        "valid": not errors,
        "file_name": path.name,
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest().upper(),
        "pages": len(reader.pages),
        "expected_registration": args.expected_registration,
        "kind": kind,
        "detected_issue_number": issue_match.group(1) if issue_match else None,
        "detected_issue_date": issued_date,
        "metadata": metadata,
        "checks": checks,
        "errors": errors,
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
