import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


ROOT = Path(__file__).resolve().parents[1]
VERIFY_PUBLICATION = (
    ROOT / ".agents/skills/download-kipris-publications/scripts/verify_publication_pdf.py"
)


def write_pdf(path, text):
    """Write a one-page fixture with a character map for PDF text extraction."""
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    character_map = DecodedStreamObject()
    mappings = "\n".join(f"<{index:02X}> <{ord(char):04X}>" for index, char in enumerate(text, 1))
    character_map.set_data(
        f"1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
        f"{len(text)} beginbfchar\n{mappings}\nendbfchar\n".encode("ascii")
    )
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
        NameObject("/ToUnicode"): character_map,
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
    })
    content = DecodedStreamObject()
    codes = bytes(range(1, len(text) + 1)).hex()
    content.set_data(f"BT /F1 12 Tf 10 250 Td <{codes}> Tj ET".encode("ascii"))
    page[NameObject("/Contents")] = content
    writer.write(path)


class DocumentVerificationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def verify_publication(self, document, number, kind="application", *extra):
        result = subprocess.run(
            [sys.executable, str(VERIFY_PUBLICATION), "--pdf", str(document),
             "--expected-kind", kind, "--application-number", number, *extra],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        return result.returncode, json.loads(result.stdout)

    def test_publication_requires_matching_kind_and_number(self):
        document = self.root / "publication.pdf"
        write_pdf(document, "공개특허공보 10-2099-0000001")

        code, result = self.verify_publication(document, "10-2099-0000001")
        self.assertEqual(code, 0, result)
        self.assertTrue(result["ok"])

        code, result = self.verify_publication(document, "10-2099-0000002")
        self.assertEqual(code, 2)
        self.assertTrue(any("application number not found" in error for error in result["errors"]))

        code, result = self.verify_publication(
            document, "10-2099-0000001", "grant", "--registration-number", "10-0000001"
        )
        self.assertEqual(code, 2)
        self.assertTrue(any("등록특허공보 marker not found" in error for error in result["errors"]))

    def test_audit_only_clears_missing_documents_that_pass_checks(self):
        evidence = self.root / "evidence"
        index = evidence / "_index"
        index.mkdir(parents=True)
        register = self.root / "1. 등록원부"
        publication = self.root / "2. 특허본문"
        register.mkdir()
        publication.mkdir()
        (register / "등록원부_h1_10-0000001_261203.pdf").write_bytes(b"invalid PDF")
        write_pdf(publication / "특허본문_h1_10-0000001.pdf", "등록특허공보 10-0000009")
        write_pdf(publication / "특허본문_h2_10-0000009.pdf", "등록특허공보 10-0000002")
        write_pdf(publication / "특허본문_h3_10-0000003.pdf", "등록특허공보 10-0000003")

        snapshot = index / "ledger_snapshot.json"
        snapshot.write_text(json.dumps({"rights": [
            {"h_number": 1, "status": "등록", "registration_number": "10-0000001",
             "missing_documents": ["등록원부", "특허본문"]},
            {"h_number": 2, "status": "등록", "registration_number": "10-0000002",
             "missing_documents": ["특허본문"]},
            {"h_number": 3, "status": "등록", "registration_number": "10-0000003",
             "missing_documents": ["특허본문"]},
        ]}), encoding="utf-8")
        config = self.root / "config.json"
        config.write_text(json.dumps({
            "configured": True,
            "paths": {"deployment_root": str(self.root), "evidence_root": str(evidence)},
        }), encoding="utf-8")
        report = self.root / "audit.json"
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/audit_documents.py"), "--out", str(report)],
            env={**os.environ, "PATENT_OPS_CONFIG": str(config)},
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        findings = json.loads(report.read_text(encoding="utf-8"))["files"]
        flagged = {entry["name"] for entry in findings if entry["issues"]}
        self.assertEqual(flagged, {
            "등록원부_h1_10-0000001_261203.pdf",
            "특허본문_h1_10-0000001.pdf",
            "특허본문_h2_10-0000009.pdf",
        })
        rights = json.loads(snapshot.read_text(encoding="utf-8"))["rights"]
        self.assertEqual(
            [right["missing_documents"] for right in rights],
            [["등록원부", "특허본문"], ["특허본문"], []],
        )

    def test_audit_reports_duplicates_and_publications_outside_their_folder(self):
        evidence = self.root / "evidence"
        (evidence / "_index").mkdir(parents=True)
        (evidence / "_index" / "ledger_snapshot.json").write_text('{"rights": []}', encoding="utf-8")
        publication = self.root / "2. 특허본문"
        other = self.root / "6. 출원·심사·권리변경"
        publication.mkdir()
        other.mkdir()
        write_pdf(publication / "특허본문_h1_10-0000001.pdf", "(12) 등록특허공보 10-0000001")
        (publication / "특허본문_h2_10-0000001.pdf").write_bytes(
            (publication / "특허본문_h1_10-0000001.pdf").read_bytes())
        (publication / "misnamed.pdf").write_bytes(b"not checked further")
        write_pdf(other / "misplaced.pdf", "(12) 공개특허공보(A)")
        write_pdf(other / "notice.pdf", "인용발명: 공개특허공보 제10-2099-0000001호")
        config = self.root / "config.json"
        config.write_text(json.dumps({
            "configured": True,
            "paths": {"deployment_root": str(self.root), "evidence_root": str(evidence)},
        }), encoding="utf-8")
        report = self.root / "audit.json"
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/audit_documents.py"), "--out", str(report)],
            env={**os.environ, "PATENT_OPS_CONFIG": str(config)},
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        findings = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(findings["dups"], [[
            "2. 특허본문/특허본문_h1_10-0000001.pdf", "2. 특허본문/특허본문_h2_10-0000001.pdf"]])
        self.assertEqual(
            [entry["name"] for entry in findings["files"] if "파일명 규칙 불일치" in entry["issues"]],
            ["misnamed.pdf"])
        self.assertEqual(findings["misplaced_publications"], ["6. 출원·심사·권리변경/misplaced.pdf"])

    def test_ledger_update_checks_guard_and_preserves_source(self):
        source = self.root / "ledger.xlsx"
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "권리별 작업대장"
        sheet.append(["ID", "Value"])
        sheet.append(["fixture-1", "before"])
        workbook.save(source)
        original = source.read_bytes()
        config = self.root / "config.json"
        config.write_text(json.dumps({
            "configured": True,
            "paths": {"deployment_root": str(self.root)},
            "ledger": {"current_filename": source.name},
        }), encoding="utf-8")
        edits = self.root / "edits.json"
        output = self.root / "result.xlsx"
        env = {**os.environ, "PATENT_OPS_CONFIG": str(config)}
        command = [sys.executable, str(ROOT / "scripts/ledger_edit.py"), str(edits), "--out", str(output)]

        for expected, code in (("wrong", 1), ("before", 0)):
            with self.subTest(expected=expected):
                edits.write_text(json.dumps({
                    "guards": [{"sheet": sheet.title, "cell": "B2", "expect": expected}],
                    "writes": [{"sheet": sheet.title, "range": "B2", "values": [["after"]]}],
                }), encoding="utf-8")
                result = subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(output.is_file(), code == 0)
                self.assertEqual(source.read_bytes(), original)

        edited = load_workbook(output)
        self.addCleanup(edited.close)
        self.assertEqual(edited[sheet.title]["B2"].value, "after")
