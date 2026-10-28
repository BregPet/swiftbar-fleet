#!/bin/bash
# Entry point for the Claude Code fleet menu-bar item.
#
# Bare run      -> one emoji line, e.g.  "🟠2 🟢1 🔵3 · Needs you"
# SwiftBar/xbar -> mascot strip plus a grouped, clickable dropdown
#
# All the logic lives in fleet-status.py; this stays a shim so the SwiftBar
# plugin and any shell aliases keep pointing at one stable path.
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

exec python3 "$(dirname "$0")/fleet-status.py" "$@"
