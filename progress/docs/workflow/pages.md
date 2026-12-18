# ページを作る

1 ページを、構成案から下書きまで進める。スキル（`lesson-plan`・`lesson-draft`）が使う道具の一覧である。

## 前提

環境ができている（`README.md`）。ページの並びが `progress/plans/series.md` にある。

## 実行

```bash
.venv/bin/python .claude/scripts/plans.py status                    # どのページが何を待っているか
.venv/bin/python .claude/scripts/plans.py set <名前> 承認           # 人が構成案を承認したら
.venv/bin/python .claude/scripts/plans.py brief <名前>              # learn-it への依頼文を作る
.venv/bin/python .claude/scripts/plans.py set <名前> 材料 --material <題のフォルダ>
.venv/bin/python .claude/scripts/import_lesson.py <題のフォルダ> --part <部> --plan docs/plans/<名前>.md [--after <ページ>]
.venv/bin/python .claude/scripts/plans.py set <名前> 下書き
```

`status`・`set`・`brief` は、古い形の構成案で動かして確かめた。`brief` は、目的・完成像・条件の形に直してからはテストでだけ動かしている（実際のページでは未確認）。
`import_lesson.py` は、`docs/lessons/2026-12-19-vectors-matrices/` の触れるページで動かして確かめた。出力の JSON の `figures`・`widgets`・`numbers` が、直す所の数である。

## 出力

- `docs/lessons/<名前>.brief.md`（依頼文。経過ファイルで、git で追わない）
- `docs/lessons/<日付>-<名前>/`（learn-it の材料）
- `<部>/<名前>.qmd`（下書き）と、`_quarto.yml` の目次への 1 行

## 確かめ方

`plans.py status` で、そのページの状態が「下書き」になっている。プレビューでページが開ける（`progress/docs/workflow/build.md`）。
