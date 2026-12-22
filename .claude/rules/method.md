# 仕組みの文書（`progress/method.md`）

**サイトがどう組み立てられるかは `progress/method.md` に書く。** 文字・論理グラフ・例の値・見た目・検査・非公開の版が、どのファイルから何を作るかの説明である。
ページを書く人が守る決まりは、ここでなく `notation.md` と `.claude/guides/page-format.md`・`page-figures.md` にある。

- **`progress/method.md` だけで仕組みの全体がわかるように書く。** 流れを切る細かい話だけを `progress/method/<名前>.md` に分け、該当する節に要点を 1〜2 文で書いてリンクする
- 書くのは、いま動いている仕組みだけ。実行のコマンドは `progress/docs/workflow/`、採用しなかった案の理由は `progress/docs/decisions.md` に書く
- **仕組みを変えるのは人が決めてから。** 変えたら、`progress/method.md` とスクリプト・テストを同じ作業の中で合わせる
- 文書とコードが食い違っていたら、どちらが正しいかを人に聞く。黙って片方に合わせない
- 文字の決まりは `notation.md`（正本は `notation/notation.toml` の 1 つだけ）
