import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kipris_plus


class KiprisPlusTest(unittest.TestCase):
    def setUp(self):
        evidence = self.enterContext(tempfile.TemporaryDirectory(dir=ROOT))
        self.config = {"paths": {"evidence_root": evidence}}
        self.folder = kipris_plus.work_dir(self.config)

    def test_distinct_requests_use_distinct_caches_and_repeated_requests_reuse_them(self):
        operation = "getWordSearch"
        first = {"word": "특허 A", "pageNo": "1"}
        second = {"word": "상표 A", "pageNo": "1"}

        with patch.dict(kipris_plus.os.environ, {kipris_plus.KEY_ENV: "test-key"}):
            with patch.object(kipris_plus.urllib.request, "urlopen") as urlopen:
                response = urlopen.return_value.__enter__.return_value
                response.read.side_effect = [b"<first/>", b"<second/>"]
                self.assertEqual(kipris_plus.call(self.config, operation, first), ("<first/>", True))
                self.assertEqual(kipris_plus.call(self.config, operation, second), ("<second/>", True))
                repeated = {"pageNo": "1", "word": "특허 A"}
                self.assertEqual(kipris_plus.call(self.config, operation, repeated), ("<first/>", False))
                self.assertEqual(urlopen.call_count, 2)

        self.assertEqual(kipris_plus.load_counter(self.folder)["calls"], 2)

    def test_error_response_is_not_reused(self):
        error = b"<resultCode>30</resultCode>"
        with patch.dict(kipris_plus.os.environ, {kipris_plus.KEY_ENV: "test-key"}):
            with patch.object(kipris_plus.urllib.request, "urlopen") as urlopen:
                response = urlopen.return_value.__enter__.return_value
                response.read.side_effect = [error, b"<ok/>"]
                self.assertEqual(kipris_plus.call(self.config, "op", {"word": "a"}), (error.decode(), True))
                self.assertEqual(kipris_plus.call(self.config, "op", {"word": "a"}), ("<ok/>", True))

    def test_uncached_request_stops_at_monthly_budget(self):
        counter = {"month": kipris_plus.month_key(), "calls": kipris_plus.MONTHLY_BUDGET}
        kipris_plus.save_counter(self.folder, counter)

        with patch.dict(kipris_plus.os.environ, {kipris_plus.KEY_ENV: "test-key"}):
            with patch.object(kipris_plus.urllib.request, "urlopen") as urlopen:
                with self.assertRaisesRegex(SystemExit, "호출 예산"):
                    kipris_plus.call(self.config, "getWordSearch", {"word": "특허"})
                urlopen.assert_not_called()

        self.assertEqual(kipris_plus.load_counter(self.folder), counter)
