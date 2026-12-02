import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook


ROOT = Path(__file__).resolve().parents[1]
LEDGER = "권리별 작업대장"


class LedgerEditTest(unittest.TestCase):
    def test_dry_run_reports_final_values_and_save_preserves_source(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            folder = Path(directory)
            source = folder / "특허리스트_20261202_agent.xlsx"
            output = folder / "특허리스트_20261202_agent_2.xlsx"
            config = folder / "config.json"
            edits = folder / "edits.json"

            workbook = Workbook()
            sheet = workbook.active
            sheet.title = LEDGER
            sheet.append(["번호", "상태"])
            sheet.append([1, "원본"])
            workbook.save(source)
            workbook.close()
            original = source.read_bytes()

            config.write_text(json.dumps({
                "configured": True,
                "paths": {"deployment_root": str(folder)},
                "ledger": {"current_filename": source.name},
            }), encoding="utf-8")
            edits.write_text(json.dumps({
                "writes": [
                    {"sheet": LEDGER, "range": "B2", "values": [["중간"]]},
                    {"sheet": LEDGER, "range": "B2:C2", "values": [["최종", "=1+1"]]},
                ],
            }), encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts" / "ledger_edit.py"), str(edits)]
            env = {**os.environ, "PATENT_OPS_CONFIG": str(config)}

            preview = subprocess.run(
                [*command, "--dry-run"], env=env, capture_output=True, encoding="utf-8",
            )
            self.assertEqual(preview.returncode, 0, preview.stderr)
            self.assertFalse(output.exists())
            self.assertIn("바뀐 셀 2개", preview.stdout)
            self.assertIn("'원본' -> '최종'", preview.stdout)
            self.assertNotIn("중간", preview.stdout)

            saved = subprocess.run(command, env=env, capture_output=True, encoding="utf-8")
            self.assertEqual(saved.returncode, 0, saved.stderr)
            self.assertEqual(source.read_bytes(), original)
            result = load_workbook(output)
            try:
                self.assertEqual(result[LEDGER]["B2"].value, "최종")
                self.assertEqual(result[LEDGER]["C2"].value, "=1+1")
            finally:
                result.close()
