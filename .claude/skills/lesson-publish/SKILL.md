---
name: lesson-publish
description: このサイトの下書きのページを公開するとき（/lesson-publish <部>/<名前>.qmd）に使う。利用者が頼んだときだけ。push を兼ねる。
---
# lesson-publish

下書きのページを公開する。使う人はサイトの書き手で、下書きを読み終えて公開してよいと判断した人。この依頼が push の依頼を兼ねる。

## 目指すこと

- 頼まれたページが `https://tsuyoshi0609.github.io/biophys-notes/<部>/<名前>.html` で読め（200 を返す）、構成案の状態が「公開」になっている
- 頼まれたページ以外に、意図しない変更が公開されていない

## 意識すること

- **公開は取り消せない。** いったん公開したものは、消しても複製に残る
- **公開する文章は、文脈を持たない読み手に読ませた文章と同じにする。** 読ませた後に直したなら、もう一度読ませる（スキル `lesson-review`）
- **確かめていないことを「公開した」と言わない。** Actions の終わりと URL の応答で確かめてから報告する

## 判断の基準

- 公開の URL が 200 を返し、頼まれたページの中身が出る
- `check.py` が 0 件で、`_freeze/` が今のページと合っている
- `reader.py gate` が 0 で終わる
- ページどうしの依存に輪が無く、依存しているページへのリンクが本文にある（`check.py` の `graph`。下書きの間は知らせるだけで、公開すると止まる。スキル `lesson-untangle`）
- 「このサイトについて」（`about.qmd`）の「読み進め方」で、そのページが通る道のすべてに、題とリンクが出ている。どの道にも無いページは、無いままでよい。道の問いのつながりに要るときだけ、入れる案を報告してある（判断基準は `progress/plans/reading-paths.toml` の頭）

## 越えてはいけない線

- 利用者がそのとき頼んだときだけ push する（`.claude/rules/git-workflow.md`）
- `<!-- TODO` が残るページ・`check.py` が 0 件でないページを公開しない。直せないなら、何が残っているかを示して止まる
- 了承を待っている、ほかのページの直しが残っているなら、それを示して止まる。了承の無い直しを一緒に公開しない
- `push --force`・履歴の書き換えをしない
- 公開しないもの（未発表の研究・他人の情報・`_site-private/`）が入っていないかを、push の前に差分で確かめる

## 道具

| したいこと | コマンド |
|---|---|
| 下書きの印を外す（TODO が残っていれば止まる） | `.venv/bin/python .claude/scripts/publish_page.py <部>/<名前>.qmd` |
| 「読み進め方」を「作成予定」からリンクに替える | `progress/plans/reading-paths.toml` の `[titles]` から、公開するページの行を消す。題とリンクは、下書きの印を外したページから自動で入る。`check.py` の `path` が、消し忘れと、判定した依存（`page-graph.toml`）に合わない順を知らせる。できたページの中身が、道に書いた問いに答えているかを見て、違えば問いを直す |
| 作り直して確かめる | `./scripts/render.sh` → `.venv/bin/python .claude/scripts/check.py` |
| 状態を記録する | `.venv/bin/python .claude/scripts/plans.py set <名前> 公開` |
| 公開する | コミット → `git push origin main` → `gh run watch` → `curl -s -o /dev/null -w "%{http_code}" <URL>` |
