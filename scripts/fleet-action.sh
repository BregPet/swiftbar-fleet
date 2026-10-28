#!/bin/bash
# Menu-bar row actions for the Claude Code fleet plugin.
#
#   fleet-action.sh editor    <path>   open the folder in VS Code / Cursor
#   fleet-action.sh finder    <path>   reveal in Finder
#   fleet-action.sh copy      <path>   copy the path to the clipboard
#   fleet-action.sh copy-text <text>   copy an arbitrary string (session id)
#   fleet-action.sh focus     <tty>    bring the iTerm2 tab on that tty to the front
#
# SwiftBar runs these with a minimal PATH and no shell profile.
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

verb="$1"
arg="$2"
[ -n "$verb" ] || exit 0

case "$verb" in
    editor)
        for editor in cursor code; do
            if command -v "$editor" >/dev/null 2>&1; then
                exec "$editor" "$arg"
            fi
        done
        # No CLI shim installed - fall back to whatever owns the folder.
        exec open "$arg"
        ;;
    finder)
        exec open "$arg"
        ;;
    copy | copy-text)
        printf '%s' "$arg" | pbcopy
        ;;
    focus)
        # A session's tty is the one stable handle back to the tab that owns it:
        # iTerm2 hands out the same value, so no bookkeeping is needed on our side.
        [ -n "$arg" ] || exit 1
        osascript - "/dev/${arg#/dev/}" <<'APPLESCRIPT'
on run argv
    set target to item 1 of argv
    tell application "iTerm2"
        repeat with w in windows
            repeat with t in tabs of w
                repeat with s in sessions of t
                    if tty of s is target then
                        select w
                        select t
                        select s
                        activate
                        return
                    end if
                end repeat
            end repeat
        end repeat
    end tell
end run
APPLESCRIPT
        ;;
    *)
        exit 1
        ;;
esac
