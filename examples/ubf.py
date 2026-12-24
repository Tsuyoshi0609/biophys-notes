"""ほどけ（U）・境界（B）・折りたたみ（F）の 3 状態の連鎖。全ページで同じ値を使う。

値（ラグ τ ごとの遷移行列。行が今の状態、列が次の状態）:

        U     B     F
    U  0.9   0.1   0
    B  0.3   0.3   0.4
    F  0     0.1   0.9

定常分布 π = (0.375, 0.125, 0.5)。詳細つり合いを満たし、固有値は 1・0.9・0.2（.claude/scripts/tests/test_ubf.py が確かめる）。
値は、読む人に見せる計算（積・和・数ステップの時間発展）が短い小数で出るように選んである（.claude/rules/writing.md）。
計算は fractions.Fraction で厳密にし、読む人に見せるときは dec で小数の文字にする。

比べるための連鎖 P_LOOP（同じ 3 状態。U と F の間も直接移れる）:

        U     B     F
    U  0.5   0.15  0.35
    B  0.1   0.15  0.75
    F  0.35  0.1   0.55

定常分布は P と同じ π だが、詳細つり合いを満たさない。確率流 0.04375 が U → B → F → U の輪を回る。
固有値は 1 と 0.1 ± 0.1i（複素数）。
"""
from __future__ import annotations

from fractions import Fraction as Fr

STATES = ("U", "B", "F")
NAMES = {"U": "ほどけ", "B": "境界", "F": "折りたたみ"}

P = (
    (Fr("0.9"), Fr("0.1"), Fr(0)),
    (Fr("0.3"), Fr("0.3"), Fr("0.4")),
    (Fr(0), Fr("0.1"), Fr("0.9")),
)
PI = (Fr("0.375"), Fr("0.125"), Fr("0.5"))
EIGENVALUES = (Fr(1), Fr("0.9"), Fr("0.2"))

P_LOOP = (
    (Fr("0.5"), Fr("0.15"), Fr("0.35")),
    (Fr("0.1"), Fr("0.15"), Fr("0.75")),
    (Fr("0.35"), Fr("0.1"), Fr("0.55")),
)
LOOP_CURRENT = Fr("0.04375")
# 固有値を (実部, 虚部) の組で。1 と 0.1 ± 0.1i
LOOP_EIGENVALUES = ((Fr(1), Fr(0)), (Fr("0.1"), Fr("0.1")), (Fr("0.1"), Fr("-0.1")))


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


def dec(x, digits: int = 4) -> str:
    """読む人に見せる小数の文字（0.04・-0.2・1）。小数点以下 digits 桁で割り切れない値は ValueError で止める。
    止まったら、桁を増やすのでなく、見せる数が短い小数になるように例の値・計算を選び直す（.claude/rules/writing.md）。"""
    x = Fr(x)
    for d in range(digits + 1):
        y = x * 10 ** d
        if y.denominator == 1:
            n = str(abs(y.numerator)).rjust(d + 1, "0")
            body = n[:-d] + "." + n[-d:] if d else n
            return ("-" if y < 0 else "") + body
    raise ValueError(f"{x} は小数点以下 {digits} 桁の小数で書けない。見せる数が短い小数になるように、例の値を選び直す")


def approx(x, digits: int = 2) -> str:
    """有理数で閉じない値（例の値から指数・平方根などで出た値）を、小数点以下 digits 桁に丸めた文字。桁はそろえる（末尾の 0 も残す）。
    有理数で閉じる値には dec を使う（割り切れないことを見逃さないため）。丸めた数どうしの大小・比が、丸める前と食い違わない桁を選ぶ。"""
    s = f"{float(x):.{digits}f}"
    return "0" + s[2:] if s.startswith("-0") and float(s) == 0 else s
