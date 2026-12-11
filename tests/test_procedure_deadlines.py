import unittest

from scripts.procedure_deadlines import compute


class ProcedureDeadlinesTest(unittest.TestCase):
    def test_pct_national_phase_requires_a_confirmed_basis_date(self):
        right = {
            "h_number": 1,
            "country": "PCT",
            "status": "출원",
            "application_number": "PCT/fixture",
            "application_date": "2025-01-01",
        }
        cases = (
            (None, "미확인", ""),
            ({"claim": "?"}, "미확인", ""),
            ({"claim": "Y", "priority": [["prior-1", ""]]}, "미확인", ""),
            ({"claim": "Y", "priority": [["prior-1", ""], ["prior-2", "2024-03-01"]]}, "미확인", ""),
            ({"claim": "N"}, "없음", "2027-07-01"),
            ({"claim": "Y", "priority": [["prior-1", "2024-04-01"], ["prior-2", "2024-03-01"]]},
             "2024-03-01", "2026-09-01"),
        )
        for info, priority, deadline in cases:
            with self.subTest(info=info):
                apps = {} if info is None else {right["application_number"]: info}
                result = compute([right], {"apps": apps})[1]
                self.assertEqual(result["priority"], priority)
                self.assertEqual(result["step"], "국내단계 진입" if deadline else "국내단계 진입 기한 확인 필요")
                self.assertEqual(result["step_date"], deadline)
