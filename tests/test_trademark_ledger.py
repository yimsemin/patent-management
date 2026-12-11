import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.cell.rich_text import CellRichText


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "trademark_ledger.py"
APP = "40-2099-0000001"
REG = "40-0000001"
CHECKED_ON = "2099-02-01"


class TrademarkLedgerTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "특허리스트_20990101_agent.xlsx"
        self.config = self.root / "config.json"
        self.evidence = self.root / "trademarks.json"
        workbook = Workbook()
        workbook.active.title = "요약"
        workbook.active["A1"] = "=SUM('권리별 작업대장'!A2)"
        rights = workbook.create_sheet("권리별 작업대장")
        rights.append(("번호", "출원번호"))
        rights.append((1, "10-2099-0000001"))
        rights["C2"] = CellRichText([""])
        workbook.create_sheet("확인 필요")
        workbook.save(self.source)
        self.use(self.source)

    def use(self, path):
        self.config.write_text(json.dumps({
            "configured": True,
            "paths": {"deployment_root": str(self.root)},
            "ledger": {"current_filename": path.name},
        }), encoding="utf-8")

    def run_import(self, applications=(), registrations=(), checked_on=CHECKED_ON, *, save=True):
        self.evidence.write_text(json.dumps({
            "checked_on": checked_on, "applications": applications, "registrations": registrations,
        }), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.evidence), *(["--save"] if save else [])],
            env={**os.environ, "PATENT_OPS_CONFIG": str(self.config)},
            capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def saved_path(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        _, output = result.stdout.strip().rsplit("\n저장 ", 1)
        return Path(output)

    def test_merges_portal_lists_and_reimport_creates_no_version(self):
        original = self.source.read_bytes()
        application = {"application_number": APP, "registration_number": REG, "status": "등록",
                       "title": "=표본", "classes": "9, 42, 09", "application_date": "2099-01-01"}
        registration = {"registration_number": "40-0000001-0000", "registration_date": "2099-01-28"}
        preview = self.run_import([application], [registration], save=False)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(list(self.root.glob("*.xlsx")), [self.source])

        out = self.saved_path(self.run_import([application, application], [registration]))
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(json.loads(self.config.read_text(encoding="utf-8"))["ledger"]["current_filename"], self.source.name)
        with out.open("rb") as file:
            book = load_workbook(file)
        self.assertEqual(book.sheetnames, ["요약", "권리별 작업대장", "확인 필요", "상표"])
        self.assertEqual(book["요약"]["A1"].value, "=SUM('권리별 작업대장'!A2)")
        self.assertEqual(book["권리별 작업대장"]["B2"].value, "10-2099-0000001")
        self.assertEqual(book["권리별 작업대장"]["C2"].value, "")
        sheet = book["상표"]
        self.assertEqual(list(sheet.values)[1:], [
            ("=표본", APP, REG, "09, 42", "등록", "2099-01-01", "2099-01-28", CHECKED_ON),
        ])
        self.assertEqual(sheet["A2"].data_type, "s")
        self.assertEqual(sheet.auto_filter.ref, "A1:H2")

        self.use(out)
        before = set(self.root.glob("*.xlsx"))
        repeat = self.run_import([application], [registration])
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertIn("변경 0건", repeat.stdout)
        self.assertEqual(set(self.root.glob("*.xlsx")), before)

    def test_explicit_link_joins_existing_rows_and_preserves_absent_right(self):
        other = "40-2099-0000002"
        out = self.saved_path(self.run_import([
            {"application_number": APP, "title": "표본", "status": "출원", "classes": "9"},
            {"application_number": other, "status": "거절"},
        ], [{"registration_number": REG, "registration_date": "2099-01-28"}]))
        self.use(out)
        out = self.saved_path(self.run_import([
            {"application_number": APP, "registration_number": REG, "status": "등록"},
        ], checked_on="2099-02-02"))
        with out.open("rb") as file:
            book = load_workbook(file)
        self.assertEqual(list(book["상표"].values)[1:], [
            ("표본", APP, REG, "09", "등록", None, "2099-01-28", "2099-02-02"),
            (None, other, None, None, "거절", None, None, CHECKED_ON),
        ])

    def test_rejects_conflicting_links_and_stale_updates_without_saving(self):
        out = self.saved_path(self.run_import([
            {"application_number": APP, "registration_number": REG, "status": "등록"},
        ]))
        self.use(out)
        original = out.read_bytes()
        existing = set(self.root.glob("*.xlsx"))
        for application, checked_on, error in (
            ({"application_number": APP, "registration_number": "40-0000002"}, CHECKED_ON, "등록번호 값이 서로 다릅니다"),
            ({"application_number": APP, "status": "출원"}, "2099-01-31", "조회일이 오래된 자료"),
        ):
            with self.subTest(error=error):
                result = self.run_import([application], checked_on=checked_on)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertEqual(set(self.root.glob("*.xlsx")), existing)
                self.assertEqual(out.read_bytes(), original)
