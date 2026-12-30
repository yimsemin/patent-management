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

    def test_past_refusal_deadline_stays_until_the_ledger_is_updated(self):
        data = {"apps": {"a": {"decision": {"kind": "거절결정", "deadline": "2000-01-03"}}}}
        for status, expected in (("출원", "2000-01-03"), ("거절", "")):
            with self.subTest(status):
                right = {"h_number": 1, "country": "KR", "status": status, "application_number": "a"}
                self.assertEqual(compute([right], data)[1]["step_date"], expected)

    def test_divisional_examination_deadline_uses_the_original_filing_date(self):
        def right(h, number, filed):
            return {"h_number": h, "country": "KR", "status": "출원",
                    "application_number": number, "application_date": filed}

        original = right(1, "original", "2024-01-10")
        first = right(2, "first", "2025-01-10")
        cases = (
            ("원출원일부터 3년", [original, first], "original", "2026-01-10", "2027-01-10"),
            ("분할의 분할", [original, first], "first", "2026-01-10", "2027-01-10"),
            ("3년 경과 뒤 분할", [original, first], "original", "2027-03-01", "2027-03-31"),
            ("원출원 미확인", [], "original", "2026-01-10", ""),
        )
        for name, others, parent, filed, expected in cases:
            with self.subTest(name):
                apps = {"first": {"parent": "original"}, "target": {"parent": parent, "no_exam": True}}
                result = compute([*others, right(3, "target", filed)], {"apps": apps})[3]
                self.assertEqual(result["step"], "심사청구" if expected else "심사청구 기한 확인 필요")
                self.assertEqual(result["step_date"], expected)

    def test_priority_parent_and_manual_links_form_one_family(self):
        def right(h, number, filed):
            return {"h_number": h, "application_number": number, "application_date": filed}

        rights = [right(1, "later", "2025-02-01"), right(2, "earliest", "2024-01-01"),
                  right(3, "divisional", "2025-03-01"), right(4, "foreign", "2025-04-01"),
                  right(5, "unrelated", "2023-01-01")]
        data = {"apps": {"later": {"claim": "Y", "priority": [["earliest", "2024-01-01"]]},
                         "divisional": {"parent": "later"}},
                "links": [[4, 3, "same title"]]}
        result = compute(rights, data)
        self.assertEqual([result[h]["family"] for h in range(1, 6)], ["F2", "F2", "F2", "F2", "F5"])

    def test_annuity_and_registration_fee_steps(self):
        annuity = {"h_number": 1, "country": "KR", "status": "등록", "annuity_due_date": "2027-01-02"}
        granted = {"h_number": 2, "country": "KR", "status": "출원", "application_number": "a"}
        data = {"apps": {"a": {"decision": {"kind": "등록결정", "deadline": "2027-02-01"}}}}
        result = compute([annuity, granted], data)
        self.assertEqual((result[1]["step"], result[1]["step_date"]), ("연차료 납부", "2027-01-04"))
        self.assertEqual((result[2]["step"], result[2]["step_date"]), ("설정등록료 납부", "2027-02-01"))
        self.assertEqual(compute([annuity], data, fee_filed={1})[1]["step"], "연차 납부서 접수(반영 확인)")

