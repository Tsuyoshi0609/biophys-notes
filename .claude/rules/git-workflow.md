# git の使い方と、公開しないもの

**1 人で開発し、`main` に直接コミットする。push はそのまま公開になるので、頼まれたときだけ行う。**

| 操作 | 扱い |
|---|---|
| `add`・`commit` | 確認せずに行う。push せずに溜めてよい |
| `push` | **その push を頼まれたときだけ** |
| ブランチ・PR | 頼まれない限り使わない |
| `origin`・リポジトリの作成や名前や公開範囲の変更 | 人が決める |

## 公開しないもの

**このリポジトリもサイトも公開である。** `progress/`・`.claude/`・コミットのメッセージも公開され、消しても複製に残る。

- 未発表の研究・他人の情報・秘密は、下書きでも `progress/` でも置かない。公開しない語は `.claude/private-words.txt`（git で追わない。1 行 1 語）に書くと、`check.py` の `private` がページから拾う（`progress/` とコミットのメッセージは自分で確かめる）
- 未発表の研究のページは `advanced/caliber/`（別の非公開の git）にだけ置く。公開のページで研究に触れるときは `::: {.content-visible when-profile="private"}` の中にだけ書く。囲みが隠すのはサイトの表示だけで、リポジトリでは読めるので、未発表の中身は囲みの中にも書かない。公開のページから非公開の主張に依る・指すことは `check.py` が落とす
- `_site-private/` は公開しない。非公開の git の push も、そのとき頼まれたときだけ
- `docs/` は git に載せない。人が決めたファイルだけを `.gitignore` の例外にする（`layout.md`）

## push は毎回、人の指示を待つ

「push して」は 1 回きりの許可である。打つ直前に「いま、この push を頼まれたか」を確かめる。`lesson-publish` の頼みは、その push を兼ねる。

```bash
git fetch origin && git status -sb && git log --oneline origin/main..HEAD   # origin と、出すコミットを確かめる
git push origin main                                                        # 拒否されたら、止まって人に伝える
```

## セッションの始め

```bash
git remote -v          # origin が Tsuyoshi0609/biophys-notes であること
git status
git pull --ff-only origin main   # 未コミットの変更が無いときだけ。失敗したら、止まって人に伝える
```

## コミット

- **いつ:** 別の目的の作業に移るとき、動く状態になるたび、始めに前の変更が残っていたとき（差分を読んでから。書きかけか分からなければ聞く）。「コミットしますか」と聞かない
- **前に:** `check.py` が 0 件（pre-commit が止める。`git config core.hooksPath .githooks`）。セルを直したページは `./scripts/render.sh` を打ち、`_freeze/` ごと入れる
- **入れ方:** 差分を読み、ファイルを名前で指定する。`git add -A`・`git add .` を使わない
- **分け方:** 1 つのコミットに変更理由は 1 つ。説明の文書は、説明するファイルと同じコミットに
- **メッセージ:** 件名は英語の命令形、本文は日本語でもよい。なぜ変えたかと、分かっている制限・確かめていないことを書く

## してはいけないこと

- `push --force`・`--force-with-lease`。push 済みのコミットへの `commit --amend`・`rebase`
- `git clean`・`git stash --all`。git に載らない `docs/` や `advanced/caliber/` が消える
- 未コミットの変更を捨てる（`reset --hard`・`restore`・`checkout -- <ファイル>`）。要るときは、消える変更を見せて確認する
- 秘密の情報・大きなファイルのコミット、無視されているファイルの `git add -f`

push していない直前のコミットの取り消しは `git reset --soft HEAD~1`。
