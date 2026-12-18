#!/bin/sh
# Mac でサイトを作り直す。Python のセルはここで実行され、結果は _freeze/ に入る（_freeze/ はコミットする）
cd "$(dirname "$0")/.." || exit 1
QUARTO_PYTHON="$PWD/.venv/bin/python" exec quarto "${1:-render}" "${@:2}"
