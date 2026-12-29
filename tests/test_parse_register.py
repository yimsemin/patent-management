import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_document_verification import write_pdf


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "parse_register.py"


class ParseRegisterTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.register = root / "1. 등록원부"
        self.register.mkdir()
        self.config = root / "config.json"
        self.config.write_text(json.dumps({
            "configured": True,
            "paths": {"deployment_root": str(root), "evidence_root": str(root)},
        }), encoding="utf-8")
        self.output = root / "register.json"
        self.previous = {"2": {"fee_rows": 0, "year_tokens": 1, "pending_filing": "기존 기록"}}
        self.output.write_text(json.dumps(self.previous), encoding="utf-8")

    def parse(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--out", str(self.output), *args],
            env={**os.environ, "PATENT_OPS_CONFIG": str(self.config)},
            capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def test_selected_right_uses_latest_copy_and_preserves_other_results(self):
        write_pdf(self.register / "등록원부_h1_10-0000001_260101.pdf", "이전 발급본")
        latest = self.register / "등록원부_h1_10-0000001_260201.pdf"
        write_pdf(
            latest,
            "2099년 01월 01일 2080년 02월 01일 등록 "
            "2079년 01월 01일 - 2080년 02월 01일 5 항 "
            "제 01-03년분 (2080.02.01 ~ 2083.01.31) 금액 15,000원 2080년 2월 1일 납입 "
            "< 원부 미반영 등록접수 이력 > [연차 특허·등록료]납부서 심사중 2083년 01월 20일 접수",
        )

        result = self.parse("--h", "1")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("파싱 1건, 연차 행 누락 의심 0건", result.stdout)
        saved = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(saved["2"], self.previous["2"])
        row = saved["1"]
        self.assertEqual(row["file"], latest.name)
        self.assertEqual(row["registration_date"], "2080-02-01")
        self.assertEqual(row["expiry_date"], "2099-01-01")
        self.assertEqual(row["claims"], 5)
        self.assertEqual(row["pending_annual_fee"], "2083-01-20")
        self.assertEqual(row["fees"], [{
            "years": "01~03", "period_start": "2080-02-01", "period_end": "2083-01-31",
            "amount": 15000, "note": "", "paid": "2080-02-01",
        }])

    def test_selection_on_new_date_carries_over_latest_results(self):
        write_pdf(self.register / "등록원부_h1_10-0000001_260101.pdf", "등록원부")
        surveys = self.register.parent / "전수조사"
        for day, note in (("2000-01-01", "오래된 기록"), ("2000-01-02", "기존 기록")):
            (surveys / day).mkdir(parents=True)
            (surveys / day / "등록원부_파싱.json").write_text(
                json.dumps({"2": {"pending_filing": note}}), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--h", "1"],
            env={**os.environ, "PATENT_OPS_CONFIG": str(self.config)},
            capture_output=True, text=True, encoding="utf-8", check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        latest = sorted(surveys.glob("*/등록원부_파싱.json"))[-1]
        saved = json.loads(latest.read_text(encoding="utf-8"))
        self.assertEqual(set(saved), {"1", "2"})
        self.assertEqual(saved["2"]["pending_filing"], "기존 기록")

    def test_missing_selection_leaves_previous_output_untouched(self):
        write_pdf(self.register / "등록원부_h1_10-0000001_260101.pdf", "등록원부")
        original = self.output.read_bytes()

        result = self.parse("--h", "1", "2")

        self.assertEqual(result.returncode, 2)
        self.assertIn("h2", result.stderr)
        self.assertEqual(self.output.read_bytes(), original)

    def test_empty_selection_is_rejected(self):
        original = self.output.read_bytes()

        result = self.parse("--h")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.output.read_bytes(), original)
