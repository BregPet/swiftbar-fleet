#!/usr/bin/env python3
"""Render Claude Code session states as a strip of pixel-mascot glyphs.

Bitmap was extracted from the Claude Code app icon: 16x5 cells, 12-wide head,
two eyes, four legs, full-bleed arm row.

A band with more than one session gets a pixel digit next to its mascot, so the
strip stays one mascot per band no matter how many sessions are open.

Usage:
    fleet-glyphs.py needs working idle             # -> base64 PNG on stdout
    fleet-glyphs.py needs:2 working:1 idle:5       # counts render as digits
    fleet-glyphs.py --appearance light --scale 6 --out /tmp/x.png needs:3 idle
"""

import argparse
import base64
import io
import sys

from PIL import Image

SPRITE = (
    "0011111111111100",
    "0011011111101100",
    "1111111111111111",
    "0011111111111100",
    "0001010000101000",
)

# 3x5 pixel font, only what a session count needs.
DIGITS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "001"),
    "+": ("000", "010", "111", "010", "000"),
}

CELL_W, CELL_H = len(SPRITE[0]), len(SPRITE)

# Bands map onto the states `claude agents --json` reports. Idle and done carry
# a lower alpha: they are context, not something to look at.
PALETTES = {
    "dark": {
        "needs": (255, 149, 0, 255),  # blocked / needs you - orange
        "working": (48, 209, 88, 255),  # busy / working      - green
        "idle": (100, 210, 255, 145),  # idle                - dim blue
        "done": (142, 142, 147, 145),  # finished            - dim grey
    },
    # A light menu bar washes out the bright system colors, so go darker.
    "light": {
        "needs": (214, 105, 0, 255),
        "working": (26, 140, 56, 255),
        "idle": (0, 106, 184, 180),
        "done": (108, 108, 114, 180),
    },
}

# Cells in the source icon are 26px wide x 53px tall, so a row is twice as tall
# as a column is wide. Keep that or the mascot comes out squashed and too wide.
ROW_ASPECT = 2


def _blit(px, bitmap, x0, y0, sx, sy, color):
    for row, bits in enumerate(bitmap):
        for col, bit in enumerate(bits):
            if bit != "1":
                continue
            for dy in range(sy):
                for dx in range(sx):
                    px[x0 + col * sx + dx, y0 + row * sy + dy] = color


def render(groups, scale=4, pad=1, appearance="dark"):
    """Draw one mascot per band, left to right, on a transparent canvas.

    `groups` accepts either bare band names or (band, count) pairs.
    """
    palette = PALETTES.get(appearance, PALETTES["dark"])
    groups = [(g, 1) if isinstance(g, str) else g for g in groups] or [("idle", 1)]

    sx, sy = scale, scale * ROW_ASPECT
    mascot_w, mascot_h = CELL_W * sx, CELL_H * sy
    inner_gap, group_gap = sx, 3 * sx
    # Digits use square pixels: at the mascot's row aspect they would be slivers.
    dpx = sy
    digit_w = 3 * dpx

    def label(count):
        return str(count) if count < 100 else "9+"

    widths = []
    for _band, count in groups:
        w = mascot_w
        if count > 1:
            text = label(count)
            w += inner_gap + len(text) * digit_w + (len(text) - 1) * sx
        widths.append(w)

    img = Image.new(
        "RGBA",
        (
            sum(widths) + group_gap * (len(groups) - 1) + 2 * pad * sx,
            mascot_h + 2 * pad * sx,
        ),
        (0, 0, 0, 0),
    )
    px = img.load()

    x, y = pad * sx, pad * sx
    for band, count in groups:
        color = palette.get(band, palette["idle"])
        _blit(px, SPRITE, x, y, sx, sy, color)
        x += mascot_w
        if count > 1:
            x += inner_gap
            for ch in label(count):
                _blit(px, DIGITS.get(ch, DIGITS["+"]), x, y, dpx, dpx, color)
                x += digit_w + sx
            x -= sx
        x += group_gap
    return img


def to_base64(groups, dpi=144, **kw):
    """PNG as base64, tagged 144 dpi.

    SwiftBar hands the PNG to AppKit, which sizes it in *points* from the pHYs
    resolution. Untagged (72 dpi) a @2x strip claims twice the width it needs
    and the whole item gets pushed off a busy menu bar; at 144 dpi it lands at
    half the point width and stays retina-crisp.
    """
    buf = io.BytesIO()
    render(groups, **kw).save(buf, format="PNG", dpi=(dpi, dpi))
    return base64.b64encode(buf.getvalue()).decode()


def parse_group(arg):
    band, _, count = arg.partition(":")
    return band, int(count) if count.isdigit() else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("states", nargs="*", default=[], help="band or band:count")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--appearance", default="dark", choices=sorted(PALETTES))
    ap.add_argument("--out", help="write PNG here instead of printing base64")
    a = ap.parse_args()

    groups = [parse_group(s) for s in a.states]
    img = render(groups, scale=a.scale, appearance=a.appearance)
    if a.out:
        img.save(a.out)
        print(f"{a.out} ({img.width}x{img.height})", file=sys.stderr)
    else:
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        sys.stdout.write(base64.b64encode(buf.getvalue()).decode())


if __name__ == "__main__":
    main()
