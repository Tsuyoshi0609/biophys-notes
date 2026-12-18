"""ほどけ（U）・境界（B）・折りたたみ（F）の 3 状態の連鎖。全ページで同じ値を使う。

値（ラグ τ ごとの遷移行列。行が今の状態、列が次の状態）:

        U      B      F
    U  11/12   1/12   0
    B  1/4    1/4    1/2
    F  0      1/12   11/12

定常分布 π = (3/10, 1/10, 3/5)。詳細つり合いを満たし、固有値は 1・11/12・1/6（tests/test_ubf.py が確かめる）。
計算は fractions.Fraction で厳密にする。小数が要るときだけ as_float を使う。
"""
from __future__ import annotations

from fractions import Fraction as Fr

STATES = ("U", "B", "F")
NAMES = {"U": "ほどけ", "B": "境界", "F": "折りたたみ"}

P = (
    (Fr(11, 12), Fr(1, 12), Fr(0)),
    (Fr(1, 4), Fr(1, 4), Fr(1, 2)),
    (Fr(0), Fr(1, 12), Fr(11, 12)),
)
PI = (Fr(3, 10), Fr(1, 10), Fr(3, 5))
EIGENVALUES = (Fr(1), Fr(11, 12), Fr(1, 6))


def matmul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0])))
                 for i in range(len(A)))


def vecmat(v, A):
    """行ベクトル v に右から A を掛ける（確率の時間発展 p ↦ p P）。"""
    return tuple(sum(v[i] * A[i][j] for i in range(len(v))) for j in range(len(A[0])))


def matpow(A, n: int):
    n_states = len(A)
    out = tuple(tuple(Fr(int(i == j)) for j in range(n_states)) for i in range(n_states))
    for _ in range(n):
        out = matmul(out, A)
    return out


def flow(A, pi):
    """同時分布（流れの行列）J_ij = π_i A_ij。"""
    return tuple(tuple(pi[i] * A[i][j] for j in range(len(A))) for i in range(len(A)))


def stationary(A):
    """π A = π・Σπ = 1 を、分数のガウスの消去法で解く（既約な連鎖で一意）。"""
    n = len(A)
    rows = [[A[j][i] - (1 if i == j else 0) for j in range(n)] + [Fr(0)] for i in range(n - 1)]
    rows.append([Fr(1)] * n + [Fr(1)])
    for c in range(n):
        piv = next(r for r in range(c, n) if rows[r][c] != 0)
        rows[c], rows[piv] = rows[piv], rows[c]
        rows[c] = [x / rows[c][c] for x in rows[c]]
        for r in range(n):
            if r != c and rows[r][c] != 0:
                rows[r] = [a - rows[r][c] * b for a, b in zip(rows[r], rows[c])]
    return tuple(rows[i][n] for i in range(n))


def det(A):
    n = len(A)
    if n == 1:
        return A[0][0]
    return sum((-1) ** j * A[0][j] * det(tuple(tuple(r[k] for k in range(n) if k != j) for r in A[1:]))
               for j in range(n))


def char_value(A, lam):
    """det(A − λI)。λ が固有値なら 0。"""
    n = len(A)
    return det(tuple(tuple(A[i][j] - (lam if i == j else 0) for j in range(n)) for i in range(n)))


def as_float(x):
    if isinstance(x, tuple):
        return tuple(as_float(v) for v in x)
    return float(x)
