# 公開する

下書きのページを公開する。スキル（`lesson-publish`）が使う道具の一覧である。push は、人がそのとき頼んだときだけ行う（`.claude/rules/git-workflow.md`）。

## 前提

ページを人が見直した。`check.py` が 0 件で、`_freeze/` が今のページと合っている。文章を変えたページは、文脈を持たない読み手に読ませ（スキル `lesson-review`）、`reader.py done` で記録してある（無いと、push の前の検査が止める）。

## 実行

未確認（今の形のスキルになってからは、まだ 1 ページも公開していない）。

```bash
.venv/bin/python .claude/scripts/publish_page.py <部>/<名前>.qmd    # 下書きの印を外す（TODO・構成を確かめる）
./scripts/render.sh && .venv/bin/python .claude/scripts/check.py
.venv/bin/python .claude/scripts/plans.py set <名前> 公開
.venv/bin/python .claude/scripts/reader.py gate                     # 読ませた記録があるか
git push origin main                                                # 頼まれたときだけ
gh run watch
curl -s -o /dev/null -w "%{http_code}" https://tsuyoshi0609.github.io/biophys-notes/<部>/<名前>.html
```

## 出力

公開のサイト `https://tsuyoshi0609.github.io/biophys-notes/`。

## 確かめ方

Actions が成功で終わり、ページの URL が 200 を返す。
