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
