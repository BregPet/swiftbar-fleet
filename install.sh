#!/bin/bash
# Install the fleet plugin into ~/.claude, where SwiftBar's plugin directory points.
#
#   ./install.sh          copy repo -> ~/.claude
#   ./install.sh --back   copy ~/.claude -> repo (capture live edits before committing)
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/.claude"

if [ "${1:-}" = "--back" ]; then
    src_scripts="$DEST/scripts";          dst_scripts="$REPO/scripts"
    src_plugins="$DEST/swiftbar-plugins"; dst_plugins="$REPO/swiftbar-plugins"
else
    src_scripts="$REPO/scripts";          dst_scripts="$DEST/scripts"
    src_plugins="$REPO/swiftbar-plugins"; dst_plugins="$DEST/swiftbar-plugins"
fi

mkdir -p "$dst_scripts" "$dst_plugins"
for f in fleet-status.sh fleet-status.py fleet-glyphs.py fleet-action.sh; do
    cp "$src_scripts/$f" "$dst_scripts/$f"
done
cp "$src_plugins/claudefleet.10s.sh" "$dst_plugins/claudefleet.10s.sh"
chmod +x "$dst_scripts"/fleet-*.sh "$dst_scripts"/fleet-*.py "$dst_plugins"/claudefleet.10s.sh

if [ "${1:-}" = "--back" ]; then
    echo "Pulled live files into $REPO"
    exit 0
fi

# SwiftBar reads the plugin directory from its own prefs; point it here if unset.
if ! defaults read com.ameba.SwiftBar PluginDirectory >/dev/null 2>&1; then
    defaults write com.ameba.SwiftBar PluginDirectory -string "$DEST/swiftbar-plugins"
    echo "Set SwiftBar PluginDirectory -> $DEST/swiftbar-plugins"
fi

open -g "swiftbar://refreshallplugins" 2>/dev/null || true
echo "Installed to $DEST. If the item is invisible, read the notch section in README.md."
