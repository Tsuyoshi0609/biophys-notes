# 文字: マクロで書き、表の 1 行で付け替える

- **1 つの文字は 1 つの量だけを表し、1 つの量は 1 つの文字だけで表す**（同じ分野の中で）。ページ・`progress/` と `docs/` の md・図の中の文字・会話の式のどれも、同じ表に従う
- **表に無い文字が要るときは、候補を人に出し、決まったら表に足してから使う。** 文字を変えるのも人が決めてから（`collaboration.md`）。ほかの文献の式を写すときも、同じ量は表の文字に直す
- 文字の唯一の正本は `notation/notation.toml`。サイトの [文字の表](../../notation/index.qmd) と `_macros.html`・`_macros.tex` はここから作る
- **表にある量は、文字そのものでなくマクロで書く**（`\Ham(x, p)`。`\mathcal{H}(x, p)` と書かない）。生で書くと `check.py` の `raw` が拾う
  （1 文字の文字 `U`・`\pi` などは拾えないので、書く側が守る）
- 文字は教科書で慣用のものを選ぶ。研究の `macros.md` には合わせない
- 新しい量を使うときは、本文より先に `notation.toml` に足す。名前は意味で付ける（`statdist`。`pi` のように文字の形で付けない）
- 付け替え: `notation.toml` の `tex` を直す → `.venv/bin/python .claude/scripts/notation_build.py` → `./scripts/render.sh`
- 同じ分野の中で、2 つの量に同じ文字を当てない（`notation_build.py` が止まる）。分野が違えば同じ文字でよい（例: 定常分布の $\pi$ と円周率）
- `_macros.html`・`_macros.tex`・`notation/_table.md` は手で直さない
- 図の中の文字（matplotlib のラベル）も表の文字に合わせる。図は自動では付け替わらないので、付け替えたら図のセルも直す
