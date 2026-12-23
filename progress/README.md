# サイトの進め方

**このサイトを人と LLM（[Claude Code](https://claude.com/claude-code)）で作るための説明。** サイトの説明と準備は [README.md](../README.md) にある。
サイトのページ・テーマ・例のコードはルートに置き、目的・仕組み・構成案・進捗・判断の記録は `progress/` に置く。git は全体で 1 つである。
Claude Code はリポジトリのルートで起動する。Claude が従う決まりは [CLAUDE.md](../CLAUDE.md) と `.claude/rules/`（毎回）・`.claude/guides/`（場面ごと）。パスはすべて、ルートからの相対で書いてある。

```
biophys-notes/
├── README.md               サイトの説明と準備
├── CLAUDE.md・.claude/     Claude の入口、ルール・スキル・スクリプト
├── docs/                   plans/ は構成案（git に載る）、reports/ は Claude の報告、notes/ は人のメモ、lessons/ は経過ファイル（learn-it の材料と依頼文）。plans/ のほかは git に載らない
├── statmech/・thermo/・mechanics/・quantum/・ml/・math/・terms/・logic/・notation/   サイトのページ（部ごと）
├── examples/               例に使う系の値
├── _theme/・_filters/・_quarto.yml   見た目と組み立て
├── scripts/                作り直す・見る入口
└── progress/               決まったこと。目的・仕組み・構成案・進捗・判断の記録
```

**ファイルの細かい説明は [progress/docs/files.md](docs/files.md)、作業の実行方法は [progress/docs/workflow.md](docs/workflow.md) にある。**
何をどこに置くかの決まりは `.claude/rules/layout.md` にある。

## どの文書を、いつ、誰が直すか

| 文書 | 書くこと | いつ直すか | 決めるのは |
|---|---|---|---|
| `progress/policy/` | サイトの目的、誰に届けるか、扱う範囲 | 方針が変わったときだけ | 人 |
| `progress/method.md` | サイトがどう組み立てられるか（文字・論理グラフ・例・非公開の版） | 仕組みを変えたとき | 人（Claude が案を出す） |
| `notation/notation.toml` | 使う文字。すべてのページが従う | 文字を決めたとき・変えたとき | 人（Claude が案を出す） |
| `progress/WORDING.json` | 呼び方に揺れのある言葉の、決めた呼び方 | 言葉を決めたとき・変えたとき | 人（Claude が案を出す） |
| `progress/plans/series.md` | ページの並びと、各ページの問い | 並びを変えたとき | 人 |
| `progress/plans/page-graph.toml` | どのページを読むのに、どのページのどの知識が要るか | ページを査読したとき | 読み手の判定（Claude が書く） |
| `docs/plans/<名前>.md` | 1 ページ分の骨格（目的・芯・完成像・約束・条件。構成案） | ページを作る前、直しを受けたとき | 人が承認する（Claude が書く） |
| `progress/docs/progress.md` | いまの作業・直近の結果・次の一手 | 区切りごと | Claude |
| `progress/docs/decisions.md` | 決めたことと理由 | 人が何かを決めたとき | 人（Claude が書く） |
| `progress/docs/files.md`・`progress/docs/workflow.md`・`progress/docs/workflow/` | ファイルの説明と、作業の実行方法 | ファイルや手順を変えたとき | Claude |
| `docs/reports/` | 会話でできた報告とまとめ | 頼まれたとき | Claude が書く。`progress/` に移すものは人が決める |
| `docs/notes/` | 人のメモ | いつでも | 人 |
| `docs/lessons/` | 経過ファイル: learn-it が作った説明の材料と、learn-it への依頼文 | ページを作るとき | learn-it とスクリプトが書く。Claude は読むだけ |

## ふだんの使い方

| したいこと | 頼み方の例 |
|---|---|
| 続きから始める | `progress/docs/progress.md を読んで、次の一手から続けて` |
| ページの狙いを決める | `/lesson-plan markov-chains` |
| 下書きを作る | `/lesson-draft markov-chains`（構成案を承認したあと） |
| 依存の輪を切る | `/lesson-untangle`（`/lesson-draft` の途中で輪ができたら、自動で使う） |
| 公開する | `/lesson-publish statmech/markov-chains.qmd` |
| 調査してもらう | `〜を調査して`（`docs/reports/` に報告ができる） |
| 報告の内容を採用する | `docs/reports/<話題>.md の結論を採用する。該当する文書に移して` |
| 文字を決める | `〜をどの文字で書くか、notation.toml に足す候補を出して` |
| 方針を変える | `scope.md の扱わないことに〜を足す案を出して。影響するページも` |
| 文書を見る | `/show-md progress/docs/progress.md`（描画したページのリンクが返る） |

## git に載せるもの

| 載せる | 載せない（`.gitignore`） |
|---|---|
| サイトのページ、`_freeze/`、`_theme/`・`_filters/`・`_quarto.yml`、`examples/`、`scripts/`、`notation/`、`requirements.txt`、`README.md`、`CLAUDE.md`、`progress/` の全部、`docs/plans/`（構成案）、`.claude/rules/`・`.claude/guides/`・`.claude/skills/`・`.claude/scripts/`・`.claude/settings.json` | `docs/` の中身（`docs/plans/` を除く）、`_site/`・`_site-private/`、`.venv/`、`.claude/settings.local.json`・`.claude/private-words.txt`、非公開のページ（`advanced/caliber/`） |

**このリポジトリもサイトも公開である。** `progress/` と `docs/plans/` に書いたことも公開される。未発表の研究・他人の情報は、そこにも書かない（`.claude/rules/git-workflow.md` の「公開しないもの」）。

**`docs/` の中身は（`docs/plans/` を除いて）git に載らないので、別のマシンには届かず、消すと git では戻せない。** 残したい内容は `progress/` の該当する文書に移す。
特定のファイルを git に載せたいときは、`.gitignore` に例外（例 `!/docs/reports/<話題>.md`）を足す。
