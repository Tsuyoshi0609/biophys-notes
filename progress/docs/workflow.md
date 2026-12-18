# 作業の実行方法

**何をどの順で実行するか。** ここには順とカテゴリの案内だけを書き、コマンドは `progress/docs/workflow/` の各ページに書く。
書き方は `.claude/rules/docs.md` の「実行方法」。環境の作り方は `README.md` にある。

| カテゴリ | すること | 次に渡すもの |
|---|---|---|
| [ページを作る](workflow/pages.md) | 構成案を書き、説明の材料を作らせ、下書きのページにする | 下書きのページ（`draft: true`） |
| [作り直して確かめる](workflow/build.md) | サイトを作り直し、決まりの検査とテストを通す | `_site/` と `_freeze/` |
| [公開する](workflow/publish.md) | 下書きの印を外し、push して公開する | 公開のサイト |
