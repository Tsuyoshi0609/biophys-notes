# ページ: 雛形・ファイル名・目次・番号・下書き

あとからページや部を足しても、ほかのページを直さずに済むようにする。

## 雛形（本文のページはこの順の 8 つ）

| 節 | 中身 |
|---|---|
| 導入 | このページの問い・全体の中の立ち位置・結論の予告（`structure.md`） |
| 前提 | `::: {.prereq}` `:::` だけを置く（論理グラフから自動で入る。`math.md`） |
| このページの文字 | 新しく使う文字を、[文字の表](../notation/index.qmd) の名前で並べる |
| 本文 | 例は使う所で紹介する（`readability.md` の 3）。見出しは `###` から。節の切り方は自由（`structure.md`）。主張は定義・仮定・定理と証明で組む（`math.md`）。図・表は `media.md` の基準で使う。節に番号を付けない |
| 関連する話題 | このページの結果が別の文脈でどう現れるか 2〜4 個（`structure.md`） |
| まとめ | 導入の問いへの答え。新しい事実を足さない |
| 演習 | 答えは `::: {.callout-tip collapse="true"}` で折りたたむ |
| このページを使うページ | `::: {.used-in}` `:::` だけを置く（自動）。研究（caliber）の話は `::: {.content-visible when-profile="private"}` の中にだけ書く |

部の入口（`<部>/index.qmd`）は `::: {.part-pages}` `:::` だけを置く。その部のページが目次（`_quarto.yml`）の順に自動で入る。手でリンクを並べない（ページを足したときに抜ける）。

## ファイル名と目次

- ファイル名は内容の英単語（`canonical-ensemble.qmd`）。**番号を付けない**。順番は `_quarto.yml` の `book.chapters` にだけ書く
- 新しい部は `<部>/index.qmd` を作り、`book.chapters` に `- part: <部>/index.qmd` で足し、navbar にも足す
- **ページがまだ無い部は、`- part:` でなく `- <部>/index.qmd` と書く。** Quarto は中身の無い部を左の目次でリンクにしないので、読む人が開けない。入口のページは「準備中。」と出る。最初のページを足すときに `- part: <部>/index.qmd` と `chapters:` に直す
- `_` で始まるファイル・フォルダは Quarto が読まない（`docs/lessons/`・`_table.md` など）
- ページを足したら目次に足す。足し忘れは `check.py` の `toc` が拾う

## 番号

- 節・章に番号を付けない（`number-sections: false`）
- 式・図・表の番号はページの中だけで振る（`crossref.chapters: false`）。ページを足しても、ほかのページの番号は変わらない
- 式は `$$ … $$ {#eq-<名前>}`、図はセルの `#| label: fig-<名前>`。名前は英小文字とハイフンで、サイト全体で 1 つだけ
- 別のページの式・図は直接指さない。その式を含む定義・定理を `@def-…` で指す（フィルタがページ名つきのリンクにする。`math.md`）

## 下書き

- まだ見直していないページは、頭に `draft: true` を書く。上に「下書き」と出る。目次・リンク・検索には出る（`_quarto.yml` の `website: draft-mode: visible`。`book:` の下に書いても Quarto は読まない）
- ただし URL を知っていれば開け、GitHub のリポジトリでも読める（book では `draft-mode: gone` が効かない）。見られて困るものは下書きでも置かない（`git-workflow.md`）
- 見直したら `draft: true` を消す（`lesson-publish`）
