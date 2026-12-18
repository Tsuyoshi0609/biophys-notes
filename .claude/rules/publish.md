# コミット・push・公開しないもの

- **このリポジトリも、サイトも公開。** 未発表の研究（caliber の未発表部分など）・他人の情報・秘密は、下書きでも置かない。
  公開しない語は `.claude/private-words.txt`（git で追わない。1 行 1 語）に書いておくと、`check.py` の `private` が拾う
- コミットは確認せずにしてよい。**push は、そのとき利用者に頼まれたときだけ**（push はそのまま公開になる）
- コミットの前に `check.py` が 0 件であること（pre-commit フックが止める。フックは `git config core.hooksPath .githooks` で入る）
- Python のセルを足した・直したページは、`./scripts/render.sh` を打ってから `_freeze/` ごとコミットする（Actions は Python を動かさない。古いと `check.py` の `freeze` が拾う）
- `push --force`・履歴の書き換えをしない。いったん公開したものは、消しても複製に残る
