import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CompareLedgerTest(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT)))
        self.snapshot = folder / "evidence" / "_index" / "ledger_snapshot.json"
        self.snapshot.parent.mkdir(parents=True)
        config = folder / "config.json"
        config.write_text(json.dumps({
            "configured": True,
            "paths": {"evidence_root": str(folder / "evidence")},
        }), encoding="utf-8")
        self.env = {**os.environ, "PATENT_OPS_CONFIG": str(config)}

    def test_reads_configured_snapshot_and_reports_due_date_difference(self):
        self.snapshot.write_text(json.dumps({"rights": [{
            "h_number": 1,
            "country": "KR",
            "application_number": "10-2000-0000001",
            "registration_number": "10-0000001",
            "status": "등록",
            "annuity_due_date": "2027-01-02",
            "annuity_amount": 120000,
        }]}), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "compare_ledger.py")],
            input="due,10-0000001-00-00,2027.01.03,120000\n",
            env=self.env, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "대조 1행, 차이 1건",
            "- 연차 기한 차이 h1: 대장 2027-01-02 / 포털 마감 2027.01.03",
        ])

    def test_reports_missing_snapshot_at_configured_path(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "compare_ledger.py")],
            input="", env=self.env, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(f"스냅샷이 없습니다: {self.snapshot}", result.stderr)

    def test_preserves_receiving_office_in_pct_numbers(self):
        self.snapshot.write_text(json.dumps({"rights": [{
            "h_number": 1,
            "country": "PCT",
            "application_number": "PCT/KR2000/000001",
            "status": "기한만료",
        }]}), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "compare_ledger.py")],
            input="pct,pct-kr2000-000001,진행중\npct,PCT/US2000/000001,진행중\n",
            env=self.env, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "대조 2행, 차이 1건",
            "- 대장에 없는 PCT PCT/US2000/000001",
        ])

    def test_reports_domestic_status_registration_and_amount_differences(self):
        self.snapshot.write_text(json.dumps({"rights": [{
            "h_number": 1,
            "country": "KR",
            "application_number": "10-2000-0000001",
            "registration_number": "10-0000001",
            "status": "등록",
            "annuity_due_date": "2027-01-02",
            "annuity_amount": 120000,
        }]}), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "compare_ledger.py")],
            input=("app,10-2000-0000001,거절결정\n"
                   "reg,10-0000002-00-00\n"
                   "due,10-0000001-00-00,2027.01.02,130000\n"),
            env=self.env, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "대조 3행, 차이 4건",
            "- 상태 차이 h1 10-2000-0000001: 대장 등록 / 포털 거절결정",
            "- 대장에 없는 등록 10-0000002-00-00",
            "- 연차 금액 차이 h1: 대장 120000 / 포털 130000",
            "- 포털 등록 조회에 없는 대장 등록 h1 10-0000001",
        ])

    def test_reports_rows_it_cannot_compare_and_accepts_grouped_amounts(self):
        self.snapshot.write_text(json.dumps({"rights": [{
            "h_number": 1,
            "country": "KR",
            "application_number": "10-2000-0000001",
            "registration_number": "10-0000001",
            "status": "등록",
            "annuity_due_date": "2027-01-02",
            "annuity_amount": 1200000,
        }]}), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "compare_ledger.py")],
            input=("due,10-0000001-00-00,2027.01.02,1,200,000\n"
                   "app,10-2000-0000001,포기\n"
                   "due,10-0000001,2027.01.02\n"
                   "reg\n"
                   "unknown,10-0000001\n"),
            env=self.env, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "대조 5행, 차이 4건",
            "- 해석하지 못한 상태 h1 10-2000-0000001: 대장 등록 / 포털 포기",
            "- 연차 금액이 없어 대조하지 않음 h1",
            "- 입력 형식 오류로 대조하지 않음: reg",
            "- 입력 형식 오류로 대조하지 않음: unknown,10-0000001",
        ])
