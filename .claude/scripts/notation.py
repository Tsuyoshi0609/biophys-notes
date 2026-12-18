"""notation/notation.toml を読んで確かめる（notation_build.py と check.py が使う）。

Python 3.11 以上（tomllib）。標準ライブラリだけ。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Python 3.11 以上で打つ（.venv/bin/python）。tomllib が要る")
import tomllib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "notation" / "notation.toml"

NAME_RE = re.compile(r"^[A-Za-z]{2,}$")
SINGLE_RE = re.compile(r"^(?:[A-Za-z]|\\[A-Za-z]+)$")  # 1 文字か、ギリシャ文字などの命令 1 つ

# MathJax・LaTeX に既にある命令。同じ名前のマクロを作ると、元の命令が使えなくなる
RESERVED = set("""
alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi varpi rho varrho
sigma varsigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega
sum prod int oint frac dfrac tfrac sqrt left right big Big bigg Bigg langle rangle lvert rvert lVert rVert
mathbf mathrm mathcal mathbb mathsf mathit mathfrak boldsymbol text textbf textit operatorname hat bar tilde vec dot ddot
partial nabla infty hbar ell cdot cdots ldots dots times div pm mp leq geq neq approx equiv sim propto
exp log ln sin cos tan sinh cosh tanh det dim ker max min sup inf lim arg deg gcd Pr
quad qquad label ref eqref tag begin end newcommand renewcommand def over choose binom
""".split())


def load(path: Path = SOURCE) -> tuple[dict, list[dict]]:
    """(分野, 記号の並び) を返す。誤りがあれば ValueError（全部の誤りを並べる）。"""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    domains = data.get("domains", {})
    symbols = data.get("symbol", [])
    errors = []
    seen: dict[str, str] = {}
    by_tex: dict[tuple[str, str], str] = {}
    for i, s in enumerate(symbols):
        where = f"symbol[{i}] {s.get('name', '?')}"
        for key in ("name", "tex", "meaning", "domain"):
            if not isinstance(s.get(key), str) or not s.get(key):
                errors.append(f"{where}: {key} が無い")
        if errors and errors[-1].startswith(where):
            continue
        name = s["name"]
        if not NAME_RE.match(name):
            errors.append(f"{where}: name は英字 2 文字以上")
        if name in RESERVED:
            errors.append(f"{where}: \\{name} は MathJax・LaTeX に既にある命令")
        low = name.lower()
        if low in seen:
            errors.append(f"{where}: 名前が {seen[low]} と（大文字・小文字を除いて）同じ")
        seen[low] = name
        if s["domain"] not in domains:
            errors.append(f"{where}: domain {s['domain']!r} が [domains] に無い")
        args = s.setdefault("args", 0)
        if not isinstance(args, int) or not 0 <= args <= 9:
            errors.append(f"{where}: args は 0〜9")
        used = {int(n) for n in re.findall(r"#(\d)", s["tex"])}
        if used != set(range(1, args + 1)):
            errors.append(f"{where}: tex の #1..#{args} と args が合わない")
        s.setdefault("note", "")
        s.setdefault("lint", not SINGLE_RE.match(s["tex"].strip()) and args == 0)
        key = (s["domain"], re.sub(r"\s+", "", s["tex"]))
        if key in by_tex:
            errors.append(f"{where}: 同じ分野の {by_tex[key]} と同じ書き方 {s['tex']}")
        by_tex[key] = name
    if errors:
        raise ValueError("\n".join(errors))
    return domains, symbols


def example_call(s: dict) -> str:
    """文字の表の見本（\\avg{A} など）。"""
    ex = s.get("example", [])
    if isinstance(ex, str):
        ex = [ex]
    ex = list(ex) + ["x"] * (s["args"] - len(ex))
    return "\\" + s["name"] + "".join("{" + a + "}" for a in ex[: s["args"]])
