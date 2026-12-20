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
.venv/bin/python .claude/scripts/page_graph.py pack <名前> <出力のフォルダ>   # ほかのページへの依存を、読み手に判定させる材料と依頼文（render の後）
.venv/bin/python .claude/scripts/page_graph.py show                 # 記録した依存と、輪があるか
.venv/bin/python .claude/scripts/page_graph.py loops                # 輪に入る依存を、根拠の文と理由ごと並べる
```

`page_graph.py` は、公開中の 2 ページで動かして確かめた。判定の結果は、人が `progress/plans/page-graph.toml` に書くのでなく、スキル `lesson-review` を使うセッションが書く。
`status`・`set`・`brief` は、`docs/plans/vectors-matrices.md` で動かして確かめた。
依頼文から説明を作らせるコマンドは、スキル `lesson-draft` の「道具」にある（確率行列のページの説明は、8 分ほどでできた）。
`import_lesson.py` は、`docs/lessons/2026-12-19-vectors-matrices/` の触れるページで動かして確かめた。出力の JSON の `figures`・`widgets`・`numbers` が、直す所の数である。

## 出力

- `docs/lessons/<名前>.brief.md`（依頼文。経過ファイルで、git で追わない）
- `docs/lessons/<日付>-<名前>/`（learn-it の材料）
- `<部>/<名前>.qmd`（下書き）と、`_quarto.yml` の目次への 1 行

## 確かめ方

`plans.py status` で、そのページの状態が「下書き」になっている。プレビューでページが開ける（`progress/docs/workflow/build.md`）。
