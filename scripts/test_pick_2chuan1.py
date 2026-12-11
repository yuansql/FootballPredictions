#!/usr/bin/env python3
"""pick_2chuan1 方向硬闸自检（V17.4.126）。"""
import csv
import tempfile
import unittest
from pathlib import Path

from pick_2chuan1 import best_combo, load_options


def write_csv(rows):
    tmp = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8', newline='')
    fields = ['match', 'option', 'sp', 'p_model', 'direction', 'cons_p']
    w = csv.DictWriter(tmp, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow(r)
    tmp.close()
    return Path(tmp.name)


class TestPick2Chuan1(unittest.TestCase):
    def test_lock_only_combo(self):
        path = write_csv([
            {'match': 'A', 'option': '主胜', 'sp': '1.80', 'p_model': '0.60', 'direction': '锁主', 'cons_p': '0.45'},
            {'match': 'B', 'option': '客胜', 'sp': '2.50', 'p_model': '0.50', 'direction': '锁客', 'cons_p': '0.40'},
            {'match': 'C', 'option': '客胜', 'sp': '2.82', 'p_model': '0.53', 'direction': '客不败', 'cons_p': '0.40'},
        ])
        rows = load_options(path)
        self.assertEqual(len(rows), 2)
        combos = best_combo(rows)
        self.assertEqual(len(combos), 1)
        self.assertAlmostEqual(combos[0]['total_sp'], 4.5)

    def test_undecided_empty(self):
        path = write_csv([
            {'match': 'A', 'option': '主胜', 'sp': '1.80', 'p_model': '0.60', 'direction': '锁主', 'cons_p': ''},
            {'match': 'B', 'option': '客胜', 'sp': '2.82', 'p_model': '0.53', 'direction': '客不败', 'cons_p': ''},
        ])
        with self.assertRaises(ValueError) as ctx:
            load_options(path)
        self.assertIn('空仓', str(ctx.exception))

    def test_missing_direction_column(self):
        tmp = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8', newline='')
        tmp.write('match,option,sp,p_model\nA,主胜,1.8,0.6\nB,客胜,2.5,0.5\n')
        tmp.close()
        with self.assertRaises(ValueError) as ctx:
            load_options(Path(tmp.name))
        self.assertIn('direction', str(ctx.exception))


if __name__ == '__main__':
    unittest.main()
