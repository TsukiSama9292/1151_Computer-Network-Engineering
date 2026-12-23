#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Real-GUI Packet Tracer 9.0.1 driver built on the local AT-SPI + XTest skill.

AT-SPI is read-only element lookup (atspi_probe.py); every click/drag/key is
sent as a real XTest event (xtest.py). No do_action and no MCP bridge.
"""
from __future__ import annotations

import ctypes
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import time

from wifi_security.paths import (
    GUI_HELPERS_DIR,
    PT_APPIMAGE,
    PT9HOME,
    RECORD_SH,
    TMP_DIR,
    gui_helpers_missing_hint,
)

# GUI 輔助模組延遲到真正需要時才載入（lazy）：讓 --help 與純驗證路徑
# 能在沒有輔助模組的機器上先印出說明；真正啟動 GUI 時才檢查並提示。
SKILL_SCRIPTS = GUI_HELPERS_DIR
_ap = None
_xt = None


def _load_gui_helpers():
    global _ap, _xt
    if _ap is not None and _xt is not None:
        return _ap, _xt
    if str(SKILL_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SKILL_SCRIPTS))
    try:
        import atspi_probe as ap_mod  # noqa: F401
        import xtest as xt_mod  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(gui_helpers_missing_hint()) from exc
    _ap, _xt = ap_mod, xt_mod
    return _ap, _xt


class _LazyModule:
    """將 ap/xt 延遲解析到 _load_gui_helpers()，避免 import 期副作用。"""

    def __init__(self, name: str):
        self._name = name

    def __getattr__(self, item):
        ap_mod, xt_mod = _load_gui_helpers()
        target = ap_mod if self._name == "ap" else xt_mod
        return getattr(target, item)


ap = _LazyModule("ap")
xt = _LazyModule("xt")

TMP_DIR.mkdir(parents=True, exist_ok=True)
DISPLAY = os.environ.get("DISPLAY", ":0")
XAUTHORITY = os.environ.get("XAUTHORITY", str(pathlib.Path.home() / ".Xauthority"))
# subprocess helpers (xwininfo/xdotool in this module and in xtest.py)
# inherit os.environ; agent shells without DISPLAY made every xwininfo
# call return empty, so device-window detection was blind and
# open_device kept double-clicking an already-open window.
os.environ.setdefault("DISPLAY", DISPLAY)
os.environ.setdefault("XAUTHORITY", XAUTHORITY)
PT_LOG = TMP_DIR / "pt9-driver.log"
PIDFILE = TMP_DIR / "pt-record.pid"
os.environ.setdefault("PT_RECORD_PIDFILE", str(PIDFILE))

DEVICE_WINDOW_RECT = (610, 178, 700, 680)
CLOSE_X = (1297, 159)


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sleep(sec: float) -> None:
    time.sleep(sec)


# ---------------------------------------------------------------------------
# process / window lifecycle
# ---------------------------------------------------------------------------

def _pt_pids() -> list[int]:
    out = subprocess.run(["ps", "-eo", "pid,comm"], capture_output=True, text=True).stdout
    pids = []
    for line in out.splitlines()[1:]:
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        pid, comm = parts
        if comm.startswith(("PacketTracer", "packettracer")):
            pids.append(int(pid))
    return pids


def _recorded_ffmpeg_pid() -> int | None:
    """讀錄影 pidfile 指向的 ffmpeg（本專案自己啟動的錄影才終止）。"""
    try:
        pid = int(PIDFILE.read_text().strip())
    except (FileNotFoundError, ValueError):
        return None
    return pid if pid > 0 else None


def kill_pt(wait: bool = True) -> None:
    """只終止本專案啟動的 Packet Tracer 與自己留下的錄影，不全域殺 ffmpeg。"""
    pids = _pt_pids()
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.time() + 4
    while wait and time.time() < deadline and _pt_pids():
        time.sleep(0.2)
    for pid in _pt_pids():
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    rec_pid = _recorded_ffmpeg_pid()
    if rec_pid is not None:
        try:
            os.kill(rec_pid, signal.SIGINT)
        except ProcessLookupError:
            pass
    try:
        PIDFILE.unlink()
    except FileNotFoundError:
        pass
    time.sleep(0.8)


def largest_pt_window() -> int:
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    best, best_area = 0, -1
    for line in out.splitlines():
        if "Cisco Packet Tracer" not in line:
            continue
        m = re.match(r"\s*(0x[0-9a-fA-F]+)", line)
        g = re.search(r"(\d+)x(\d+)\+", line)
        if m and g:
            area = int(g.group(1)) * int(g.group(2))
            if area > best_area:
                best_area = area
                best = int(m.group(1), 16)
    return best


def _window_is_viewable(xid: int) -> bool:
    """True only when the X window is mapped (XSetInputFocus otherwise BadMatch)."""
    out = subprocess.run(["xwininfo", "-id", hex(xid)],
                         capture_output=True, text=True).stdout
    return "Map State: IsViewable" in out


def _maximize_pt() -> None:
    """Best-effort maximize/focus; never hard-fail launch (the title
    match is unreliable, and PT normally starts maximized already)."""
    try:
        # Activate/focus only: PT starts WM-maximized (1920x1008+0+28
        # above the KDE panel) and all canvas coordinates are calibrated
        # to that geometry; forcing 1920x1080 would shift them.
        subprocess.run(
            ["xdotool", "search", "--name", "Cisco Packet Tracer",
             "windowactivate", "--sync"],
            capture_output=True, timeout=10, check=False)
    except Exception:
        pass
    try:
        _safe_focus()
    except Exception:
        pass
    sleep(0.5)


def _click_file_menu() -> None:
    """Click File via its AT-SPI element (fallback: known menu-bar
    position only after maximizing, never a bare corner guess)."""
    _maximize_pt()
    hits = nodes("File", role="menu", contains=False)
    if not hits:
        hits = [n for n in ap.visible_nodes()
                if n["name"] == "File" and n["cy"] < 80 and n["cx"] < 200]
    if hits:
        n = hits[0]
        xt.click(n["cx"], n["cy"], settle=0.4)
        return
    xt.click(28, 38, settle=0.4)


def launch_pt(clean: bool = True, timeout: float = 45.0) -> None:
    if not PT_APPIMAGE.is_file():
        raise RuntimeError(
            f"找不到 Packet Tracer 啟動檔：{PT_APPIMAGE}\n"
            "請確認 PT9HOME/PT_APPIMAGE 環境變數，預設路徑見 README「系統前置需求」。")
    _load_gui_helpers()
    if clean:
        kill_pt()
    PT_LOG.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "DISPLAY": DISPLAY,
        "XAUTHORITY": XAUTHORITY,
        "HOME": str(pathlib.Path.home()),
        "QT_ACCESSIBILITY": "1",
        "PT9HOME": str(PT9HOME),
    })
    logf = open(PT_LOG, "wb")
    subprocess.Popen(
        [str(PT_APPIMAGE)], env=env, stdin=subprocess.DEVNULL,
        stdout=logf, stderr=logf, start_new_session=True,
    )
    deadline = time.time() + timeout
    ready = False
    while time.time() < deadline:
        # AT-SPI search box is the reliable readiness signal; the X
        # window title does not always contain "Cisco Packet Tracer".
        try:
            found = bool(ap.find("Search for device", role="text"))
        except Exception:
            found = False
        if found:
            try:
                _safe_focus()
            except Exception:
                pass
            ready = True
            break
        xid = largest_pt_window()
        if xid and _window_is_viewable(xid):
            ready = True
            break
        time.sleep(0.5)
    if not ready:
        raise RuntimeError("Packet Tracer main window did not become ready")
    _maximize_pt()
    deadline = time.time() + 10
    while time.time() < deadline:
        if ap.find("Search for device", role="text"):
            break
        time.sleep(0.25)
    log("Packet Tracer ready (blank canvas)")


def _safe_focus() -> None:
    try:
        xt.focus_window()
    except Exception:
        pass


def ensure_blank_via_file_new(click_menu: bool = True) -> None:
    """Use File -> New on the live GUI (show blank canvas on camera)."""
    _safe_focus()
    _click_file_menu()
    item = one("New", role="menu item", timeout=3)
    xt.click(item["cx"], item["cy"])
    sleep(1.5)
    # A fresh PT instance has nothing to save; if a save prompt ever appears,
    # choose Don't Save if present.
    for label in ("Don't Save", "Discard", "No"):
        hits = ap.find(label, role="push button")
        if hits:
            xt.click(hits[0]["cx"], hits[0]["cy"])
            sleep(1.0)
            break


# ---------------------------------------------------------------------------
# AT-SPI lookup helpers
# ---------------------------------------------------------------------------

def nodes(name: str | None = None, role: str | None = None,
          contains: bool = False, visible_only: bool = True) -> list[dict]:
    out = []
    for n in ap.visible_nodes(include_all=not visible_only):
        if role is not None and n["role"].lower() != role.lower():
            continue
        if name is not None:
            if contains:
                if name.lower() not in n["name"].lower():
                    continue
            elif n["name"] != name:
                continue
        out.append(n)
    return out


def one(name: str, role: str | None = None, contains: bool = False,
        timeout: float = 12.0) -> dict:
    deadline = time.time() + timeout
    last = []
    while time.time() < deadline:
        last = nodes(name, role=role, contains=contains)
        if last:
            # prefer topmost/most recently shown coordinate-bearing node
            return last[0]
        time.sleep(0.2)
    raise LookupError(f"element not found: {name!r} role={role!r} (matches={len(last)})")


def wait_gone(name: str, role: str | None = None, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not nodes(name, role=role):
            return True
        time.sleep(0.2)
    return False


def click_node(name: str, role: str | None = None, contains: bool = False,
               timeout: float = 12.0, settle: float = 0.5) -> dict:
    raise_device_window()
    n = one(name, role=role, contains=contains, timeout=timeout)
    xt.click(n["cx"], n["cy"])
    sleep(settle)
    return n


def click_button(name: str, timeout: float = 12.0, settle: float = 0.6) -> dict:
    return click_node(name, role="push button", timeout=timeout, settle=settle)


def click_radio(name: str, timeout: float = 12.0, settle: float = 0.4) -> dict:
    return click_node(name, role="radio button", timeout=timeout, settle=settle)


def click_checkbox(name: str, timeout: float = 12.0, settle: float = 0.6) -> dict:
    return click_node(name, role="check box", timeout=timeout, settle=settle)


def set_text(name: str, value: str, timeout: float = 12.0, commit: str = "tab") -> None:
    raise_device_window()
    n = one(name, role="text", timeout=timeout)
    xt.set_field(n["cx"], n["cy"], value, commit=commit)
    sleep(0.35)


def set_raw(x: float, y: float, value: str, commit: str = "tab") -> None:
    raise_device_window()
    xt.set_field(x, y, value, commit=commit)
    sleep(0.25)


def screenshot(path: str | pathlib.Path) -> pathlib.Path:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["import", "-window", "root", str(p)], check=True,
                   env={**os.environ, "DISPLAY": DISPLAY})
    return p


def debug_shot(tag: str) -> None:
    dbg = os.environ.get("PT_DEBUG_DIR")
    if dbg:
        screenshot(pathlib.Path(dbg) / f"{tag}.png")


# ---------------------------------------------------------------------------
# palette / canvas
# ---------------------------------------------------------------------------

def select_palette_top(name: str) -> dict:
    _safe_focus()
    n = one(name, role="check box", timeout=10)
    xt.click(n["cx"], n["cy"])
    sleep(0.5)
    return n


def add_device(model: str, x: float, y: float, category: str = "Network Devices",
               subcategory: str | None = None, drag_steps: int = 22,
               drag_delay: float = 0.05) -> None:
    select_palette_top(category)
    if subcategory:
        n = one(subcategory, role="check box", timeout=8)
        xt.click(n["cx"], n["cy"])
        sleep(0.5)
    n = one(model, role="check box", timeout=8)
    log(f"drag {model} from palette ({n['cx']},{n['cy']}) -> ({x},{y})")
    xt.drag(n["cx"], n["cy"], x, y, steps=drag_steps, step_delay=drag_delay,
            hold=0.45, release_wait=0.8)
    xt.move(x + 180, y + 70)
    sleep(0.3)


def device_window_xwin() -> tuple[int, str, tuple[int, int, int, int] | None]:
    """Return (xid, title, (x,y,w,h)) of the visible device X window."""
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if '"PacketTracer" "PacketTracer"' not in line:
            continue
        # client line: 0x... "Wireless Router0": ("PacketTracer" "PacketTracer") 1675x680+0+0 +123+178
        m = re.match(
            r'\s*(0x[0-9a-fA-F]+)\s+"([^"]+)":\s+\("PacketTracer" "PacketTracer"\)\s+'
            r'(\d+)x(\d+)\+\d+\+\d+\s+\+(-?\d+)\+(-?\d+)',
            line,
        )
        if not m:
            continue
        xid = int(m.group(1), 16)
        title = m.group(2)
        w, h, x, y = int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6))
        if title.startswith("Cisco Packet Tracer"):
            continue
        if title.startswith("PDU Information"):
            continue
        if w >= 500 and h >= 400:
            return xid, title, (x, y, w, h)
    return 0, "", None


def close_stray_pdu_windows() -> None:
    """Close any 'PDU Information at Device:' popups that overlap the laptop."""
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if '"PDU Information' not in line or '"PacketTracer"' not in line:
            continue
        m = re.search(r"(\d+)x(\d+)\+\d+\+\d+\s+\+(-?\d+)\+(-?\d+)", line)
        if not m:
            continue
        w, h, x, y = map(int, m.groups())
        hits = [n for n in nodes("Close", role="push button")
                if x <= n["cx"] <= x + w and y <= n["cy"] <= y + h]
        if hits:
            xt.click(hits[0]["cx"], hits[0]["cy"], settle=0.5)
            sleep(0.3)


def close_palette_dialog() -> bool:
    """Close the floating drawing Palette Dialog if it was opened by accident."""
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if '"Palette Dialog"' not in line:
            continue
        m = re.search(r"(\d+)x(\d+)\+\d+\+\d+\s+\+(-?\d+)\+(-?\d+)", line)
        if not m:
            continue
        w, _h, x, y = map(int, m.groups())
        # KDE title-bar close button sits above the client rectangle.
        xt.click(x + w - 9, y - 14, settle=0.5)
        sleep(0.3)
        return True
    return False


def ensure_device_window_geometry() -> bool:
    """Keep the device window in the standard 700x680 rect at (610,178).

    PT may open certain devices (e.g. the home router web GUI) with a wider
    shared window that covers the topology on the left; restoring the
    measured 700x680 geometry keeps the topology visible beside it and
    matches the layout used by the raw-coordinate service panels.
    """
    xid, _title, rect = device_window_xwin()
    if not xid or rect is None:
        return False
    if rect != DEVICE_WINDOW_RECT:
        dpy = xt.display()
        xt.X11.XMoveResizeWindow(dpy, ctypes.c_ulong(xid), *DEVICE_WINDOW_RECT)
        xt._flush()
        time.sleep(0.3)
    return True


def raise_device_window() -> bool:
    xid, _title, _rect = device_window_xwin()
    if not xid:
        return False
    ensure_device_window_geometry()
    d = xt.display()
    xt.X11.XRaiseWindow(d, ctypes.c_ulong(xid))
    xt.X11.XSetInputFocus(d, ctypes.c_ulong(xid), 1, 0)
    xt._flush()
    time.sleep(0.15)
    return True


def device_window_open() -> bool:
    xid, _, _ = device_window_xwin()
    return bool(xid)


def device_window_name() -> str:
    _xid, title, _ = device_window_xwin()
    return title


def open_device(cx: float, cy: float, timeout: float = 6.0) -> None:
    """Double-click a canvas device and VERIFY its window opened.

    Two separate clicks (hold 0.10s, 0.16s apart — the rhythm proven in
    Tickets 07-09), then poll device_window_xwin() every 0.2s up to
    `timeout`. If still closed: screenshot to artifacts/.tmp/open-fail.png,
    log, clear stray windows, try next offset. Never re-click blindly:
    a second double-click on an icon whose window is already open
    toggles it closed (the stall the user observed).
    """
    close_palette_dialog()
    close_stray_pdu_windows()
    xid, _, _ = device_window_xwin()
    if xid:
        raise_device_window()
        return
    for attempt, (dx, dy) in enumerate(
            ((0, 0), (-9, 7), (9, 7), (-9, -7), (0, 12))):
        xid, _, _ = device_window_xwin()
        if xid:
            raise_device_window()
            return
        close_palette_dialog()
        close_stray_pdu_windows()
        _safe_focus()
        xt.move(cx + dx, cy + dy)
        sleep(0.3)
        xt.click(cx + dx, cy + dy, hold=0.10, settle=0.16)
        xt.click(cx + dx, cy + dy, hold=0.10, settle=0.8)
        deadline = time.time() + timeout
        while time.time() < deadline:
            xid, _, _ = device_window_xwin()
            if xid:
                raise_device_window()
                sleep(0.4)
                log(f"device window open: {device_window_name()!r} "
                    f"attempt {attempt} at ({cx},{cy})")
                return
            time.sleep(0.2)
        shot = TMP_DIR / "open-fail.png"
        try:
            screenshot(shot)
        except Exception:
            pass
        log(f"open_device attempt {attempt} failed at ({cx},{cy}) "
            f"offset=({dx},{dy}); shot={shot}")
        close_stray_pdu_windows()
        close_palette_dialog()
    raise RuntimeError(f"device window did not open at ({cx},{cy}) "
                       f"(see artifacts/.tmp/open-fail.png)")


def dismiss_error_dialog() -> bool:
    """Dismiss a PT modal 'Error' dialog (e.g. invalid subnet) if present.

    Without this, the modal blocks the parent device window and
    close_device() hangs on its title-bar close button.
    """
    out = subprocess.run(["xwininfo", "-root", "-tree"],
                         capture_output=True, text=True).stdout
    rect = None
    for line in out.splitlines():
        if '"Error":' in line and '"PacketTracer"' in line:
            m = re.search(r"(\d+)x(\d+)\+\d+\+\d+\s+\+(-?\d+)\+(-?\d+)", line)
            if m:
                rect = tuple(map(int, m.groups()))
            break
    if rect is None:
        return False
    hits = nodes("OK", role="push button")
    if hits:
        n = min(hits, key=lambda h: abs(h["cx"] - (rect[0] + rect[2] // 2)))
        xt.click(n["cx"], n["cy"], settle=0.5)
    else:
        w, h, x, y = rect
        xt.click(x + w - 52, y + h - 24, settle=0.5)
    sleep(0.4)
    log("dismissed PT Error dialog")
    return True


def close_device(timeout: float = 6.0) -> None:
    dismiss_error_dialog()
    xid, _title, rect = device_window_xwin()
    if not xid or rect is None:
        return
    x, y, w, h = rect
    raise_device_window()
    close_xy = (x + w - 13, y - 19)
    xt.click(*close_xy, settle=0.6)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not device_window_open():
            sleep(0.3)
            return
        time.sleep(0.2)
    # Fallback retry slightly inside the title bar close button
    xt.click(x + w - 16, y - 16, settle=0.6)
    sleep(0.4)
    if device_window_open():
        raise RuntimeError("device window did not close")


def select_tab(name: str, settle: float = 0.6) -> None:
    raise_device_window()
    tabs = [cand for cand in nodes(name, role="page tab") if cand["y"] < 240]
    if not tabs:
        raise LookupError(f"device tab not found: {name!r}")
    n = tabs[0]
    xt.click(n["cx"], n["cy"])
    sleep(settle)
    raise_device_window()


def ctrl_a_type(value: str, commit: str = "tab") -> None:
    xt.ctrl_key("a")
    xt.type_text(value)
    sleep(0.12)
    if commit == "tab":
        xt.key("TAB")
    elif commit == "enter":
        xt.key("ENTER")
    sleep(0.25)


# ---------------------------------------------------------------------------
# device configuration helpers
# ---------------------------------------------------------------------------

def rename_device_config(name: str) -> None:
    select_tab("Config")
    set_text("Display Name", name, commit="tab")
    # commit by clicking neutral whitespace in the form
    xt.click(980, 780)
    sleep(0.3)


def configure_ap_open(model: str, name: str, ssid: str) -> None:
    """AP with Authentication Disabled and no encryption."""
    rename_device_config(name)
    click_checkbox("Port 1")
    set_text("SSID", ssid, commit="tab")
    click_radio("Disabled")
    click_radio("Disabled") if False else None
    # Click neutral area to commit
    xt.click(900, 600)
    sleep(0.35)


def configure_server_static(name: str, ip: str, mask: str, gateway: str) -> None:
    rename_device_config(name)
    click_radio("Ipv4 Static")
    set_text("Default Gateway", gateway, commit="tab")
    click_checkbox("FastEthernet0")
    click_radio("Static")
    set_text("IP Address", ip, commit="tab")
    set_text("Subnet Mask", mask, commit="tab")
    xt.click(900, 600)
    sleep(0.35)


# DHCP panel raw coordinates inside the 700x680 server device window
# (Services > DHCP) at the PT 9.0.1 1920x1080 layout.
# Measured live on the 700x680 Services>DHCP panel (2026-12-21); the
# previous values sat 15-28px below every field/button (same drift
# family as the WLC Management panel), so no pool edit ever landed.
DHCP_POOL_NAME = (1146, 303)
DHCP_GATEWAY = (1146, 328)
DHCP_DNS = (1146, 355)
DHCP_START = [(900, 384), (1012, 384), (1118, 384), (1222, 384)]
DHCP_MASK = [(900, 411), (1012, 411), (1118, 411), (1222, 411)]
DHCP_MAX = (1146, 438)
DHCP_ADD = (850, 523)
DHCP_SAVE = (1022, 523)
DHCP_REMOVE = (1187, 523)
DHCP_ON = (1075, 272)
DHCP_FIRST_ROW = (800, 599)


def configure_server_dhcp(name: str, pool_name: str, gateway: str, dns: str,
                         start_ip: str, mask: str, max_users: int,
                         edit_existing_row: bool = True) -> None:
    """Open Services > DHCP and set the single server pool via Save (update row)."""
    select_tab("Services")
    click_checkbox("DHCP")
    sleep(0.4)
    # Ensure DHCP service is ON (radio button top-right of panel).
    try:
        on_hits = [n for n in nodes("On", role="radio button") if n["y"] < 330]
        if on_hits:
            xt.click(on_hits[0]["cx"], on_hits[0]["cy"])
            sleep(0.3)
    except Exception:
        pass
    if edit_existing_row:
        # Select the first (default serverPool) table row, then edit its fields
        # and Save to update that row instead of adding a duplicate pool.
        xt.click(*DHCP_FIRST_ROW)
        sleep(0.5)
    set_raw(*DHCP_POOL_NAME, pool_name)
    set_raw(*DHCP_GATEWAY, gateway)
    set_raw(*DHCP_DNS, dns)
    for (x, y), val in zip(DHCP_START, start_ip.split(".")):
        set_raw(x, y, val)
    for (x, y), val in zip(DHCP_MASK, mask.split(".")):
        set_raw(x, y, val)
    set_raw(*DHCP_MAX, str(max_users))
    # Save updates selected pool row; only Add for a new pool.
    xt.click(*DHCP_SAVE)
    sleep(0.8)
    xt.move(1400, 500)
    sleep(0.3)


def laptop_swap_wireless(name: str) -> None:
    """Physical tab: power off, remove wired module, install WPC300N, power on."""
    select_tab("Physical")
    # power off (dynamic element coords, works in either window layout)
    pwr = one("Power switch.", role="panel", timeout=6)
    xt.click(pwr["cx"], pwr["cy"], settle=0.6)
    mods = [n for n in nodes("Module ", role="panel", contains=True)
            if n["name"] != "Module bay."]
    if not any("WPC300N" in m["name"] for m in mods):
        # remove existing wired module (drag it out to the left of the laptop)
        for m in mods:
            xt.drag(m["cx"], m["cy"], 710, 450, steps=18, step_delay=0.05,
                    hold=0.35, release_wait=0.7)
            sleep(0.4)
        # select WPC300N list item then drag it into an empty module bay
        btn = one("WPC300N", role="push button", timeout=6)
        xt.click(btn["cx"], btn["cy"], settle=0.5)
        bays = [n for n in nodes("Module bay.", role="panel", contains=True)]
        if not bays:
            raise RuntimeError("no empty laptop module bay found")
        bay = sorted(bays, key=lambda n: (n["x"], n["y"]))[0]
        xt.drag(btn["cx"], btn["cy"], bay["cx"], bay["cy"],
                steps=30, step_delay=0.06, hold=0.5, release_wait=0.8)
        sleep(0.5)
    mods = [n for n in nodes("Module ", role="panel", contains=True)]
    if not any("WPC300N" in m["name"] for m in mods):
        raise RuntimeError(f"WPC300N module not installed; panels={[m['name'] for m in mods]}")
    # power back on
    pwr = one("Power switch.", role="panel", timeout=6)
    xt.click(pwr["cx"], pwr["cy"], settle=0.7)
    rename_device_config(name)


def configure_laptop_wireless(name: str, ssid: str, security: str = "open",
                              passphrase: str | None = None,
                              eap_user: str | None = None,
                              eap_password: str | None = None) -> None:
    """Config > Wireless0 profile. security: open | psk | eap."""
    rename_device_config(name)
    click_checkbox("Wireless0")
    set_text("SSID", ssid, commit="tab")
    if security == "open":
        click_radio("Disabled")
    elif security == "psk":
        click_radio("WPA2-PSK")
        set_text("PSK Pass Phrase", passphrase or "", commit="tab")
        # encryption type should be AES; select via combo if needed
        choose_combo("AES")
    elif security == "eap":
        click_radio("WPA2")
        # PT 9.0.1 exposes the WPA2-Enterprise credential fields to AT-SPI as
        # "WPA Username" / "WPA Password" while the visible labels are
        # User ID / Password.
        if eap_user is not None:
            set_text("WPA Username", eap_user, commit="tab")
        if eap_password is not None:
            set_text("WPA Password", eap_password, commit="tab")
        choose_combo("AES")
    # DHCP radio at bottom of Wireless0 interface panel
    try:
        click_radio("DHCP")
    except LookupError:
        pass
    xt.click(900, 620)
    sleep(0.35)


def choose_combo(label: str, timeout: float = 3.0) -> None:
    """Pick an option from the last visible combo box (optionally matching current text)."""
    # Find combo whose visible name != label; click it and choose list/menu item.
    combos = [n for n in ap.visible_nodes() if n["role"] == "combo box"
              and n["showing"] and n["x"] >= 800 and n["y"] < 700]
    if not combos:
        return
    # prefer encryption combo (lowest y among combos below auth section)
    combo = sorted(combos, key=lambda n: n["y"])[-1]
    if combo["name"] == label:
        return
    xt.click(combo["cx"], combo["cy"])
    sleep(0.4)
    opts = nodes(label, role="list item") + nodes(label, role="menu item")
    if not opts:
        # fallback: type first letter/keyboard choose
        xt.key("ESC")
        return
    xt.click(opts[0]["cx"], opts[0]["cy"])
    sleep(0.4)


def connect_auto(src: tuple[float, float], src_port: tuple[float, float],
                 dst: tuple[float, float]) -> None:
    _safe_focus()
    select_palette_top("Connections")
    n = one("Automatically Choose Connection Type", role="check box", timeout=8)
    xt.click(n["cx"], n["cy"], settle=0.5)
    xt.click(src[0], src[1], settle=0.6)
    xt.click(src_port[0], src_port[1], settle=0.5)
    xt.click(dst[0], dst[1], settle=0.8)
    xt.move(dst[0] + 80, dst[1] + 90)
    sleep(0.4)
    # Leave connection mode with the pointer tool so later double-clicks open
    # device windows instead of starting another connection.
    select_mode("Select")


def _pt_popup_rect(timeout: float = 1.5) -> tuple[int, int, int, int] | None:
    """Return (x, y, w, h) of the small PT port-choice popup window."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        out = subprocess.run(["xwininfo", "-root", "-tree"],
                             capture_output=True, text=True).stdout
        best = None
        for line in out.splitlines():
            if '"Cisco Packet Tracer": ("PacketTracer" "PacketTracer")' not in line:
                continue
            m = re.search(r"(\d+)x(\d+)\+\d+\+\d+\s+\+(\d+)\+(\d+)", line)
            if not m:
                continue
            w, h, x, y = map(int, m.groups())
            if 80 <= w <= 400 and 20 <= h <= 240:
                # prefer the topmost/smallest popup matching a port menu
                if best is None or (w < best[2] and 20 <= h <= 220):
                    best = (x, y, w, h)
        if best is not None:
            return best
        time.sleep(0.1)
    return None


def connect_router_lan_to_server(src: tuple[float, float],
                                 dst: tuple[float, float]) -> None:
    """Copper Straight-Through: explicitly pick HomeRouter GigabitEthernet 1.

    Automatic cable selection links the router's occupied/default Internet
    port instead of a LAN port.  Clicking the router with Copper
    Straight-Through opens a 5-row port menu (Internet, GigabitEthernet 1-4)
    on a fresh router, or 4 rows (GigabitEthernet 1-4) if Internet is already
    occupied; select the GigabitEthernet 1 row by coordinates.
    """
    _safe_focus()
    select_mode("Select")
    select_palette_top("Connections")
    n = one("Copper Straight-Through", role="check box", timeout=8)
    xt.click(n["cx"], n["cy"], settle=0.5)
    xt.click(src[0], src[1], settle=0.9)
    rect = _pt_popup_rect(timeout=2.0)
    if rect is None:
        raise RuntimeError("router port popup did not appear")
    x, y, w, h = rect
    rows = max(1, round(h / 20))  # popup rows are 20px (see _switch_menu_rect)
    idx = rows - 4  # 5 rows: Internet first => GigE1 at index 1; 4 => index 0
    if idx < 0 or idx >= rows:
        raise RuntimeError(f"unexpected router port popup rows={rows} rect={rect}")
    row_h = h / rows
    cx = x + min(w - 25, 62)
    cy = y + row_h * (idx + 0.5)
    log(f"port popup rect={rect} rows={rows} choosing GigabitEthernet 1 at ({cx:.0f},{cy:.0f})")
    xt.click(cx, cy, settle=0.45)
    xt.click(dst[0], dst[1], settle=0.9)
    # The Server exposes a one-row port popup (FastEthernet0); choose it.
    dst_rect = _pt_popup_rect(timeout=1.5)
    if dst_rect is not None:
        dx, dy, dw, dh = dst_rect
        log(f"destination port popup rect={dst_rect} click center")
        xt.click(dx + dw / 2, dy + dh / 2, settle=0.8)
    xt.move(dst[0] + 100, dst[1] + 100)
    sleep(0.6)
    select_mode("Select")


def wheel_scroll(x: float, y: float, clicks: int = 3, down: bool = True) -> None:
    """Send real X11 wheel events (button 4 up, button 5 down) at (x, y)."""
    xt.move(x, y)
    sleep(0.12)
    button = 5 if down else 4
    for _ in range(clicks):
        xt.button_event(True, button)
        sleep(0.04)
        xt.button_event(False, button)
        sleep(0.10)


def configure_home_router(name: str, ssid: str, passphrase: str,
                          lan_ip: str = "192.168.10.1",
                          max_users: int = 11) -> None:
    """HomeRouter-PT-AC: rename, LAN IP, 2.4G WPA2-PSK/AES, DHCP max users.

    Router Config tab exposes editable LAN IPv4 and Wireless 2.4G panels.
    DHCP pool start/network follow the LAN IP automatically; Maximum number
    of Users lives in the GUI tab's WRT300N Setup page and is committed with
    Save Settings.
    """
    select_tab("Config")
    set_text("Display Name", name, commit="tab")
    xt.click(1071, 780)
    sleep(0.3)
    click_checkbox("LAN", settle=0.9)
    ip_field = one("IP Address", role="text", timeout=8)
    set_raw(ip_field["cx"], ip_field["cy"], lan_ip)
    xt.click(1071, 780)
    sleep(0.5)
    click_checkbox("Wireless 2.4G", settle=0.9)
    set_text("SSID", ssid, commit="tab")
    click_radio("WPA2-PSK", settle=0.5)
    set_text("PSK Pass Phrase", passphrase, commit="tab")
    # Encryption type defaults to AES after choosing WPA2-PSK; select it
    # explicitly so the recording shows the choice.
    combos = [n for n in ap.visible_nodes()
              if n["role"] == "combo box" and n["x"] >= 600 and "GHz" not in n["name"]]
    if combos:
        combo = sorted(combos, key=lambda n: n["y"])[-1]
        xt.click(combo["cx"], combo["cy"], settle=0.5)
        opts = [n for n in nodes("AES", role="list item") if n["x"] >= 600]
        if opts:
            xt.click(opts[0]["cx"], opts[0]["cy"], settle=0.4)
        else:
            xt.key("ESC")
    xt.click(1071, 660)
    sleep(0.5)
    # GUI tab -> focus web view, wheel-scroll until the target field is in
    # the visible viewport, type max users, then scroll to Save Settings.
    select_tab("GUI")
    sleep(2.0)
    xid, _title, rect = device_window_xwin()
    if rect is None:
        raise RuntimeError("HomeRouter device window missing on GUI tab")
    wx, wy, ww, wh = rect
    view_top = wy + 55
    view_bottom = wy + wh - 58
    # Click inside the page header so QtWebEngine receives wheel events.
    xt.click(wx + min(460, ww // 2), wy + 112, settle=0.4)
    scroll_x = wx + min(max(180, ww // 2), ww - 120)
    scroll_y = wy + min(max(200, wh // 2), wh - 150)

    def in_view(n: dict) -> bool:
        return view_top + 8 <= n["cy"] <= view_bottom - 8

    def find_field() -> dict | None:
        labels = nodes("Maximum number of Users:", role="label")
        if not labels:
            return None
        label = labels[0]
        for n in ap.visible_nodes():
            if n["role"] != "text":
                continue
            if abs((n["y"] + n["h"] / 2) - (label["y"] + label["h"] / 2)) <= 12 \
                    and label["x"] + label["w"] - 4 <= n["x"] <= label["x"] + label["w"] + 90:
                return n
        return None

    field = None
    for _ in range(20):
        cand = find_field()
        if cand is not None and in_view(cand):
            field = cand
            break
        wheel_scroll(scroll_x, scroll_y, clicks=1, down=True)
        sleep(0.35)
    if field is None:
        raise RuntimeError("Maximum number of Users input not visible after scrolling")
    xt.click(field["cx"], field["cy"], settle=0.25)
    xt.ctrl_key("a")
    xt.type_text(str(max_users))
    xt.key("TAB")
    sleep(0.5)
    save_btn = None
    for _ in range(20):
        hits = nodes("Save Settings", role="push button")
        if hits and in_view(hits[0]):
            save_btn = hits[0]
            break
        wheel_scroll(scroll_x, scroll_y, clicks=1, down=True)
        sleep(0.35)
    if save_btn is None:
        raise RuntimeError("Save Settings button not visible after scrolling")
    xt.click(save_btn["cx"], save_btn["cy"], settle=1.0)
    # Some firmware builds show a confirmation page/alert; dismiss if present.
    sleep(1.0)
    for label in ("OK", "Continue"):
        hits = nodes(label, role="push button")
        if hits:
            xt.click(hits[0]["cx"], hits[0]["cy"])
            sleep(0.6)
    xt.click(wx + ww - 160, wy + wh - 100)
    sleep(0.4)


def select_mode(mode: str = "Select") -> None:
    try:
        hits = [n for n in nodes(role="check box")
                if (n["name"] or "").split(" (")[0] == mode]
        if hits:
            xt.click(hits[0]["cx"], hits[0]["cy"], settle=0.2)
    except LookupError:
        pass


# ---------------------------------------------------------------------------
# Simulation mode controls (ICMP packets visible on canvas)
# ---------------------------------------------------------------------------

def simulation_active() -> bool:
    return any((n["name"] or "").startswith("Captured to:")
               for n in nodes(role="label"))


def _sim_filters_label() -> str:
    for n in nodes(role="label"):
        nm = n["name"] or ""
        if nm.startswith("ACL Filter,"):
            return nm
    return ""


def disable_simulation_stp_filter() -> None:
    """Disable periodic control/background-protocol event filters.

    In Simulation mode the HomeRouter emits STP BPDUs every ~2 s, DTP frames
    every 30 s, and IPv6 router advertisements / NDP chatter continuously.
    Left enabled, those rows fill the Event List forever and the simulation
    queue never drains, so association/DHCP and ping playback would overlap
    endless background events or hit the buffer-full dialog.
    """
    periodic_by_tab = {
        "IPv6": ("DHCPv6", "ICMPv6", "NDP"),
        "Misc": ("CDP", "DTP", "LACP", "LLDP", "PAgP", "STP", "VTP"),
    }
    all_periodic = tuple(p for protos in periodic_by_tab.values() for p in protos)

    def enabled_protocols(label: str) -> list[str]:
        items = {x.strip() for x in label.split(",")}
        return [p for p in all_periodic if p in items]

    _safe_focus()
    for attempt in range(2):
        before = _sim_filters_label()
        if not before:
            raise RuntimeError("Simulation Event List Filters label not found")
        pending = enabled_protocols(before)
        if not pending:
            if attempt == 0:
                log("periodic background-protocol event filters already disabled")
            else:
                log(f"disabled simulation event filters: {all_periodic}")
            return
        btn = one("Edit Filters", role="push button", timeout=5)
        xt.click(btn["cx"], btn["cy"], settle=0.8)
        for tab_name, protos in periodic_by_tab.items():
            pending_here = [p for p in protos if p in pending]
            if not pending_here:
                continue
            tab = one(tab_name, role="page tab", timeout=5)
            xt.click(tab["cx"], tab["cy"], settle=0.8)
            sleep(0.5)
            for proto in pending_here:
                hits = [n for n in nodes(proto, role="table cell",
                                         visible_only=False) if n["showing"]]
                if not hits:
                    continue
                cell = hits[0]
                xt.click(cell["x"] + 9, cell["cy"], settle=0.5)
        xt.click(1090, 227, settle=1.0)
        after = _sim_filters_label()
        if after and not enabled_protocols(after):
            log(f"disabled simulation event filters: {pending}")
            return
    raise RuntimeError(
        f"periodic event filters still enabled: {enabled_protocols(_sim_filters_label())}")

def enable_simulation_mode() -> None:
    """Switch PT to Simulation mode (opens the Simulation Panel)."""
    if simulation_active():
        return
    _safe_focus()
    click_checkbox("Simulation Mode", settle=1.2)
    deadline = time.time() + 8
    while time.time() < deadline:
        if simulation_active():
            sleep(0.6)
            return
        time.sleep(0.2)
    raise RuntimeError("Simulation mode did not activate")


def enable_realtime_mode() -> None:
    if not simulation_active():
        return
    _safe_focus()
    click_checkbox("Realtime Mode", settle=1.2)
    deadline = time.time() + 8
    while time.time() < deadline:
        if not simulation_active():
            sleep(0.4)
            return
        time.sleep(0.2)
    raise RuntimeError("Realtime mode did not activate")


def sim_captured_seconds() -> float | None:
    """Read the 'Captured to: X s' label (retry transient empty repaints)."""
    for _ in range(4):
        for n in nodes(role="label"):
            nm = n["name"] or ""
            if nm.startswith("Captured to:"):
                m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*s", nm)
                if m:
                    return float(m.group(1))
        time.sleep(0.05)
    return None


def sim_event_cells() -> int:
    return len([n for n in nodes(role="table cell") if n["x"] > 1550])


def sim_visible_rows() -> list[tuple[str, str]]:
    """Return currently visible Event List rows as (time, last_device)."""
    cells = [n for n in nodes(role="table cell") if n["x"] > 1550]
    times = sorted([n for n in cells if n["x"] < 1700 and n["name"] != "Visible"],
                   key=lambda n: n["y"])
    devs = sorted([n for n in cells if n["x"] >= 1700], key=lambda n: n["y"])
    rows = []
    for t in times:
        match = None
        for dv in devs:
            if abs(dv["y"] - t["y"]) <= 4:
                match = dv["name"]
                break
        rows.append((t["name"], match or "?"))
    return rows


def _checkbox_checked(target_name: str, role: str = "check box") -> bool:
    """Read-only AT-SPI state query for a named check box."""
    from gi.repository import Atspi  # local import; read-only state query
    app = ap.get_app()
    stack = [app]
    while stack:
        node = stack.pop()
        try:
            nrole = node.get_role_name() or ""
            nname = node.get_name() or ""
        except Exception:  # noqa: BLE001
            continue
        if nrole == role and nname == target_name:
            try:
                state_set = node.get_state_set()
                if state_set.contains(Atspi.StateType.SHOWING):
                    return bool(state_set.contains(Atspi.StateType.CHECKED)
                                or state_set.contains(Atspi.StateType.PRESSED))
            except Exception:  # noqa: BLE001
                pass
        try:
            count = node.get_child_count()
        except Exception:  # noqa: BLE001
            count = 0
        for idx in range(count):
            try:
                child = node.get_child_at_index(idx)
            except Exception:  # noqa: BLE001
                child = None
            if child is not None:
                stack.append(child)
    return False


def sim_is_playing() -> bool:
    return _checkbox_checked("Auto Capture / Play")


def sim_play() -> None:
    """Press Auto Capture / Play (right Simulation Panel or bottom bar)."""
    hits = [n for n in nodes("Auto Capture / Play", role="check box")
            if n["x"] > 1500]
    if not hits:
        hits = [n for n in nodes("Play", role="check box")]
    if not hits:
        raise LookupError("Simulation Play control not found")
    xt.click(hits[0]["cx"], hits[0]["cy"], settle=0.2)


def sim_pause() -> None:
    """Pause Simulation playback if it is currently playing."""
    if not sim_is_playing():
        return
    hits = [n for n in nodes("Auto Capture / Play", role="check box")
            if n["x"] > 1500]
    if hits:
        xt.click(hits[0]["cx"], hits[0]["cy"], settle=0.3)


def _advance_row_total(prev: list[tuple[str, str]], rows: list[tuple[str, str]],
                       total: int) -> int:
    """Count event rows appended to the scrolling Event List table."""
    max_k = min(len(prev), len(rows))
    overlap = 0
    for k in range(max_k, 0, -1):
        if prev[-k:] == rows[:k]:
            overlap = k
            break
    return total + (len(rows) - overlap)


def get_play_speed() -> float | None:
    """Read-only query of the Simulation 'Play speed slider' value (0-100)."""
    from gi.repository import Atspi  # read-only value query
    app = ap.get_app()
    stack = [app]
    while stack:
        node = stack.pop()
        try:
            nrole = node.get_role_name() or ""
            nname = node.get_name() or ""
        except Exception:  # noqa: BLE001
            continue
        if nrole == "slider" and "speed" in nname.lower():
            try:
                v = node.get_value_iface()
                if v is not None:
                    return float(v.get_current_value())
            except Exception:  # noqa: BLE001
                pass
        try:
            count = node.get_child_count()
        except Exception:  # noqa: BLE001
            count = 0
        for idx in range(count):
            try:
                child = node.get_child_at_index(idx)
            except Exception:  # noqa: BLE001
                child = None
            if child is not None:
                stack.append(child)
    return None


def set_play_speed(target: float) -> float:
    """Set the Simulation play speed slider (0-100) with a real XTest click.

    Uses the live AT-SPI slider geometry (the panel's y position varies with
    window state) and verifies the setting via a read-only value query.
    """
    target = max(0.0, min(100.0, float(target)))

    def slider_node() -> dict:
        hits = [n for n in nodes(role="slider")
                if "speed" in (n["name"] or "").lower()]
        if not hits:
            raise RuntimeError("Play speed slider not found")
        return hits[0]

    def x_for(s: dict, v: float) -> float:
        # Qt handle is ~18 px wide: usable track = w - 18, inset 9 px.
        return s["x"] + 9.0 + (s["w"] - 18.0) * v / 100.0

    cur = get_play_speed()
    if cur is None:
        raise RuntimeError("Play speed slider value unavailable")
    for _ in range(5):
        if abs(cur - target) <= 1.5:
            return cur
        s = slider_node()
        x1 = x_for(s, target)
        y = s["y"] + s["h"] / 2.0
        # Click directly on the target position on the track; drag from the
        # current computed thumb location if direct click is not accepted.
        x0 = x_for(s, cur)
        xt.drag(x0, y, x1, y, steps=10, step_delay=0.03,
                hold=0.15, release_wait=0.35)
        sleep(0.2)
        new = get_play_speed()
        if new is None:
            raise RuntimeError("Play speed slider value unavailable after drag")
        if abs(new - target) <= 2.0:
            return new
        # Qt slider may not move if the drag started slightly off the thumb;
        # fall back to a direct click on the target track position.
        s = slider_node()
        xt.click(x1, s["y"] + s["h"] / 2.0, settle=0.35)
        new = get_play_speed()
        if new is None:
            raise RuntimeError("Play speed slider value unavailable after click")
        if abs(new - target) <= 2.0:
            return new
        cur = new
    return cur

def _max_row_time(rows: list[tuple[str, str]]) -> float:
    best = 0.0
    for ts, _dev in rows:
        try:
            best = max(best, float(ts))
        except ValueError:
            pass
    return best


def sim_pause_now() -> None:
    sim_pause()
    sleep(0.3)
    if sim_is_playing():
        sim_pause()
        sleep(0.3)


def sim_play_until_drained(timeout: float = 300.0, quiet: float = 11.0,
                           poll: float = 0.25, tag: str = "drain") -> float | None:
    """Play pending Simulation events until the queue is fully drained.

    Packet Tracer's Auto Capture / Play toggle stays latched after the last
    event and the 'Captured to' clock starts free-running (a ~+150 s jump at
    the next UI update).  A running queue never advances 'Captured to' more
    than a few seconds past the newest event row.  Playback therefore pauses
    as soon as registered time jumps > 50 s beyond every time seen so far, or
    when no new Event List row has appeared for `quiet` seconds while playing.
    Call with playback paused.
    """
    if sim_is_playing():
        sim_pause_now()
    prev = sim_visible_rows()
    base = sim_captured_seconds() or 0.0
    max_t = max(base, _max_row_time(prev))
    total = 0
    last_change = time.time()
    sim_play()
    start = time.time()
    log(f"sim_play_until_drained[{tag}]: begin base={base} max_t={max_t} "
        f"speed={get_play_speed()} rows={len(prev)}")
    while time.time() - start < timeout:
        time.sleep(poll)
        rows = sim_visible_rows()
        new_total = _advance_row_total(prev, rows, total)
        if new_total != total or rows != prev:
            if new_total != total:
                total = new_total
                log(f"sim_play_until_drained[{tag}]: t+{time.time()-start:.1f}s "
                    f"rows_total={total} bottom={rows[-1] if rows else None}")
            last_change = time.time()
        prev = rows
        max_t = max(max_t, _max_row_time(rows))
        val = sim_captured_seconds()
        if val is not None:
            if val > max_t + 50.0:
                log(f"sim_play_until_drained[{tag}]: t+{time.time()-start:.1f}s "
                    f"free-run jump val={val} max_t={max_t}; pausing")
                sim_pause_now()
                final = sim_captured_seconds()
                log(f"sim_play_until_drained[{tag}]: paused {final} "
                    f"playing={sim_is_playing()} rows_total={total}")
                return final
            if val > max_t:
                max_t = val
        if time.time() - last_change >= quiet and time.time() - start >= 1.5:
            log(f"sim_play_until_drained[{tag}]: t+{time.time()-start:.1f}s "
                f"no new rows for {quiet:.1f}s (max_t={max_t}); pausing")
            sim_pause_now()
            final = sim_captured_seconds()
            log(f"sim_play_until_drained[{tag}]: paused {final} "
                f"playing={sim_is_playing()} rows_total={total}")
            return final
    sim_pause_now()
    raise TimeoutError(f"Simulation playback [{tag}] did not drain in "
                       f"{timeout}s (rows_total={total} max_t={max_t})")


def sim_play_until(predicate, timeout: float = 200.0) -> float | None:
    """Play pending Simulation events and pause when predicate(rows) is True."""
    sim_play()
    start = time.time()
    last_bottom = None
    while time.time() - start < timeout:
        time.sleep(0.35)
        rows = sim_visible_rows()
        if rows and rows[-1] != last_bottom:
            last_bottom = rows[-1]
            log(f"sim_play_until: t+{time.time()-start:.1f}s rows={len(rows)} "
                f"bottom={last_bottom} captured={sim_captured_seconds()}")
        if rows and predicate(rows):
            sim_pause()
            time.sleep(0.3)
            if sim_is_playing():
                sim_pause()
                time.sleep(0.3)
            final = sim_captured_seconds()
            log(f"sim_play_until: paused at rows={len(rows)} tail={rows[-3:]} "
                f"captured={final} playing={sim_is_playing()}")
            return final
    raise TimeoutError(f"Event List condition not reached in {timeout}s "
                       f"(rows={len(sim_visible_rows())})")


def sim_run_until_rows(expected_rows: int, timeout: float = 200.0) -> float | None:
    """Play pending events, pausing when the Event List has N visible rows."""
    return sim_play_until(lambda rows: len(rows) >= expected_rows, timeout=timeout)


def sim_play_ping_until_quiet(min_new_rows: int = 8, quiet: float = 9.0,
                              timeout: float = 240.0) -> float | None:
    """Play ping events and pause once replies stop arriving.

    Tracks newly appended Event List rows across the scrolling window; when
    at least min_new_rows have arrived and no new row has appeared for
    `quiet` seconds (longer than the ~6 s inter-event gap), or the clock
    free-runs, playback is paused.
    """
    prev = sim_visible_rows()
    total = 0
    last_valid: float | None = sim_captured_seconds()
    sim_play()
    start = time.time()
    last_change = time.time()
    while time.time() - start < timeout:
        time.sleep(0.55)
        rows = sim_visible_rows()
        new_total = _advance_row_total(prev, rows, total)
        if new_total != total:
            total = new_total
            last_change = time.time()
            log(f"sim_play_ping: t+{time.time()-start:.1f}s new_rows={total} "
                f"visible={len(rows)} bottom={rows[-1] if rows else None}")
        prev = rows
        val = sim_captured_seconds()
        if val is not None:
            if last_valid is not None and val - last_valid > 100.0:
                log(f"sim_play_ping: free-run jump {last_valid} -> {val}; pausing")
                break
            last_valid = val
        if total >= min_new_rows and time.time() - last_change >= quiet:
            log(f"sim_play_ping: quiet for {time.time()-last_change:.1f}s "
                f"after {total} new rows; pausing")
            break
    sim_pause()
    time.sleep(0.35)
    if sim_is_playing():
        sim_pause()
        time.sleep(0.35)
    final = sim_captured_seconds()
    log(f"sim_play_ping: paused captured={final} playing={sim_is_playing()} "
        f"new_rows={total}")
    return final


def sim_wait_drained(timeout: float = 240.0) -> float | None:
    """Wait for continuous Simulation playback to drain the event queue.

    In PT 9 Simulation mode the Play toggle stays latched after the last
    event and the clock starts free-running (the 'Captured to' label jumps
    in ~150 s steps).  Detect that jump, pause, and return the captured time.
    """
    start = time.time()
    last_valid: float | None = None
    last_rows: list[tuple[str, str]] = []
    total_rows = 0
    settled_at = time.time()
    log(f"sim_wait_drained: begin captured={sim_captured_seconds()} "
        f"playing={sim_is_playing()}")
    while time.time() - start < timeout:
        time.sleep(0.55)
        val = sim_captured_seconds()
        rows = sim_visible_rows()
        new_total = _advance_row_total(last_rows, rows, total_rows)
        if new_total != total_rows:
            total_rows = new_total
            log(f"sim_wait_drained: t+{time.time()-start:.1f}s captured={val} "
                f"bottom={rows[-1] if rows else None} visible={len(rows)} "
                f"total_rows={total_rows}")
            last_rows = rows
            settled_at = time.time()
        elif rows != last_rows:
            last_rows = rows
        if val is not None:
            if last_valid is not None and val - last_valid > 100.0:
                log(f"sim_wait_drained: t+{time.time()-start:.1f}s free-run "
                    f"jump {last_valid} -> {val}; pausing")
                sim_pause()
                time.sleep(0.35)
                # Pausing after a free-run tick leaves the label at that tick.
                if sim_is_playing():
                    sim_pause()
                    time.sleep(0.35)
                final = sim_captured_seconds()
                log(f"sim_wait_drained: paused captured={final} "
                    f"playing={sim_is_playing()}")
                return final
            last_valid = val
        # Fallback: rows unchanged for a long quiet window and the clock is
        # already far beyond the last event time.
        row_times = []
        for ts, _dev in rows:
            try:
                row_times.append(float(ts))
            except ValueError:
                pass
        if val is not None and row_times and time.time() - settled_at > 7.5 \
                and val > max(row_times) + 50.0:
            log(f"sim_wait_drained: t+{time.time()-start:.1f}s quiet-drain "
                f"captured={val} last_row={max(row_times)}; pausing")
            sim_pause()
            time.sleep(0.35)
            if sim_is_playing():
                sim_pause()
            return sim_captured_seconds()
    raise TimeoutError(f"Simulation playback did not drain in {timeout}s "
                       f"(captured={last_valid})")


def sim_run_events(timeout: float = 240.0) -> float | None:
    """Play pending events and wait until the event queue drains."""
    sim_play()
    return sim_wait_drained(timeout=timeout)


# ---------------------------------------------------------------------------
# laptop Desktop applications
# ---------------------------------------------------------------------------

def close_desktop_app() -> None:
    """Close an open Desktop app (e.g. Command Prompt) back to the app grid."""
    raise_device_window()
    hits = [n for n in nodes("close", role="push button", contains=True)
            if 600 < n["cx"] < 1300 and 180 < n["cy"] < 420]
    if hits:
        xt.click(hits[0]["cx"], hits[0]["cy"], settle=0.7)


def open_pc_wireless() -> None:
    raise_device_window()
    select_tab("Desktop")
    if not nodes("PC Wireless", role="push button"):
        close_desktop_app()
        select_tab("Desktop", settle=0.4)
    click_button("PC Wireless", settle=1.0)


def close_pc_wireless() -> None:
    raise_device_window()
    # The app Close button sits inside the device window (avoid main-window
    # and Simulation Panel Close buttons).
    hits = [n for n in nodes("Close", role="push button")
            if 650 < n["cx"] < 1300 and 250 < n["cy"] < 400]
    if hits:
        xt.click(hits[0]["cx"], hits[0]["cy"])
        sleep(0.6)


def pc_wireless_more_info() -> dict:
    """Click More Info and return visible Link Information labels keyed by text."""
    click_node("More Info", role="push button", contains=True, settle=0.8)
    labels = {}
    for n in ap.visible_nodes():
        if n["role"] in ("label", "text", "panel") and n["y"] > 400:
            labels.setdefault(n["name"], n)
    return labels


def open_command_prompt() -> None:
    raise_device_window()
    # Make sure the Desktop tab (app grid) is active, then click the
    # Command Prompt icon (its AT-SPI name contains a newline).
    select_tab("Desktop", settle=0.4)
    hits = [n for n in nodes("Command", role="push button", contains=True)
            if n["showing"] and n["x"] > 900 and n["y"] < 400]
    if not hits:
        hits = [n for n in nodes("Command Prompt", role="push button", contains=True)]
    if not hits:
        raise LookupError("Command Prompt button not found")
    xt.click(hits[0]["cx"], hits[0]["cy"], settle=0.8)
    raise_device_window()
    debug_shot("cmd-prompt-open")


def run_ping(target_ip: str, wait: float = 8.0) -> None:
    open_command_prompt()
    xt.type_text(f"ping {target_ip}")
    xt.key("ENTER")
    sleep(wait)


def send_ping_command(target_ip: str, settle: float = 1.0) -> None:
    """Type and enter ping, then return without waiting for replies.

    In Simulation mode the command output fills in as events are played back.
    """
    open_command_prompt()
    xt.type_text(f"ping {target_ip}")
    xt.key("ENTER")
    sleep(settle)
    debug_shot("cmd-ping-typed")


# ---------------------------------------------------------------------------
# save / record
# ---------------------------------------------------------------------------

def save_as(path: str | pathlib.Path, timeout: float = 10.0) -> pathlib.Path:
    """Save via the visible File -> Save As ... menu and GUI save dialog."""
    p = pathlib.Path(path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        p.unlink()
    _safe_focus()
    _click_file_menu()
    item = one("Save As", role="menu item", contains=True, timeout=4)
    xt.click(item["cx"], item["cy"], settle=0.8)
    deadline = time.time() + timeout
    while time.time() < deadline:
        dialogs = ap.find("Save File", role="dialog")
        if dialogs:
            break
        time.sleep(0.2)
    else:
        raise RuntimeError("Save File dialog did not appear")
    click_node("File name:", role="text", settle=0.3)
    ctrl_a_type(str(p))
    xt.key("ENTER")
    deadline = time.time() + timeout
    while time.time() < deadline:
        if p.exists() and p.stat().st_size > 0 and not ap.find("Save File", role="dialog"):
            sleep(0.5)
            log(f"saved {p} ({p.stat().st_size} bytes)")
            return p
        time.sleep(0.25)
    raise RuntimeError(f"save did not complete: {p}")


def start_recording(out_path: str | pathlib.Path) -> None:
    p = pathlib.Path(out_path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "DISPLAY": DISPLAY, "XAUTHORITY": XAUTHORITY}
    r = subprocess.run(["bash", str(RECORD_SH), "start", str(p)],
                       env=env, capture_output=True, text=True)
    log(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0:
        raise RuntimeError(f"recording start failed: {r.stderr}")


def stop_recording(out_path: str | pathlib.Path | None = None) -> None:
    env = {**os.environ, "DISPLAY": DISPLAY, "XAUTHORITY": XAUTHORITY}
    r = subprocess.run(["bash", str(RECORD_SH), "stop"], env=env,
                       capture_output=True, text=True)
    log(r.stdout.strip() or r.stderr.strip())
    sleep(0.5)
    if out_path is not None:
        p = pathlib.Path(out_path)
        log(f"recording: {p} exists={p.exists()} size={p.stat().st_size if p.exists() else 0}")


def record_canvas_hold(seconds: float = 1.5) -> None:
    xt.move(1450, 760)
    sleep(seconds)


# ---------------------------------------------------------------------------
# Enterprise (WLC) helpers — Ticket 07, coordinates measured live on
# PT 9.0.1 with the 700x680 device window at (610,178) via the Server
# Desktop Web Browser. AT-SPI is read-only; all input is real XTest.
# ---------------------------------------------------------------------------

WLC_BASE = "https://192.168.100.2"


def _browser_nav(url: str, wait: float = 2.5) -> None:
    raise_device_window()
    xt.click(900, 262, settle=0.25)
    xt.ctrl_key("a")
    xt.type_text(url)
    xt.key("ENTER")
    sleep(wait)


def _hscroll_right(clicks: int = 12) -> None:
    xt.move(1000, 500)
    sleep(0.15)
    for _ in range(clicks):
        xt.button_event(True, 7)
        sleep(0.03)
        xt.button_event(False, 7)
        sleep(0.06)
    sleep(0.4)


def _click_ok_if_present() -> bool:
    oks = [n for n in ap.visible_nodes()
           if n["role"] == "push button" and n["name"] == "OK"]
    if not oks:
        return False
    oks.sort(key=lambda n: n["cy"], reverse=True)
    xt.click(oks[0]["cx"], oks[0]["cy"], settle=1.0)
    return True


def _click_apply() -> None:
    apps = [n for n in ap.visible_nodes()
            if n["role"] == "push button" and n["name"] == "Apply"
            and 600 < n["cx"] < 1400 and 240 < n["cy"] < 500]
    if apps:
        xt.click(apps[-1]["cx"], apps[-1]["cy"], settle=1.0)
    else:
        xt.click(1222, 347, settle=1.0)


def _fill_raw(x: float, y: float, value: str) -> None:
    xt.click(x, y, settle=0.25)
    xt.ctrl_key("a")
    xt.type_text(value)
    sleep(0.25)


def _field_by_label(label: str, value: str) -> bool:
    cands = [n for n in ap.visible_nodes()
             if n["role"] in ("label", "text") and n["name"].strip() == label
             and n.get("showing", True) and 600 < n["cx"] < 1100
             and 240 < n["cy"] < 860]
    if not cands:
        log(f"field label not found: {label!r}")
        return False
    n = sorted(cands, key=lambda c: c["cy"])[0]
    xt.click(n["cx"] + 215, n["cy"], settle=0.25)
    xt.ctrl_key("a")
    xt.type_text(value)
    xt.key("TAB")
    sleep(0.35)
    return True


def open_server_web_browser() -> None:
    select_tab("Desktop")
    hits = [n for n in ap.visible_nodes()
            if n["role"] == "push button" and "Web Browser" in n["name"]]
    if not hits:
        raise LookupError("Web Browser desktop icon not found")
    xt.click(hits[0]["cx"], hits[0]["cy"], settle=1.2)


def _white_bands(path: str = str(TMP_DIR / "_wizbands.png")) -> list[tuple[int, int]]:
    """Centers of white input-field bands in the WLC wizard viewport.

    The Server Web Browser content is NOT exposed via AT-SPI (verified
    live: zero web nodes), so wizard fields are located by screenshot
    pixels: long white runs grouped into bands.
    """
    try:
        from PIL import Image
        screenshot(pathlib.Path(path))
        im = Image.open(path).convert("RGB")
        px = im.load()
    except Exception:
        return []
    rows = []
    for y in range(290, 816):
        run = 0
        best = 0
        bx = 760
        curx = 760
        for x in range(760, 1181):
            r, g, b = px[x, y]
            if r > 235 and g > 235 and b > 235:
                if run == 0:
                    curx = x
                run += 1
                if run > best:
                    best = run
                    bx = curx
            else:
                run = 0
        if best >= 250:
            rows.append((y, bx, best))
    grouped: list[dict] = []
    for y, bx, best in rows:
        if grouped and y - grouped[-1]["y1"] <= 2:
            g = grouped[-1]
            g["y1"] = y
            if best >= g["best"]:
                g["best"] = best
                g["bx"] = bx
        else:
            grouped.append({"y0": y, "y1": y, "bx": bx, "best": best})
    return [(g["bx"] + g["best"] // 2, (g["y0"] + g["y1"]) // 2)
            for g in grouped if g["y1"] - g["y0"] >= 9]


def _wait_wizard_creds(timeout: float = 35.0):
    """Poll screenshots until username+password fields (cy>640) appear."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        bands = [b for b in _white_bands() if b[1] > 640]
        if len(bands) >= 2:
            return bands
        time.sleep(1.0)
    log("timeout waiting for wizard credential fields (pixel poll)")
    return []


def _lime_login_center(path: str = str(TMP_DIR / "_loginlime.png")):
    """Center of the lime-green WLC welcome Login button, or None.

    Sampled live from the spike pkt login page: button color
    (158,198,84), bbox 886-1015 x 626-664 in the 700x680 window.
    """
    try:
        from PIL import Image
        screenshot(pathlib.Path(path))
        im = Image.open(path).convert("RGB")
        px = im.load()
    except Exception:
        return None
    pts = []
    for y in range(400, 801, 2):
        for x in range(700, 1251, 2):
            r, g, b = px[x, y]
            if abs(r - 158) < 32 and abs(g - 198) < 32 and abs(b - 84) < 32:
                pts.append((x, y))
    if len(pts) < 200:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return ((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2)


def wlc_login_if_needed(user: str = "admin", password: str = "Admin1151",
                        attempts: int = 16) -> None:
    """Poll the WLC root page until login form or dashboard appears.

    Handles 'Server Reset Connection' / 'Request Timeout' pages shown
    while the WLC web server reboots after wizard/interface changes.
    """
    for attempt in range(attempts):
        # PT browser renders the login page slowly (~10s measured);
        # scanning at 3.5s always missed the lime button and each
        # re-navigation aborted the previous load.
        _browser_nav(f"{WLC_BASE}/", wait=10.0)
        nodes = ap.visible_nodes()
        logins = [n for n in nodes
                  if n["role"] == "push button" and n["name"] == "Login"]
        # Web content is not AT-SPI-visible; the lime welcome button
        # is located by pixels (verified against the spike pkt).
        lime = _lime_login_center()
        if lime or logins:
            bx, by = lime if lime else (950, 650)
            # Dismiss a leftover Authentication Error dialog first;
            # it is modal and blocks the welcome button behind it.
            oks = [n for n in nodes
                   if n["role"] == "push button" and n["name"] == "OK"
                   and 800 < n["cx"] < 1250 and 300 < n["cy"] < 500]
            if oks:
                xt.click(oks[0]["cx"], oks[0]["cy"], settle=0.6)
            xt.click(bx, by, settle=1.2)
            # Auth dialog username field center measured (1012,357);
            # the old (1020,367) sat on its bottom border and the
            # username landed in the password field (Invalid login).
            xt.click(1012, 357, settle=0.25)
            xt.ctrl_key("a")
            xt.type_text(user)
            xt.key("TAB")
            xt.type_text(password)
            xt.key("ENTER")
            sleep(4.0)
            # Verify instead of assuming success: dashboard MONITOR
            # link (https GUI exposes AT-SPI) means logged in.
            nodes2 = ap.visible_nodes()
            if [n for n in nodes2 if n["role"] == "link"
                    and n["name"] == "MONITOR" and 600 < n["cx"] < 1400]:
                return
            oks = [n for n in nodes2
                   if n["role"] == "push button" and n["name"] == "OK"
                   and 800 < n["cx"] < 1250 and 300 < n["cy"] < 500]
            if oks:
                xt.click(oks[0]["cx"], oks[0]["cy"], settle=0.6)
                log("WLC login rejected (auth error dismissed); retrying")
            else:
                log("WLC login outcome unclear; retrying")
            sleep(2.0)
            continue
        monitors = [n for n in nodes
                    if n["role"] == "link" and n["name"] == "MONITOR"
                    and 600 < n["cx"] < 1400]
        if monitors:
            log("WLC already logged in (dashboard visible)")
            return
        log(f"WLC not ready (attempt {attempt}); waiting...")
        sleep(8.0)
    log("WLC login poll exhausted; proceeding anyway")


def set_wlc_device_management(ip: str, gateway: str,
                              mask: str = "255.255.255.0") -> None:
    """WLC device Config > Management panel (pre-wizard default address).

    Factory setup address is 192.168.1.1/28, so the subnet mask must be
    widened to /24 BEFORE setting the /24 management IP, otherwise PT
    rejects the IP as outside the configured subnet.
    """
    select_tab("Config")
    click_checkbox("Management")
    dismiss_error_dialog()
    # Fill by label (raw y coordinates drifted by ~17px and landed in
    # the next field, shifting every value one row down). Two passes
    # of mask -> gateway -> IP: PT rejects the new IP while the old
    # gateway/mask are still in effect (verified live: IP reverted to
    # factory 192.168.1.1), but accepts it once mask+gateway from the
    # previous pass are committed. Dismiss Error dialogs between steps.
    for _pass in range(2):
        _field_by_label("Subnet Mask", mask)
        sleep(0.3)
        dismiss_error_dialog()
        _field_by_label("Default Gateway", gateway)
        sleep(0.3)
        dismiss_error_dialog()
        _field_by_label("IP Address", ip)
        sleep(0.3)
        dismiss_error_dialog()


def _wait_text(substr: str, timeout: float = 25.0) -> bool:
    """Poll AT-SPI nodes until any visible name contains substr."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            names = [n["name"] for n in ap.visible_nodes() if n.get("showing")]
        except Exception:
            names = []
        if any(substr.lower() in (nm or "").lower() for nm in names):
            return True
        time.sleep(0.5)
    log(f"timeout waiting for page text {substr!r}")
    return False


def wlc_wizard(system_name: str, mgmt_ip: str, mask: str, gateway: str,
               ssid: str, radius_ip: str, secret: str,
               admin_user: str, admin_password: str) -> None:
    """Run the first-boot setup wizard in the Server Web Browser."""
    _browser_nav(f"http://{mgmt_ip}", wait=2.0)
    # Web content has no AT-SPI nodes, so poll screenshots for the
    # username/password white fields (verified live: username band
    # center ~(953,730); the old fixed (950,790) click landed in the
    # password field). Re-navigate once if the page never renders.
    bands = _wait_wizard_creds(35)
    if not bands:
        _browser_nav(f"http://{mgmt_ip}", wait=2.0)
        bands = _wait_wizard_creds(35)
    ux, uy = bands[0] if bands else (953, 730)
    xt.click(ux, uy, settle=0.4)
    xt.ctrl_key("a")
    xt.type_text(admin_user)
    xt.key("TAB")
    sleep(0.3)
    xt.type_text(admin_password)
    xt.key("TAB")
    sleep(0.8)  # confirm field scrolls into view and takes focus
    xt.type_text(admin_password)
    sleep(0.4)
    xt.click(822, 792, settle=3.0)  # Start button
    _fill_raw(1003, 400, system_name)
    _fill_raw(1003, 691, mgmt_ip)
    _fill_raw(1003, 744, mask)
    _fill_raw(1003, 798, gateway)
    wheel_scroll(950, 700, clicks=5, down=True)
    sleep(0.8)
    xt.click(1115, 627, settle=2.5)
    wheel_scroll(960, 500, clicks=5, down=False)
    sleep(0.8)
    _fill_raw(1003, 511, ssid)
    xt.click(1003, 565, settle=0.8)
    xt.click(935, 615, settle=0.8)  # WPA2 Enterprise option row center
    # Enterprise fields measured live: AuthIP 610, Secret 664, Confirm 717
    # (old 625/691/745 landed in the next field down).
    _fill_raw(1003, 610, radius_ip)
    _fill_raw(1003, 664, secret)
    _fill_raw(1003, 717, secret)
    wheel_scroll(950, 700, clicks=5, down=True)
    sleep(0.8)
    # Measured live (grey-button pixel bands): step2 Next y680-718,
    # step3 Next y728-766, confirm Apply y736-774. The old 727/749
    # pair missed step2 Next by ~9px and never reached Apply.
    xt.click(1109, 699, settle=2.0)  # step2 Next
    xt.click(1115, 747, settle=2.0)  # step3 Next
    wheel_scroll(960, 650, clicks=8, down=True)
    sleep(0.8)
    xt.click(1115, 755, settle=1.5)  # Apply on confirm page
    xt.click(1063, 505, settle=3.0)  # OK on reboot confirmation dialog
    # WLC reboots after wizard Apply: wait only until the login form
    # or dashboard responds (poll inside wlc_login_if_needed), with a
    # short settle instead of a fixed 20 s dead wait.
    sleep(3.0)
    wlc_login_if_needed(admin_user, admin_password)


def _recover_wlc_session(url: str) -> None:
    """Navigate, recovering from PT WLC 'Request Timeout' / expired login."""
    _browser_nav(url, wait=7.0)
    names = [n["name"] for n in ap.visible_nodes()
             if 600 < n["cx"] < 1400 and 240 < n["cy"] < 860]
    timed_out = any("Request Timeout" in nm or "Server Reset Connection" in nm
                    for nm in names)
    logins = [n for n in ap.visible_nodes()
              if n["role"] == "push button" and n["name"] == "Login"]
    if timed_out or logins:
        log(f"WLC session recovery for {url} (timeout={timed_out})")
        sleep(6.0)
        wlc_login_if_needed()
        _browser_nav(url, wait=7.0)


def _open_interface_edit(iface_name: str) -> None:
    url = f"{WLC_BASE}/frameInterfaceList.html"
    _recover_wlc_session(url)
    links = [n for n in ap.visible_nodes()
             if n["role"] == "link" and n["name"].strip() == iface_name]
    if not links:
        sleep(8.0)
        wlc_login_if_needed()
        _browser_nav(url, wait=7.0)
        links = [n for n in ap.visible_nodes()
                 if n["role"] == "link" and n["name"].strip() == iface_name]
    if not links:
        raise LookupError(f"WLC interface link not found: {iface_name!r}")
    xt.click(links[0]["cx"], links[0]["cy"], settle=2.0)


def wlc_set_interface_primary_dhcp(iface_name: str, primary_ip: str) -> None:
    _open_interface_edit(iface_name)
    xt.drag(1284, 380, 1284, 720)
    sleep(0.8)
    if _field_by_label("Primary DHCP Server", primary_ip):
        log(f"WLC {iface_name} Primary DHCP Server = {primary_ip}")
    xt.drag(1284, 650, 1284, 360)
    sleep(0.8)
    _click_apply()
    sleep(2.0)
    _click_ok_if_present()
    sleep(2.0)


def wlc_create_vlan_interface(name: str, vlan_id: str, ip: str, mask: str,
                              gateway: str, primary_dhcp: str) -> None:
    _recover_wlc_session(f"{WLC_BASE}/frameInterfaceCreate.html")
    _hscroll_right(12)
    # Field centers measured live (Interfaces > New form); 391/416 sat
    # on/below the box borders and nothing was typed (Mandatory error).
    xt.set_field(1060, 382, name, commit="tab")
    sleep(0.3)
    xt.set_field(1060, 404, vlan_id, commit="tab")
    sleep(0.3)
    _click_apply()
    sleep(2.0)
    # Edit page: fill by label after scrolling the address section in.
    # Core address fields fail loud (LookupError) like one()/click_*;
    # Primary DHCP is best-effort (scope prerequisite, logged only).
    xt.drag(1284, 380, 1284, 720)
    sleep(0.8)
    for label, value in (("IP Address", ip), ("Netmask", mask),
                         ("Gateway", gateway)):
        if not _field_by_label(label, value):
            raise LookupError(f"WLC interface field not filled: {label!r}")
    _field_by_label("Primary DHCP Server", primary_dhcp)
    xt.drag(1284, 650, 1284, 360)
    sleep(0.8)
    _click_ok_if_present()
    # Port Number box is narrow (~985-1048 x ~682): click its centre and
    # commit by blurring to a neutral point, otherwise PT reverts to 0
    # on Apply and rejects the whole form.
    xt.click(1018, 674, settle=0.3)  # Port Number field center (measured)
    xt.ctrl_key("a")
    xt.type_text("1")
    xt.key("TAB")
    sleep(0.4)
    xt.click(900, 600, settle=0.5)
    _click_apply()
    sleep(2.0)
    _click_ok_if_present()
    sleep(3.0)


def wlc_edit_wlan_to_interface(iface_name: str) -> None:
    _recover_wlc_session(f"{WLC_BASE}/frameWlan.html")
    # Click the WLAN ID link ("1") in the first data row; clicking the
    # Profile Name text only focuses that cell. Coordinates measured
    # live 2026-12-21 (link 848,450; dropdown 995,621; option 989,666;
    # Apply via AT-SPI 1222,338; Advanced tab 1190,333).
    xt.click(848, 450, settle=2.5)
    xt.click(995, 621, settle=0.8)   # Interface/Interface Group dropdown
    opts = [n for n in ap.visible_nodes()
            if n["role"] == "menu item" and n["name"].strip() == iface_name]
    if opts:
        xt.click(opts[0]["cx"], opts[0]["cy"], settle=0.5)
    else:
        xt.click(989, 666, settle=0.5)
    _click_apply()  # Apply on General tab
    sleep(2.0)
    tabs = [n for n in ap.visible_nodes()
            if n["name"].strip() == "Advanced" and n["cx"] > 1100]
    if tabs:
        xt.click(tabs[0]["cx"], tabs[0]["cy"], settle=2.0)
    else:
        xt.click(1190, 333, settle=2.0)  # Advanced tab (measured)
    wheel_scroll(1100, 500, clicks=10, down=True)
    sleep(0.8)
    # FlexConnect checkboxes sit at x~1009 on their label rows
    # (measured live); clicking by label row survives scroll drift.
    for label in ("FlexConnect Local Switching",
                  "FlexConnect Local Auth"):
        hits = [n for n in ap.visible_nodes()
                if label in n["name"] and n["role"] == "label"]
        if hits:
            xt.click(1009, hits[0]["cy"], settle=0.8)
    _click_apply()
    sleep(3.0)


def wlc_dhcp_scope_attempt(name: str, start: str, end: str, network: str,
                           mask: str, router: str) -> None:
    """Best-effort Internal DHCP Scope create+edit (official NetAcad order).

    PT 9.0.1 Web GUI may discard the scope; the caller/verifier checks the
    saved .pkt and records the outcome honestly instead of looping here.
    """
    _recover_wlc_session(f"{WLC_BASE}/frameDhcpScopeCreate.html")
    _hscroll_right(12)
    xt.click(1000, 390, settle=0.3)
    xt.ctrl_key("a")
    xt.type_text(name)
    sleep(0.3)
    _click_apply()
    sleep(4.0)  # NetAcad notes ~10s; poll below exits early if listed
    _recover_wlc_session(f"{WLC_BASE}/frameDhcpScopeList.html")
    rows = [n for n in ap.visible_nodes()
            if n["role"] in ("link", "text", "entry")
            and n["name"].strip() == name and 600 < n["cx"] < 1400]
    if not rows:
        log(f"WLC DHCP scope {name!r} not listed after create (PT GUI drop)")
        return
    xt.click(rows[0]["cx"], rows[0]["cy"], settle=2.5)
    _field_by_label("Pool Start Address", start)
    _field_by_label("Pool End Address", end)
    _field_by_label("Network", network)
    _field_by_label("Netmask", mask)
    _field_by_label("Default Routers", router)
    _click_apply()
    sleep(4.0)
    log(f"WLC DHCP scope {name!r} edit applied")


def wlc_save_configuration() -> None:
    links = [n for n in ap.visible_nodes()
             if n["role"] == "link" and n["name"] == "Save Configuration"]
    if links:
        xt.click(links[0]["cx"], links[0]["cy"], settle=1.2)
    else:
        xt.click(1097, 283, settle=1.2)
    _click_ok_if_present()
    sleep(2.0)


def wlc_monitor_access_points() -> None:
    _browser_nav(f"{WLC_BASE}/frameMonitor.html", wait=3.0)
    links = [n for n in ap.visible_nodes()
             if n["role"] == "link" and "Access Points" in n["name"]]
    if links:
        xt.click(links[0]["cx"], links[0]["cy"], settle=2.0)
    else:
        log("Monitor Access Points link not found; staying on Summary")


def _switch_menu_rect(click_x: float,
                      timeout: float = 3.0) -> tuple[int, int, int, int] | None:
    """Return (x, y, w, h) of the tall switch port-menu X window.

    The menu is a separate PacketTracer X window anchored near the
    clicked switch icon; its X11 geometry is the ground truth for row
    clicks (row height 20 px — verified from menu heights shrinking
    540->520->500 as ports are occupied; Console is displayed row 0
    and occupied ports are removed from the menu). Using 24 px here
    made the third cable land one port too far (Fa0/6 instead of
    Fa0/5, confirmed via MAC table).
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        out = subprocess.run(["xwininfo", "-root", "-tree"],
                             capture_output=True, text=True).stdout
        best = None
        for line in out.splitlines():
            if '"Cisco Packet Tracer": ("PacketTracer" "PacketTracer")' not in line:
                continue
            m = re.search(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", line)
            if not m:
                continue
            w, h, x, y = map(int, m.groups())
            if 90 <= w <= 300 and 200 <= h <= 850 and abs(x - click_x) < 80:
                if best is None or h > best[3]:
                    best = (x, y, w, h)
        if best is not None:
            return best
        time.sleep(0.15)
    return None


def connect_to_switch_port(src_xy: tuple[float, float],
                           switch_xy: tuple[float, float],
                           switch_row_idx: int) -> None:
    """Copper straight-through from src port row 0 to a 3560 switch port.

    switch_row_idx is the row in the *displayed* port menu (Console is
    row 0; occupied switch ports are removed from the menu, shifting
    later rows up by one each).
    """
    for attempt in range(3):
        xt.key("ESC")
        sleep(0.25)
        _safe_focus()
        select_palette_top("Connections")
        sleep(0.3)
        n = one("Copper Straight-Through", role="check box", timeout=8)
        xt.click(n["cx"], n["cy"], settle=0.5)
        xt.click(src_xy[0], src_xy[1], settle=1.0)
        r = _pt_popup_rect(timeout=1.2)
        if r is None:
            log(f"source popup missing (attempt {attempt})")
            if device_window_open():
                close_device()
                sleep(0.4)
            continue
        rx, ry, rw, rh = r
        rows = max(1, round(rh / 24))
        sy = ry + rh * (0 + 0.5) / rows
        xt.click(rx + rw / 2, sy, settle=0.6)
        xt.click(switch_xy[0], switch_xy[1], settle=1.0)
        pr = _switch_menu_rect(switch_xy[0], timeout=3.0)
        log(f"switch menu rect {pr} (row idx {switch_row_idx})")
        if pr is None:
            if device_window_open():
                close_device()
                sleep(0.4)
            continue
        x, y, w, h = pr
        cy = y + 20 * (switch_row_idx + 0.5)
        cx = x + min(w - 25, 60)
        xt.click(cx, cy, settle=0.9)
        select_mode("Select")
        sleep(0.4)
        return
    raise RuntimeError("connect_to_switch_port failed")


def configure_switch_cli(lines: list[str]) -> None:
    """Type CLI lines into the switch CLI tab (assumes window open).

    The leading "no" answers Packet Tracer's initial-configuration
    dialog when present; on a switch without the dialog it is a
    harmless invalid-input line at the privileged prompt.
    """
    select_tab("CLI")
    sleep(1.0)
    xt.click(960, 500, settle=0.4)
    for line in ["no", *lines]:
        xt.type_text(line, gap=0.015)
        xt.key("ENTER")
        sleep(0.28)
    sleep(1.0)


def configure_server_aaa(client_name: str, client_ip: str, secret: str,
                         auth_port: str, users: dict[str, str]) -> None:
    """Server Services > AAA: RADIUS on, ACS client, then each user."""
    select_tab("Services")
    click_checkbox("AAA")
    sleep(0.5)
    xt.click(896, 282, settle=0.5)  # On radio
    # Field/button centers measured live on the AAA panel; previous
    # values sat 11-21px below every box (client/user tables stayed
    # empty, so RADIUS auth could never succeed).
    xt.set_field(928, 342, client_name)
    xt.set_field(1167, 342, client_ip)
    xt.set_field(928, 369, secret)
    xt.set_field(1200, 282, auth_port)
    sleep(0.3)
    xt.click(1212, 424, settle=0.6)  # Add client
    sleep(0.3)
    xt.click(1212, 483, settle=0.6)  # Save clients
    for user, password in users.items():
        xt.set_field(928, 635, user)
        xt.set_field(1163, 635, password)
        sleep(0.2)
        xt.click(1212, 691, settle=0.6)  # Add user
        sleep(0.3)
        xt.click(1212, 749, settle=0.5)  # Save users
    sleep(0.5)


def configure_lap(name: str, primary_controller: str) -> None:
    """LAP Config: display name, Primary Controller, GigabitEthernet0 DHCP."""
    rename_device_config(name)
    click_checkbox("WLC")
    sleep(1.5)
    # Commit with TAB (ENTER can drop the value on a freshly rendered
    # page) and blur through Settings->WLC twice; verified live that a
    # single fast cycle leaves PRIMARY_AC=0.0.0.0 in the saved .pkt.
    for _ in range(2):
        xt.click(1075, 248, settle=0.4)
        xt.ctrl_key("a")
        xt.type_text(primary_controller)
        xt.key("TAB")
        sleep(0.6)
        xt.click(686, 263, settle=1.0)  # Settings nav (blur/commit)
        xt.click(686, 286, settle=1.0)  # back to WLC page
    click_checkbox("GigabitEthernet0")
    sleep(0.5)
    click_radio("DHCP")
    sleep(0.5)
