#!/usr/bin/env bash
# One command: set up, run all tests, and reproduce every number in results/.
set -e
cd "$(dirname "$0")"
python3 -c 'import sys; sys.exit("Please use Python 3.12 or newer." if sys.version_info < (3, 12) else 0)'
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python run_all.py
