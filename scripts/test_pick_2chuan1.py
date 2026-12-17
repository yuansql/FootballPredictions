"""赔率价值过滤、二串一与小球多注期望值校验。"""
import csv
import tempfile
import unittest
from pathlib import Path

from pick_2chuan1 import best_combo, load_options


def write_csv(rows):
    tmp = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8', newline='')
    fields = ['match', 'option', 'sp', 'p_model', 'direction', 'calibration']
    writer = csv.DictWriter(tmp, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    tmp.close()
    return Path(tmp.name)


class TestPick2Chuan1(unittest.TestCase):
    def test_positive_ev_cross_match_combo(self):
        path = write_csv([
            {'match': 'A', 'option': '主胜', 'sp': '1.80', 'p_model': '0.60', 'direction': '锁主'},
            {'match': 'B', 'option': '客胜', 'sp': '2.50', 'p_model': '0.50', 'direction': '锁客', 'calibration': 'verified'},
            {'match': 'C', 'option': '客胜', 'sp': '2.82', 'p_model': '0.53', 'direction': '客不败'},
        ])
        rows = load_options(path)
        self.assertEqual(len(rows), 2)
        combos = best_combo(rows)
        self.assertEqual(len(combos), 1)
        self.assertAlmostEqual(combos[0]['sp_floor'], 4.5)
        self.assertAlmostEqual(combos[0]['joint_cover_p'], 0.30)
        self.assertAlmostEqual(combos[0]['ev'], 0.35)
        self.assertEqual(combos[0]['value_state'], '初筛正期望')

    def test_no_combo_leaves_single_fallback_candidate(self):
        path = write_csv([
            {'match': 'A', 'option': '主胜', 'sp': '1.80', 'p_model': '0.60', 'direction': '锁主'},
            {'match': 'B', 'option': '客胜', 'sp': '2.82', 'p_model': '0.20', 'direction': '锁客'},
        ])
        rows = load_options(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(best_combo(rows), [])
        self.assertAlmostEqual(rows[0]['leg_ev'], 0.08)

    def test_small_ball_bundle_uses_each_price_and_probability(self):
        path = write_csv([
            {'match': 'A', 'option': '主胜', 'sp': '1.80', 'p_model': '0.60', 'direction': '锁主'},
            {'match': 'B', 'option': '1球+2球', 'sp': '3.40/3.50',
             'p_model': '0.30/0.35', 'direction': '观望'},
        ])
        rows = load_options(path)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[1]['leg_ev'], 0.1225)
        combo = best_combo(rows)[0]
        self.assertAlmostEqual(combo['sp_floor'], 6.12)
        self.assertEqual(combo['stake_units'], 2)
        self.assertAlmostEqual(combo['ev'], (1.08 * 1.1225) - 1)

    def test_negative_ev_rows_are_not_ticket_candidates(self):
        path = write_csv([
            {'match': 'A', 'option': '主胜', 'sp': '1.80', 'p_model': '0.50', 'direction': '锁主'},
        ])
        self.assertEqual(load_options(path), [])

    def test_small_ball_pair_ev_accounts_for_each_branch(self):
        path = write_csv([
            {'match': 'A', 'option': '0球+1球', 'sp': '8.0/4.0',
             'p_model': '0.10/0.35', 'direction': '观望'},
            {'match': 'B', 'option': '1球+2球', 'sp': '3.5/3.6',
             'p_model': '0.22/0.35', 'direction': '观望'},
        ])
        rows = load_options(path)
        combo = best_combo(rows)[0]
        self.assertEqual(combo['stake_units'], 4)
        expected = ((0.10 * 8.0 + 0.35 * 4.0) / 2) * ((0.22 * 3.5 + 0.35 * 3.6) / 2) - 1
        self.assertAlmostEqual(combo['ev'], expected)


if __name__ == '__main__':
    unittest.main()
