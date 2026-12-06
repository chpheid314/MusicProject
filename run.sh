#!/usr/bin/env bash

# Suppress pygame welcome banner so stdout stays clean
export PYGAME_HIDE_SUPPORT_PROMPT=1

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if command -v python3 >/dev/null 2>&1 && python3 -c "import sys" >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1 && python -c "import sys" >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "run.sh:1:1: error [SYS001]: Python interpreter not found" >&2
    exit 1
fi

"$PYTHON_CMD" "$SCRIPT_DIR/main.py" "$@"
exit $?