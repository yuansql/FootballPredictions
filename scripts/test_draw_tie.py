#!/usr/bin/env python3
"""V17.4.131 平贴：胜与平相差 ≤1 个百分点则禁锁。"""
import unittest

from structure_gate import DRAW_TIE_PP, draw_tie_block, draw_tie_gap, probabilities_to_percent


class DrawTieTests(unittest.TestCase):
    def test_gamba_away_lock_is_tied_with_draw(self):
        # 2026-12-15 大阪钢巴 18.9/40.5/40.7，相对差够锁仍必须挡住
        self.assertEqual(draw_tie_gap(18.9, 40.5, 40.7, "客"), 0.2)
        self.assertTrue(draw_tie_block(18.9, 40.5, 40.7, "客"))
        self.assertTrue(draw_tie_block(0.189, 0.405, 0.407, "锁客"))

    def test_clear_favorite_still_locks(self):
        self.assertFalse(draw_tie_block(55, 28, 17, "主"))
        self.assertGreater(draw_tie_gap(55, 28, 17, "主"), DRAW_TIE_PP)

    def test_one_point_boundary(self):
        self.assertTrue(draw_tie_block(40, 39, 21, "主"))
        self.assertFalse(draw_tie_block(40, 38.9, 21.1, "主"))

    def test_lock_draw_only_when_draw_leads_by_more_than_a_point(self):
        self.assertFalse(draw_tie_block(30, 45, 25, "平"))
        self.assertTrue(draw_tie_block(40.7, 40.5, 18.8, "平"))

    def test_odds_are_rejected(self):
        with self.assertRaises(ValueError):
            probabilities_to_percent(3.52, 3.60, 1.73)


if __name__ == "__main__":
    unittest.main()
