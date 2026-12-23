#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""XTest real mouse/keyboard input for X11 (tested on Packet Tracer 9.0.1).

Coordinates come from atspi_probe.py (AT-SPI read-only lookup).  All input
here is delivered as real XTest events, so it works with recording and does
not get stuck on Qt modal dialogs the way AT-SPI do_action() can.

Usage:
  python3 xtest.py move X Y
  python3 xtest.py click X Y [--button 1]
  python3 xtest.py type "Text With UpperCase"
  python3 xtest.py field X Y "value"          # click -> Ctrl+A -> type -> Tab
  python3 xtest.py drag X1 Y1 X2 Y2
  python3 xtest.py focus "Cisco Packet Tracer"
  python3 xtest.py key ENTER|TAB|ESC|BACKSPACE

Importable API:
  from wifi_security.cases.xtest import move, click, type_text, set_field, drag, focus_window
"""

from __future__ import annotations

import argparse
import ctypes
import os
import re
import subprocess
import sys
import time

X11 = ctypes.CDLL("libX11.so.6")
XTST = ctypes.CDLL("libXtst.so.6")

KEYSYM = {
    "ENTER": 0xFF0D,
    "RETURN": 0xFF0D,
    "TAB": 0xFF09,
    "ESC": 0xFF1B,
    "ESCAPE": 0xFF1B,
    "BACKSPACE": 0xFF08,
    "DELETE": 0xFFFF,
    "SPACE": 0x0020,
    "SHIFT": 0xFFE1,
    "CTRL": 0xFFE3,
}

# Shifted punctuation -> unshifted key symbol.
SHIFT_SYMBOLS = {
    "~": "`", "!": "1", "@": "2", "#": "3", "$": "4", "%": "5",
    "^": "6", "&": "7", "*": "8", "(": "9", ")": "0",
    "_": "-", "+": "=", "{": "[", "}": "]", "|": "\\",
    ":": ";", '"': "'", "<": ",", ">": ".", "?": "/",
}

_d = None


def display():
    global _d
    if _d is None:
        name = os.environ.get("DISPLAY", ":0").encode()
        _d = X11.XOpenDisplay(name)
        if not _d:
            raise RuntimeError(f"cannot open X display {name!r}")
    return _d


def _flush():
    X11.XFlush(display())


def move(x: float, y: float, settle: float = 0.0) -> None:
    XTST.XTestFakeMotionEvent(display(), -1, int(x), int(y), 0)
    _flush()
    if settle:
        time.sleep(settle)


def button_event(pressed: bool, button: int = 1) -> None:
    XTST.XTestFakeButtonEvent(display(), button, bool(pressed), 0)
    _flush()


def click(
    x: float | None = None,
    y: float | None = None,
    button: int = 1,
    hold: float = 0.12,
    settle: float = 0.3,
) -> None:
    if x is not None and y is not None:
        move(x, y)
        time.sleep(0.05)
    button_event(True, button)
    time.sleep(hold)
    button_event(False, button)
    time.sleep(settle)


def double_click(x: float, y: float, interval: float = 0.08) -> None:
    """Two clicks inside Qt's double-click interval (default ~400 ms)."""
    move(x, y)
    time.sleep(0.05)
    click(hold=0.05, settle=0.05)
    time.sleep(interval)
    click(hold=0.05, settle=0.3)


def triple_click(x: float, y: float, interval: float = 0.08) -> None:
    move(x, y)
    time.sleep(0.05)
    for i in range(3):
        click(hold=0.05, settle=0.05)
        if i < 2:
            time.sleep(interval)
    time.sleep(0.3)


def _keycode(keysym: int) -> int:
    kc = X11.XKeysymToKeycode(display(), keysym)
    if not kc:
        raise ValueError(f"no keycode for keysym {keysym:#x}")
    return kc


def _send_keysym(keysym: int, shift: bool = False, ctrl: bool = False,
                 hold: float = 0.03, gap: float = 0.03) -> None:
    d = display()
    kc_shift = _keycode(KEYSYM["SHIFT"])
    kc_ctrl = _keycode(KEYSYM["CTRL"])
    kc = _keycode(keysym)
    if ctrl:
        XTST.XTestFakeKeyEvent(d, kc_ctrl, True, 0)
        time.sleep(0.02)
    if shift:
        XTST.XTestFakeKeyEvent(d, kc_shift, True, 0)
        time.sleep(0.02)
    XTST.XTestFakeKeyEvent(d, kc, True, 0)
    time.sleep(hold)
    XTST.XTestFakeKeyEvent(d, kc, False, 0)
    if shift:
        XTST.XTestFakeKeyEvent(d, kc_shift, False, 0)
    if ctrl:
        XTST.XTestFakeKeyEvent(d, kc_ctrl, False, 0)
    _flush()
    time.sleep(gap)


def press_ks(keysym: int, gap: float = 0.1) -> None:
    _send_keysym(keysym, gap=gap)


def key(name: str) -> None:
    name = name.upper()
    if name not in KEYSYM:
        raise ValueError(f"unknown key name: {name}")
    press_ks(KEYSYM[name])


def type_text(text: str, gap: float = 0.025) -> None:
    """Type text with real XTest key events; handles uppercase and symbols."""
    for ch in text:
        if ch in ("\n", "\r"):
            press_ks(KEYSYM["ENTER"])
        elif ch == "\t":
            press_ks(KEYSYM["TAB"])
        elif ch.isupper():
            _send_keysym(ord(ch.lower()), shift=True, gap=gap)
        elif ch in SHIFT_SYMBOLS:
            _send_keysym(ord(SHIFT_SYMBOLS[ch]), shift=True, gap=gap)
        elif ch == " ":
            _send_keysym(0x20, gap=gap)
        else:
            _send_keysym(ord(ch), gap=gap)


# Backwards-compatible alias used by older PT scripts.
type_upper = type_text


def ctrl_key(letter: str, gap: float = 0.2) -> None:
    _send_keysym(ord(letter.lower()), ctrl=True, gap=gap)


def set_field(x: float, y: float, value: str, commit: str = "tab") -> None:
    """Click a field, select all, type value, then commit with Tab/Enter."""
    click(x, y)
    ctrl_key("a")
    type_text(value)
    time.sleep(0.15)
    if commit == "tab":
        key("TAB")
    elif commit == "enter":
        key("ENTER")
    time.sleep(0.3)


def drag(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    steps: int = 25,
    step_delay: float = 0.08,
    hold: float = 0.5,
    release_wait: float = 0.8,
) -> None:
    """Press-hold + stepped motion + release (works for Qt drag sources)."""
    move(x1, y1)
    time.sleep(0.3)
    button_event(True, 1)
    time.sleep(hold)
    for i in range(1, steps + 1):
        move(x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps)
        time.sleep(step_delay)
    time.sleep(0.4)
    button_event(False, 1)
    time.sleep(release_wait)


def focus_window(title_substr: str = "Cisco Packet Tracer") -> int:
    """Focus (and raise) the first X11 window whose title contains substring."""
    out = subprocess.run(
        ["xwininfo", "-root", "-tree"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    xid = 0
    best_area = -1
    for line in out.splitlines():
        if title_substr not in line:
            continue
        m = re.match(r"\s*(0x[0-9a-fA-F]+)", line)
        g = re.search(r"(\d+)x(\d+)\+", line)
        if m and g:
            area = int(g.group(1)) * int(g.group(2))
            if area > best_area:
                best_area = area
                xid = int(m.group(1), 16)
    if not xid:
        raise LookupError(f"window not found: {title_substr!r}")
    d = display()
    X11.XRaiseWindow(d, ctypes.c_ulong(xid))
    X11.XSetInputFocus(d, ctypes.c_ulong(xid), 1, 0)  # RevertToPointerRoot
    _flush()
    time.sleep(0.2)
    return xid


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("move"); a.add_argument("x", type=int); a.add_argument("y", type=int)
    a = sub.add_parser("click"); a.add_argument("x", type=int); a.add_argument("y", type=int); a.add_argument("--button", type=int, default=1)
    a = sub.add_parser("double"); a.add_argument("x", type=int); a.add_argument("y", type=int)
    a = sub.add_parser("type"); a.add_argument("text")
    a = sub.add_parser("field"); a.add_argument("x", type=int); a.add_argument("y", type=int); a.add_argument("value"); a.add_argument("--commit", choices=["tab", "enter", "none"], default="tab")
    a = sub.add_parser("drag"); a.add_argument("x1", type=int); a.add_argument("y1", type=int); a.add_argument("x2", type=int); a.add_argument("y2", type=int)
    a = sub.add_parser("focus"); a.add_argument("title", nargs="?", default="Cisco Packet Tracer")
    a = sub.add_parser("key"); a.add_argument("name")

    args = p.parse_args(argv)
    if args.cmd == "move":
        move(args.x, args.y)
    elif args.cmd == "click":
        click(args.x, args.y, button=args.button)
    elif args.cmd == "double":
        double_click(args.x, args.y)
    elif args.cmd == "type":
        type_text(args.text)
    elif args.cmd == "field":
        set_field(args.x, args.y, args.value, commit=args.commit)
    elif args.cmd == "drag":
        drag(args.x1, args.y1, args.x2, args.y2)
    elif args.cmd == "focus":
        print(f"focused 0x{focus_window(args.title):x}")
    elif args.cmd == "key":
        key(args.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
