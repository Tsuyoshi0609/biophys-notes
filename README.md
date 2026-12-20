# 生物物理の基礎ノート

統計力学・熱力学・解析力学・量子力学・機械学習・数学を定義と導出でつなぐノートのサイト（Quarto の book）。公開先: https://tsuyoshi0609.github.io/biophys-notes/

サイトの進め方（人と Claude Code でどう作るか）は [progress/README.md](progress/README.md)、Claude が従う決まりは [CLAUDE.md](CLAUDE.md) にある。

## 更新のしかた

```sh
./scripts/render.sh            # Mac で作り直す（Python のセルを実行し、結果を _freeze/ に入れる）
./scripts/render.sh preview    # 書きながら見る
git add <ファイル> && git commit -m "..." && git push origin main   # push すると GitHub Actions が公開する
```

- Python のセルを足した・直したページは、push の前に必ず `./scripts/render.sh` を打ち、`_freeze/` もコミットする（Actions は Python を実行しない）
- 新しいページは `_quarto.yml` の `book.chapters` に足す
- 未発表の研究の中身は置かない（このリポジトリもサイトも公開）

## 初めて使う Mac で

```sh
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r requirements.txt
```

Quarto は https://quarto.org/docs/get-started/ から入れる。
