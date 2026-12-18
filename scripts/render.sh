#!/bin/sh
# Mac でサイトを作り直す。Python のセルはここで実行され、結果は _freeze/ に入る（_freeze/ はコミットする）
#   ./scripts/render.sh                       公開の版（_site/）
#   ./scripts/render.sh preview               書きながら見る
#   ./scripts/render.sh render --profile private    非公開（caliber）も入れた版（_site-private/。公開しない）
cd "$(dirname "$0")/.." || exit 1
PY="$PWD/.venv/bin/python"
"$PY" .claude/scripts/freeze_examples.py prepare
QUARTO_PYTHON="$PY" quarto "${1:-render}" "${@:2}" || exit $?
[ "${1:-render}" = render ] && "$PY" .claude/scripts/freeze_examples.py mark
exit 0
