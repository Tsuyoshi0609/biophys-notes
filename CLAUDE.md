# biophys-notes

統計力学・量子力学・数学・発展の教材サイト（Quarto の book）。公開先は https://tsuyoshi0609.github.io/biophys-notes/ 。
main に push すると GitHub Actions が check → render → gh-pages に公開する。

## 作業の流れ

テーマ → `/learn-it`（どこでもよい。保存先は `_lessons/`）→ `/lesson import` で下書きのページにする → 解説・図・動画を足し、
頼まれた直しを繰り返す → `/lesson publish` で公開する。スキルは `.claude/skills/lesson/`。

## 決まり（.claude/rules/）

| ファイル | 中身 |
|---|---|
| `page.md` | ページの雛形・ファイル名・目次・番号・下書き |
| `notation.md` | 文字はマクロで書く・付け替え方・ページをまたぐ参照 |
| `writing.md` | 文体・通しの例・演習・図 |
| `media.md` | 動画・触れるページ・画像の置き場所と大きさ |
| `publish.md` | コミット・push・公開しないもの |

## コマンド

| したいこと | コマンド |
|---|---|
| 書きながら見る | `./scripts/render.sh preview` |
| 作り直す（Python のセルを実行し `_freeze/` を更新） | `./scripts/render.sh` |
| 文字の表を作り直す | `.venv/bin/python .claude/scripts/notation_build.py` |
| 決まりを確かめる | `.venv/bin/python .claude/scripts/check.py` |
| learn-it の出力を取り込む | `.venv/bin/python .claude/scripts/import_lesson.py <フォルダ> --part <部> [--after <ページ>]` |
| スクリプトのテスト | `.venv/bin/python -m unittest discover -s .claude/scripts/tests` |
