#!/usr/bin/env python3
"""Compact Claude Code FleetView status for a menu-bar host (SwiftBar / xbar).

Piped run (SwiftBar) -> mascot strip in the bar + a grouped, clickable dropdown.
TTY run              -> one emoji line, e.g. "🟠2 🟢1 🔵3 · Needs you".

Data source: `claude agents --json` (native FleetView feed).
  background sessions carry .state  (blocked | working | needs | done | idle)
  interactive sessions carry .status (busy | idle)

Env:
  FLEET_STYLE=icon|full   icon (default) = mascots only; full adds "Needs you · 3"
  OS_APPEARANCE           set by SwiftBar; falls back to AppleInterfaceStyle
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
CLAUDE_BIN = HOME / ".local/bin/claude"
SCRIPTS = Path(__file__).resolve().parent
ACTION = SCRIPTS / "fleet-action.sh"
PROJECTS = HOME / "projects"
TMP = Path(os.environ.get("TMPDIR", "/tmp"))
CACHE = TMP / "claude-fleet-status.json"
STATE = TMP / "claude-fleet-state.json"
CACHE_TTL = 5

# Both feed shapes collapse onto these four bands, in priority order.
BANDS = ("needs", "working", "idle", "done")
BAND_OF = {
    "blocked": "needs",
    "needs": "needs",
    "busy": "working",
    "working": "working",
    "done": "done",
    "idle": "idle",
}
EMOJI = {"needs": "🟠", "working": "🟢", "idle": "🔵", "done": "⚪"}
LABEL = {"needs": "Needs you", "working": "Working", "idle": "Idle", "done": "Done"}
DIM = "#8e8e93"


# ---- data ---------------------------------------------------------------------


def feed():
    """`claude agents --json`, cached so a 10s refresh doesn't spawn claude constantly."""
    if CACHE.exists() and time.time() - CACHE.stat().st_mtime < CACHE_TTL:
        try:
            return json.loads(CACHE.read_text())
        except (ValueError, OSError):
            pass
    if not CLAUDE_BIN.exists():
        return None
    try:
        out = subprocess.run(
            [str(CLAUDE_BIN), "agents", "--json"],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout
        sessions = json.loads(out)
    except (OSError, subprocess.SubprocessError, ValueError):
        # Fall back to a stale snapshot rather than blanking the menu item.
        try:
            return json.loads(CACHE.read_text())
        except (ValueError, OSError):
            return None
    try:
        tmp = CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(sessions))
        tmp.replace(CACHE)
    except OSError:
        pass
    return sessions


def band_of(session):
    raw = session.get("state") or session.get("status") or "idle"
    return BAND_OF.get(raw, "idle")


def track_bands(sessions):
    """Stamp each session with when it entered its current band.

    startedAt only says when the session began, so dwell time ("blocked 4m")
    needs its own little state file, rewritten on every run.
    """
    now = time.time()
    try:
        prev = json.loads(STATE.read_text())
    except (ValueError, OSError):
        prev = {}
    current = {}
    for s in sessions:
        sid = s.get("sessionId", "")
        was = prev.get(sid)
        since = was["since"] if was and was.get("band") == s["_band"] else now
        s["_since"] = since
        current[sid] = {"band": s["_band"], "since": since}
    try:
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(current))
        tmp.replace(STATE)
    except OSError:
        pass


def stamp_ttys(sessions):
    """Resolve pid -> tty in one `ps`, so only tabs we can actually reach get a
    Focus row. Detached or background sessions come back as "??" and get none.
    """
    pids = [str(s["pid"]) for s in sessions if s.get("pid")]
    if not pids:
        return
    try:
        out = subprocess.run(
            ["ps", "-o", "pid=,tty=", "-p", ",".join(pids)],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return
    ttys = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] != "??":
            ttys[parts[0]] = parts[1]
    for s in sessions:
        s["_tty"] = ttys.get(str(s.get("pid", "")), "")


def elapsed(since):
    secs = max(0, int(time.time() - since))
    if secs < 60:
        return f"{secs}s"
    mins = secs // 60
    if mins < 60:
        return f"{mins}m"
    hours, mins = divmod(mins, 60)
    if hours < 24:
        return f"{hours}h{mins:02d}m"
    return f"{hours // 24}d{hours % 24}h"


def group_of(cwd):
    """Top-level project folder, so sibling sessions in one repo stack together."""
    path = Path(cwd)
    try:
        parts = path.relative_to(PROJECTS).parts
        return parts[0] if parts else "projects"
    except ValueError:
        return path.name or cwd


def sanitize(text):
    # "|" is SwiftBar's param separator, and newlines would split the row.
    return str(text).replace("|", "¦").replace("\n", " ").strip()


# ---- rendering ----------------------------------------------------------------


def appearance():
    env = os.environ.get("OS_APPEARANCE", "").lower()
    if env in ("dark", "light"):
        return env
    try:
        out = subprocess.run(
            ["defaults", "read", "-g", "AppleInterfaceStyle"],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
        return "dark" if "dark" in out.lower() else "light"
    except (OSError, subprocess.SubprocessError):
        return "dark"


def glyph_strip(groups, scale=2):
    """Base64 mascot strip, or "" if Pillow / the renderer is unavailable."""
    try:
        spec = importlib.util.spec_from_file_location(
            "fleet_glyphs", SCRIPTS / "fleet-glyphs.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.to_base64(groups, scale=scale, appearance=appearance())
    except Exception:
        return ""


def param(value):
    """SwiftBar splits params on spaces unless they are quoted."""
    value = str(value)
    return f'"{value}"' if " " in value else value


def action_row(title, verb, arg, extra=""):
    if not ACTION.exists():
        return None
    return (
        f"--{title} | bash={param(ACTION)} param1={verb} param2={param(arg)} "
        f"terminal=false{extra}"
    )


def session_rows(session, out):
    band = session["_band"]
    cwd = session.get("cwd", "")
    sid = session.get("sessionId", "")
    name = session.get("name") or Path(cwd).name or sid[:8]
    dwell = elapsed(session["_since"])
    out.append(f"{EMOJI[band]} {sanitize(name)}  ·  {band} {dwell}")

    sub = str(Path(cwd)).replace(str(HOME), "~")
    out.append(f"--{sanitize(sub)} | color={DIM}")
    if session.get("kind") == "interactive":
        pid = session.get("pid")
        started = elapsed(session.get("startedAt", 0) / 1000)
        out.append(f"--interactive · pid {pid} · up {started} | color={DIM}")
    out.append("-----")

    resume_title = (
        "Resume in terminal"
        if session.get("kind") != "interactive"
        else "Open transcript in terminal"
    )
    if session.get("_tty"):
        row = action_row("Focus tab in iTerm2", "focus", session["_tty"])
        if row:
            out.append(row)
    if sid:
        out.append(
            f"--{resume_title} | bash={param(CLAUDE_BIN)} param1=--resume param2={sid} terminal=true"
        )
    for title, verb in (
        ("Open in editor", "editor"),
        ("Reveal in Finder", "finder"),
        ("Copy path", "copy"),
    ):
        row = action_row(title, verb, cwd)
        if row:
            out.append(row)
    if sid:
        row = action_row("Copy session id", "copy-text", sid)
        if row:
            out.append(row)


def dropdown(sessions, counts):
    out = ["---"]
    summary = " · ".join(f"{counts[b]} {LABEL[b].lower()}" for b in BANDS if counts[b])
    out.append(f"{summary} | size=11 color={DIM}")
    out.append("---")

    rank = {b: i for i, b in enumerate(BANDS)}
    groups = {}
    for s in sessions:
        groups.setdefault(group_of(s.get("cwd", "")), []).append(s)

    def sort_key(s):
        return (rank[s["_band"]], s["_since"])

    for name in sorted(groups, key=lambda g: sort_key(min(groups[g], key=sort_key))):
        rows = sorted(groups[name], key=sort_key)
        out.append(f"{sanitize(name)} | size=11 color={DIM}")
        for s in rows:
            session_rows(s, out)

    out.append("---")
    out.append(
        f"Open agent view | bash={param(CLAUDE_BIN)} param1=agents terminal=true"
    )
    out.append("Refresh | refresh=true")
    return out


def main():
    sessions = feed()
    interactive = sys.stdout.isatty()

    if sessions is None:
        print("⚠️ claude unavailable" if interactive else "⚠️ | color=#8e8e93")
        return
    if not sessions:
        print("○ Claude" if interactive else "○ | color=#8e8e93")
        return

    for s in sessions:
        s["_band"] = band_of(s)
    track_bands(sessions)
    stamp_ttys(sessions)

    counts = {b: sum(1 for s in sessions if s["_band"] == b) for b in BANDS}
    groups = [(b, counts[b]) for b in BANDS if counts[b]]
    head = groups[0][0]

    if interactive:
        strip = " ".join(f"{EMOJI[b]}{c}" for b, c in groups)
        print(f"{strip} · {LABEL[head]}")
        return

    # A full menu bar plus the notch leaves very little room: anything wider than
    # ~55pt gets parked under the notch and never draws. Hence compact by default
    # - one mascot for the band that matters, counted; the rest is in the dropdown.
    style = os.environ.get("FLEET_STYLE", "compact")
    if style == "compact":
        shown, scale = [(head, counts[head])], 3
    else:
        shown, scale = groups, 2

    text = f"{LABEL[head]} · {len(sessions)}" if style == "full" else " "
    # FLEET_GLYPH=0 falls back to the emoji strip. The mascot renders as a bare
    # image on a single-space title, so if it ever fails to draw the whole item
    # is invisible rather than merely ugly - emoji always draws.
    b64 = (
        glyph_strip(shown, scale=scale) if os.environ.get("FLEET_GLYPH") != "0" else ""
    )
    if b64:
        print(f"{text} | image={b64}")
    else:
        emoji = "".join(f"{EMOJI[b]}{c if c > 1 else ''}" for b, c in shown)
        print(emoji if style != "full" else f"{emoji} {LABEL[head]} · {len(sessions)}")

    for line in dropdown(sessions, counts):
        print(line)


if __name__ == "__main__":
    main()
