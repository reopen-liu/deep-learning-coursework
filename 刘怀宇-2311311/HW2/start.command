#!/bin/zsh
set -eu
cd "${0:A:h}/.."
if [[ ! -x .venv/bin/python ]]; then
  echo "请先按 README 创建 .venv 并安装依赖"
  exit 1
fi
exec .venv/bin/python shared/launch.py 2
