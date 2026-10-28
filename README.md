# Claude Code Fleet — SwiftBar menu bar plugin

A macOS menu bar item showing every live Claude Code session: state, dwell time, and a
one-click jump to the iTerm2 tab that owns it.

```
🟠  ← menu bar item (compact, one emoji per dominant band)
    1 needs you · 2 working · 2 idle
    ── 56_POP-page ─────────────────
    🟢 56-pop-page-47 · working 25s
       ~/projects/56_POP-page
       interactive · pid 40583 · up 18m
       Focus tab in iTerm2          ← brings the real tab forward
       Open transcript in terminal
       Open in editor / Reveal in Finder / Copy path
```

## Layout

| path | role |
|---|---|
| `swiftbar-plugins/claudefleet.10s.sh` | SwiftBar entry point; sets PATH + env, execs the renderer |
| `scripts/fleet-status.sh` | thin wrapper |
| `scripts/fleet-status.py` | renders the bar item + dropdown |
| `scripts/fleet-glyphs.py` | pixel-mascot PNG renderer (Pillow) |
| `scripts/fleet-action.sh` | menu row actions: `editor`, `finder`, `copy`, `copy-text`, `focus` |

Install with `./install.sh` (copies into `~/.claude/`, where SwiftBar's plugin directory points).

## How it works

Session data comes from `claude agents --json` — the native FleetView feed, cached 5s in
`$TMPDIR/claude-fleet-status.json` so a 10s refresh doesn't spawn `claude` constantly.
Both feed shapes (`.state` for background, `.status` for interactive) collapse onto four
bands: needs / working / idle / done. Dwell time needs its own state file, since
`startedAt` only says when the session began.

### iTerm2 tab focusing

The mapping needs no hooks and no bookkeeping, because a session's tty is a stable handle
that both sides already know:

```
claude pid  →  ps -o tty=  →  /dev/ttys003  →  iTerm2 session whose tty matches  →  select + activate
```

iTerm2's AppleScript exposes `tty` per session. Sessions whose tty resolves to `??`
(detached, background) get no Focus row, so the menu never offers a dead action.

First click raises a one-time *"SwiftBar wants to control iTerm2"* prompt; without
approval the AppleScript silently no-ops.

## The notch trap — read this before debugging invisibility

The item was invisible for ten days, and **none of the obvious signals showed it**:

- `DisabledPlugins` was empty — plugin enabled
- `NSStatusItem Visible claudefleet = 1` — macOS considered it visible
- the script exited 0 in 0.7s with no stderr and valid output
- pinning `NSStatusItem Preferred Position` had no effect (400 → 600 → 520 all landed at x=820)

macOS packs status items right-to-left. When the bar is full, the **leftmost item is
pushed against the notch and silently never drawn** — and a pinned preferred position is
ignored outright when no free slot exists. On this 14" MBP the screen is 1512pt and the
notch spans **x 663–848**; anything overlapping that is invisible.

Diagnose with real geometry rather than screenshots or guesswork. Needs Accessibility
permission for the terminal:

```bash
# where is the item, and how wide?
osascript -e 'tell application "System Events" to tell process "SwiftBar"
  repeat with mbi in (menu bar items of menu bar 1)
    set pos to position of mbi
    set sz to size of mbi
    ...
' 

# exact notch bounds
osascript -l JavaScript -e 'ObjC.import("AppKit");
  var s = $.NSScreen.mainScreen;
  s.auxiliaryTopLeftArea.size.width + " .. " + s.auxiliaryTopRightArea.origin.x'
```

Swap `"SwiftBar"` for any process to map the whole bar. Note `screencapture` is useless
for this — without Screen Recording permission it returns solid black, not an error.

The fix is freeing horizontal space; ~40pt was enough here:

```bash
defaults write com.apple.TextInputMenu visible -bool false   # hides the DE input menu, ~44pt
killall TextInputMenuAgent                                   # revert with -bool true
```

The item then landed at x=902, clear of the notch. Shortening the clock (dropping day and
date) frees ~55pt if you'd rather keep the input menu. A menu bar manager such as Ice
solves the crowding permanently.

## Why emoji instead of the mascot

The wrapper sets `FLEET_GLYPH=0`. In compact mode the title is a single space and the
mascot rides in as a bare `image=` payload — so if that image ever fails to draw, the
whole item is invisible rather than merely ugly. Emoji always draws. Set `FLEET_GLYPH=1`
to get the mascot back (54pt vs 41pt, so it still clears the notch here, with less margin).

Env knobs:

| var | values | effect |
|---|---|---|
| `FLEET_STYLE` | `compact` (default) / `full` | one dominant band, or all bands plus a label |
| `FLEET_GLYPH` | `1` (default) / `0` | mascot image, or emoji |

A TTY run prints one line (`🟠2 🟢1 🔵3 · Needs you`), so the same script works as a shell status check.
