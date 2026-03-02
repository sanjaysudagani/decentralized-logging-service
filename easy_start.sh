#!/usr/bin/env bash
set -euo pipefail

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
fi

python -m app.main
