---
name: lesson
description: このサイトのページを、構成案 → 利用者の確認 → learn-it（裏で、文脈なし）→ 見直し → ページの順に作るとき（/lesson status・plan・learn・review・import・edit・publish）、構成案への利用者の直しを受けたときに使う。
---
# lesson

## 目的

1 ページを、利用者が確かめた構成どおりに書く。構成はこのセッションの LLM が決まりから立て、説明の材料は learn-it に文脈なしで作らせ、
ページにするのはこのセッションの LLM がする。途中の状態は全部ファイル（`_plans/<名前>.md` の「> 状態:」）にあるので、会話を消しても続きから進める。

- 良い結果: どの節も目標と結果で閉じ、確かめの問いに答えられ、関連する話題に触れ（`.claude/rules/structure.md`）、主張が導出を辿れる（`math.md`）。
  式ごとに読み方・意味・使い道が文で書かれ、読む人が問いを持って読み進められる（`readability.md`）
- 悪い結果: 利用者が見ていない構成で learn-it を回す／learn-it にサイトの事情を渡して、題そのものの説明が歪む／材料の見出しが残ったページ／
  定義と定理が並ぶだけで間の文が無いページ／例の管理など書き手の都合が本文に出るページ
- 迷ったら: 進めずに構成案に書いて利用者に見せる

## 状態と次にすること

| 状態 | 意味 | 次にすること |
|---|---|---|
| 未着手 | `_plans/series.md` にあるが構成案が無い | `/lesson plan` |
| 案 | 構成案を書いた | 利用者の確認を待つ（直しを受けたら構成案を直す。「それで良い」で `承認`） |
| 承認 | 利用者が構成を確かめた | `/lesson learn` |
| 材料 | learn-it の材料ができた | `/lesson review` → `/lesson import` |
| 下書き | ページを書いた（`draft: true`） | 利用者の見直し → `/lesson publish` |
| 公開 | 公開した | |

## 手順

`<名前>` はページのファイル名（`series.md` の名前）。番号（`series.md` の #）でも指せる。コマンドは根（`~/biophys-notes`）で打つ。

### status

1. 【機械】`.venv/bin/python .claude/scripts/plans.py status` → 一覧（段・名前・状態・材料）。状態ごとに上の表の「次にすること」を添えて返す

### plan <名前>…

1. 【判断】読む: `.claude/rules/structure.md`・`readability.md`・`math.md`・`writing.md`・`_plans/series.md`、前後のページの構成案と、前提になるページ（あれば）。
   説明の芯の作り方は learn-it の `~/research-skills/skills/learn-it/reference/core.md` と `html.md` の 1 を手本にする（`readability.md` の「手本として読むもの」）。
   前のページで定義した主張は、ここで定義し直さず参照する
2. 【判断】`_plans/_template.md` を写して `_plans/<名前>.md` を書く（状態: 案）。決まり（`structure.md` の「構成案に書くこと」）を全部満たす。
   主張の名前はサイト全体で 1 つだけ（既にある名前は `grep -rn "{#<種類>-" --include=*.qmd .` で確かめる）。
   ブロックごとに、主張か具体例かを `math.md` の「考え方」で考えて決める。節ごとに、読む人の問い・柱の式の読み方と意味と使い道・境目を書く（`readability.md`）
3. 返す: ページごとに、問い・節の目標と結果（1 行ずつ）・確かめの問い・関連する話題を短く並べ、構成案のパスを添える。
   最後に「この構成で learn-it に回してよいか」を聞いて止まる。いくつか頼まれたら全部書いてから 1 回で返す

### 構成案への直し（利用者の言葉）

1. 【判断】構成案を直し、「確認の記録」に日付・利用者の言葉の要旨・変えたことを 1〜3 行で足す。決まりと食い違う直しなら、食い違いを示して聞く
2. 利用者が構成を良いと言ったら【機械】`plans.py set <名前> 承認`。続けて learn を始める（頼まれていなければ、始めてよいかだけ聞く）

### learn <名前>…

1. 【機械】`plans.py brief <名前>` → `_plans/<名前>.brief.md`（依頼文）。`status: 1`（承認されていない）なら止まる
2. 【接続】Agent を `subagent_type: general-purpose`・`run_in_background: true` で起こす（fork にしない。文脈を渡さないため）。prompt は次の文と依頼文の全文だけ:
   > Skill ツールで `research-skills:learn-it` を呼び、下の依頼文の全文（1 行目の題から最後まで。「---」の後の構成も含む）を引数にして、そのまま実行してください。
   > 質問はしないでください。終わったら、題のフォルダの絶対パスと、作ったファイルの名前の一覧だけを返してください。（このあとに依頼文の全文）
   - ページごとに 1 つずつ起こす。いくつかを同時に回してよい（互いに別のフォルダに書く）
3. 返す: 回したページと、終わったら知らせること。待つ間は止まる
4. 終わりの知らせが来たら【機械】`plans.py set <名前> 材料 --material <題のフォルダ>`、続けて review

### review <名前>

1. 【判断】材料（`core.md`・`answer.md`・あれば `index.html`）を構成案と照らす: 節ごとに目標と結果が書かれているか、主張と証明が正しく辿れるか、
   例の数（`examples/ubf.py` で計算して確かめる）、確かめの問いに材料から答えられるか、関連する話題・言及すべき内容が入っているか、
   `readability.md` の 1〜6 を満たすか（式の読み方・意味・使い道・境目の文があるか）
2. 【判断】足りない・誤りがあれば、構成案の「learn-it の見直し」に箇条で書き（読めない所は、読む人に何が起きるかで書く。書き方の型を指示しない）、learn をもう 1 回だけ回す（依頼文に見直しが入る）。
   2 回目も足りない所は、ページを書く段で自分で補い、報告に書く
3. 足りていれば import へ進む

### import <名前>

1. 【機械】`.venv/bin/python .claude/scripts/import_lesson.py <題のフォルダ> --part <部> --plan _plans/<名前>.md [--after <前のページ>]`。
   部と位置は構成案と `series.md` の順から決める。`status: 1` なら `error` を示して止まる
2. 【判断】`<!-- TODO` を全部埋め、材料の節を本文の節に書き直して消す（`readability.md`・`writing.md`・`math.md`・`structure.md`・`notation.md`）。
   材料の文（絵・例・誤解・段の説明）はブロックの間の文の材料で、捨てない。書き終えたら `readability.md` の「書き終えたら、読む人として読む」を 1 回通す。
   式の文字は表のマクロで。表に無い量は先に `notation/notation.toml` に足して `notation_build.py` を打つ。例の数は Python のセルで `examples.ubf` から計算する
3. 【機械】`./scripts/render.sh` → `.venv/bin/python .claude/scripts/check.py`。問題があれば 2 に戻る（2 回まで。残れば示す）
4. 【機械】`plans.py set <名前> 下書き` → コミット（push しない）。プレビュー（`./scripts/render.sh preview --no-browser --port 4321` が動いていなければ裏で起こす）の
   URL `http://localhost:4321/<部>/<名前>.html` を返す

### edit <ページ> <直したいこと>

1. 【判断】依頼の範囲だけ直す。決まりと食い違う依頼なら、食い違いを示してどちらにするか聞く
2. 【機械】import の 3（プレビューが動いていれば URL だけ返す）。構成が変わったら構成案も同じ向きに直す

### publish <ページ>

1. 【機械】`.venv/bin/python .claude/scripts/publish_page.py <部>/<名前>.qmd`。`status: 1`（TODO が残る・構成の決まりに外れる）なら示して止まる
2. 【機械】`./scripts/render.sh` → `check.py` が 0 件 → `plans.py set <名前> 公開` → コミット → `git push origin main`（この依頼が push の依頼を兼ねる）
3. 【機械】`gh run watch` で Actions の終わりを待ち、`https://tsuyoshi0609.github.io/biophys-notes/<部>/<名前>.html` が 200 を返すかを確かめて報告する

## 規則

- learn-it には `plans.py brief` の依頼文だけを渡す。サイト・ほかのページ・利用者との会話・決まりのファイルを渡さない（材料が題そのものの説明になるように）
- 承認されていない構成案で learn を回さない
- push するのは publish の段だけ（`.claude/rules/publish.md`）
- 未発表の研究（caliber）・他人の情報を、構成案・下書き・learn-it の依頼に書かない。`_plans/` も公開のリポジトリに入る
- `_lessons/` の中は直さない（材料として読むだけ）。動画が 20 MB を超えて縮められなければ止まる（`media.md`）
