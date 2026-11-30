#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

PYTHON_BIN="${REPO_ROOT}/.venv/bin/python"
if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Error: Python virtualenv not found at ${PYTHON_BIN}" >&2
  echo "Run: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -e ." >&2
  exit 1
fi

PYTHONPATH="${REPO_ROOT}/src" exec "${PYTHON_BIN}" -m ai_radar.html_renderer "$@"
