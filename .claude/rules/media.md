# 動画・触れるページ・画像

| もの | 置き場所 | 決まり |
|---|---|---|
| 動画 | `<部>/media/<ページ名>.mp4`（字幕 `.vtt`・表紙 `.png` も同じ名前で） | 1 本 20 MB まで（`check.py` の `media`）。超えたら `ffmpeg -crf 28` などで縮める。ページには `{{< video media/<ページ名>.mp4 >}}` |
| 触れるページ（learn-it の `index.html`） | `<部>/media/<ページ名>/index.html` | ページに `<iframe src="media/<ページ名>/index.html" loading="lazy">` で埋める。`_quarto.yml` の `project.resources` に `"*/media/**"` があるので、そのまま公開される |
| 画像 | セルで描く（`_freeze/` に入る）。描けないものだけ `<部>/media/` に置く | 1 枚 2 MB まで |

- ファイル 1 つ 50 MB まで（GitHub の上限 100 MB より手前で止める）
- 動画の字幕は `.srt` を `.vtt` に直して置く（`import_lesson.py` がする）
