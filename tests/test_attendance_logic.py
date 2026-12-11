import unittest

from attendance_logic import checkin_page_url, item_proof_url, select_today_reward, verify_claim


class AttendanceLogicTests(unittest.TestCase):
    def setUp(self):
        self.home = {
            "month": "2026-12",
            "awards": [
                {"name": "Item 1", "cnt": 1, "icon": "https://cdn.example/item1.png"},
                {"name": "Item 2", "cnt": 2, "icon": "https://cdn.example/item2.png"},
            ],
        }

    def test_pending_reward_uses_count_of_days_already_signed(self):
        state = select_today_reward(
            {"is_sign": False, "today": "2026-12-02", "total_sign_day": 1}, self.home
        )
        self.assertEqual(state["reward_index"], 1)
        self.assertEqual(state["reward"]["name"], "Item 2")

    def test_already_signed_reward_is_the_last_completed_award(self):
        state = select_today_reward(
            {"is_sign": True, "today": "2026-12-02", "total_sign_day": 1}, self.home
        )
        self.assertEqual(state["reward_index"], 0)
        self.assertEqual(state["reward"]["name"], "Item 1")

    def test_month_mismatch_fails_closed(self):
        with self.assertRaisesRegex(RuntimeError, "month"):
            select_today_reward(
                {"is_sign": False, "today": "2026-12-02", "total_sign_day": 1},
                {**self.home, "month": "2026-11"},
            )

    def test_invalid_status_and_out_of_range_index_fail_closed(self):
        for info in [
            {"is_sign": "false", "today": "2026-12-02", "total_sign_day": 1},
            {"is_sign": False, "today": "2026-12-02", "total_sign_day": 2},
        ]:
            with self.subTest(info=info), self.assertRaises(RuntimeError):
                select_today_reward(info, self.home)

    def test_first_binding_requires_manual_claim(self):
        with self.assertRaisesRegex(RuntimeError, "manual"):
            select_today_reward(
                {"is_sign": False, "today": "2026-12-02", "total_sign_day": 0, "first_bind": True},
                self.home,
            )

    def test_claim_verification_requires_same_day_and_incremented_count(self):
        before = {"today": "2026-12-02", "total_sign_day": 1}
        self.assertTrue(verify_claim(before, {"today": "2026-12-02", "is_sign": True, "total_sign_day": 2}))
        self.assertFalse(verify_claim(before, {"today": "2026-12-03", "is_sign": True, "total_sign_day": 2}))
        self.assertFalse(verify_claim(before, {"today": "2026-12-02", "is_sign": False, "total_sign_day": 1}))

    def test_proof_links_point_to_checkin_and_exact_item_icon(self):
        self.assertEqual(
            checkin_page_url("e202406031448091"),
            "https://act.hoyolab.com/bbs/event/signin/zzz/e202406031448091.html",
        )
        self.assertEqual(item_proof_url(self.home["awards"][1]), "https://cdn.example/item2.png")
        self.assertIsNone(item_proof_url({"icon": "not-a-url"}))


if __name__ == "__main__":
    unittest.main()

