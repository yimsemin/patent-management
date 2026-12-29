import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_check  # noqa: E402


class PublicAuditNumberTest(unittest.TestCase):
    def test_collects_ledger_numbers_from_the_configured_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_index").mkdir()
            (root / "_index" / "ledger_snapshot.json").write_text(json.dumps({"rights": [
                {"application_number": "10-2000-0000001", "registration_number": "10-0000001-00-00"},
                {"application_number": "-", "registration_number": None},
            ]}), encoding="utf-8")
            config = root / "config.json"
            config.write_text(json.dumps({"paths": {"evidence_root": temp}}), encoding="utf-8")
            with patch.dict(os.environ, {"PATENT_OPS_CONFIG": str(config)}):
                self.assertEqual(project_check.ledger_numbers(),
                                 sorted(["10-0000001", "10-2000-0000001", "1020000000001", "100000001"]))

    def test_matches_whole_numbers_only(self):
        self.assertTrue(project_check.contains_number("h_100000001.pdf", "100000001"))
        self.assertFalse(project_check.contains_number("1000000012", "100000001"))

    def test_document_numbers_except_zero_placeholders(self):
        real = "-".join(["9", "5", "2099", "0000001", "01"])
        self.assertTrue(project_check.DOCUMENT_NUMBER.search(f"발송번호 {real}"))
        self.assertFalse(project_check.DOCUMENT_NUMBER.search("2-5-2026-0000000-00"))


if __name__ == "__main__":
    unittest.main()
