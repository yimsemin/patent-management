#!/usr/bin/env python3
"""Verify a PatentGo register-copy delivery (ZIP, or a single PDF for one registration) without modifying it."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


REGISTRATION_RE = re.compile(r"^(\d{2})(\d{7})(?:(\d{2})(\d{2}))?$")


def normalize_registration_number(value: str) -> tuple[str, str]:
    digits = re.sub(r"\D", "", value)
    match = REGISTRATION_RE.fullmatch(digits)
    if not match:
        raise ValueError(
            f"Invalid registration number {value!r}; expected 2+7 digits "
            "with optional 2+2 trailing digits."
        )
    right_type, serial, suffix1, suffix2 = match.groups()
    suffix1 = suffix1 or "00"
    suffix2 = suffix2 or "00"
    canonical = f"{right_type}-{serial}-{suffix1}-{suffix2}"
    filename_token = f"{right_type}{serial}{suffix1}{suffix2}"
    return canonical, filename_token


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def verify_archive(archive: Path, requested_values: list[str]) -> dict[str, object]:
    normalized: dict[str, str] = {}
    for value in requested_values:
        canonical, token = normalize_registration_number(value)
        normalized[canonical] = token
    result: dict[str, object] = {
        "archive": archive.name,
        "archive_size_bytes": archive.stat().st_size,
        "sha256": sha256_file(archive),
        "requested_registration_numbers": sorted(normalized),
        "matched_files": {},
        "missing_registration_numbers": [],
        "extra_pdf_files": [],
        "invalid_pdf_files": [],
        "zip_integrity_error": None,
        "success": False,
    }
    with zipfile.ZipFile(archive) as delivery:
        bad_member = delivery.testzip()
        if bad_member:
            result["zip_integrity_error"] = bad_member
        pdf_members = [member for member in delivery.infolist()
                       if not member.is_dir() and member.filename.lower().endswith(".pdf")]
        matched_names: set[str] = set()
        for canonical, token in normalized.items():
            matches = [member for member in pdf_members if token in Path(member.filename).name]
            if len(matches) == 1:
                member = matches[0]
                result["matched_files"][canonical] = member.filename
                matched_names.add(member.filename)
            elif len(matches) == 0:
                result["missing_registration_numbers"].append(canonical)
            else:
                result["matched_files"][canonical] = [member.filename for member in matches]
                result["missing_registration_numbers"].append(canonical)
        for member in pdf_members:
            with delivery.open(member) as stream:
                if stream.read(5) != b"%PDF-":
                    result["invalid_pdf_files"].append(member.filename)
            if member.filename not in matched_names:
                result["extra_pdf_files"].append(member.filename)
    result["success"] = not any([
        result["zip_integrity_error"], result["missing_registration_numbers"],
        result["extra_pdf_files"], result["invalid_pdf_files"],
    ])
    return result


def verify_single_pdf(pdf: Path, requested_values: list[str]) -> dict[str, object]:
    """Single register copies arrive as one PDF instead of a ZIP."""
    if len(requested_values) != 1:
        raise ValueError("A single PDF delivery matches exactly one --registration-number.")
    canonical, _ = normalize_registration_number(requested_values[0])
    serial = canonical.split("-")[1]
    raw = pdf.read_bytes()
    try:
        from pypdf import PdfReader
        text = " ".join((page.extract_text() or "") for page in PdfReader(str(pdf)).pages)
    except Exception as error:
        text = "__read_error__:" + str(error)
    compact = "".join(text.split())
    checks = {
        "pdf_header": raw.startswith(b"%PDF-"),
        "register_title": "등록원부" in compact,
        "registration_number": serial in compact,
    }
    return {
        "archive": pdf.name,
        "archive_size_bytes": len(raw),
        "sha256": sha256_file(pdf),
        "requested_registration_numbers": [canonical],
        "mode": "single_pdf",
        "checks": checks,
        "success": all(checks.values()),
    }


def write_record(path: Path, result: dict[str, object]) -> None:
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite existing record: {path}")
    if not path.parent.is_dir():
        raise FileNotFoundError(f"Record directory does not exist: {path.parent}")
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify a PatentGo delivery ZIP and match PDF names to registration numbers."
    )
    parser.add_argument("--archive", required=True, type=Path, help="Path to the delivery ZIP, or a single PDF for one registration")
    parser.add_argument("--registration-number", required=True, action="append",
                        dest="registration_numbers", help="Expected registration number; repeat for each patent")
    parser.add_argument("--record", type=Path, help="Optional path for a new JSON verification record")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if not args.archive.is_file():
        print(f"Archive not found: {args.archive}", file=sys.stderr)
        return 2
    try:
        if args.archive.suffix.lower() == ".pdf":
            result = verify_single_pdf(args.archive, args.registration_numbers)
        else:
            result = verify_archive(args.archive, args.registration_numbers)
        if args.record:
            write_record(args.record, result)
    except (ValueError, FileExistsError, FileNotFoundError, zipfile.BadZipFile, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
