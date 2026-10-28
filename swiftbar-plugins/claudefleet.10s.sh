#!/bin/bash
# <xbar.title>Claude Code Fleet</xbar.title>
# <xbar.version>1.0</xbar.version>
# <xbar.author>Peter Bregeon</xbar.author>
# <xbar.desc>Shows Claude Code FleetView session states as pixel-mascot glyphs, with a per-project session menu.</xbar.desc>
# <xbar.dependencies>bash,python3,pillow</xbar.dependencies>
# <swiftbar.hideAbout>true</swiftbar.hideAbout>
# <swiftbar.hideRunInTerminal>true</swiftbar.hideRunInTerminal>
# <swiftbar.hideLastUpdated>true</swiftbar.hideLastUpdated>
# <swiftbar.hideDisablePlugin>true</swiftbar.hideDisablePlugin>

# SwiftBar launches plugins with a minimal PATH; jq and python3 live in Homebrew.
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

# Emoji rather than the mascot image: an image that fails to draw leaves the
# whole item invisible, because the title in compact mode is only a space.
export FLEET_GLYPH=0
export FLEET_STYLE=compact

exec "$HOME/.claude/scripts/fleet-status.sh"
