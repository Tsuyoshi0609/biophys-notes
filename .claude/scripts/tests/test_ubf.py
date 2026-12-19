"""examples/ubf.py の値が、書いてある性質を持つか。"""
from __future__ import annotations

import sys
import unittest
from fractions import Fraction as Fr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from examples import ubf  # noqa: E402


class UBFTest(unittest.TestCase):
    def test_rows_are_probabilities(self):
        for row in ubf.P:
            self.assertEqual(sum(row), 1)
            self.assertTrue(all(x >= 0 for x in row))

    def test_stationary(self):
        self.assertEqual(ubf.vecmat(ubf.PI, ubf.P), ubf.PI)
        self.assertEqual(ubf.stationary(ubf.P), ubf.PI)
        self.assertEqual(sum(ubf.PI), 1)

    def test_detailed_balance(self):
        J = ubf.flow(ubf.P, ubf.PI)
        for i in range(3):
            for j in range(3):
                self.assertEqual(J[i][j], J[j][i])

    def test_eigenvalues(self):
        for lam in ubf.EIGENVALUES:
            self.assertEqual(ubf.char_value(ubf.P, lam), 0)
        trace = sum(ubf.P[i][i] for i in range(3))
        self.assertEqual(sum(ubf.EIGENVALUES), trace)
        self.assertEqual(ubf.EIGENVALUES[0] * ubf.EIGENVALUES[1] * ubf.EIGENVALUES[2], ubf.det(ubf.P))

    def test_shown_numbers_are_short_decimals(self):
        # 読む人に見せる数（行列の成分・数ステップの時間発展）が、短い小数で書ける
        for k in range(4):
            for row in ubf.matpow(ubf.P, k):
                for x in row:
                    ubf.dec(x)
        self.assertEqual([ubf.dec(x) for x in ubf.vecmat((1, 0, 0), ubf.matpow(ubf.P, 2))], ["0.84", "0.12", "0.04"])
        self.assertEqual(ubf.dec(Fr(-1, 5)), "-0.2")
        with self.assertRaises(ValueError):
            ubf.dec(Fr(1, 3))
        # 有理数で閉じない値は、桁を決めて丸める（桁はそろえる）
        import math
        self.assertEqual([ubf.approx(math.exp(-1)), ubf.approx(0.5), ubf.approx(-0.001)], ["0.37", "0.50", "0.00"])

    def test_power_keeps_stationary(self):
        P5 = ubf.matpow(ubf.P, 5)
        self.assertEqual(ubf.vecmat(ubf.PI, P5), ubf.PI)
        self.assertGreater(P5[0][2], Fr(0))   # 5 段後には U から F へ直接の成分が育つ


if __name__ == "__main__":
    unittest.main()
