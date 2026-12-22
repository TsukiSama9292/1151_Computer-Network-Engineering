#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""XTest GUI helper for Packet Tracer walkthroughs (X11 + KDE).

Coordinate assumptions (documented, verified on this machine):
- Display :0, 1920x1080, Packet Tracer maximized.
- Device icons on canvas (laptop row): HomeLaptop x~299, OpenLaptop x~399,
  EntLaptopA x~900, EntLaptopB x~1100, all y~565.
- Device windows open small (~610,150)-(1310,860); maximize button ^ at
  (1271,163). Maximized device window: tabs Physical/Config/Desktop at
  y~50 (x 45/105/165), Desktop icons grid, PC Wireless icon (210,320).
- PC Wireless app opens bottom-left; tabs Link Info/Connect/Profiles at
  y~428 (x 75/192/313), More Information button (77,468).
- Palette (blank-canvas build, ticket-01 spike measured): category icons
  top row y~935 (End Devices x~55, Connections x~125); Wireless Devices
  subcategory (140,1015); model icons y~935 starting x~265 step ~38
  (AP-PT 531, Laptop 303, WLC 2504 455, 3702i 341); Automatic cable type
  (265,935) after selecting Connections; Save dialog filename field
  (~950,705). Placed device icon centre ≈ drop point (-15,-10); its name
  label line ≈ icon centre +46px.

Usage: xt.py <action> [args]
  triple X Y            triple-click
  click X Y
  open_linkinfo X [moreinfo=0/1]   open device at icon x (y=565), maximize,
                                   Desktop -> PC Wireless -> Link Info
                                   (-> More Information), hold 8s
  close_device          close fullscreen device window + PC Wireless app
  drag_and_drop X1 Y1 X2 Y2  button-down drag with stepped motion
  rename_device X Y NAME   slow double-click label -> type name -> Enter
  connect_auto SX SY PX PY DX DY
                         automatic-cable connect: tool -> src -> src port
                         popup -> dst (dst port auto-selected by PT)
  save_as NAME          Ctrl+S -> filename field -> type -> Enter (PT saves)
  start_module [pts]    Extensions -> Scripting -> Configure Modules ->
                        Add pts -> Open -> Start -> OK (MCP bridge)
"""
import ctypes, os, sys, time

x11 = ctypes.CDLL('libX11.so.6'); xtst = ctypes.CDLL('libXtst.so.6')
d = x11.XOpenDisplay(b':0')

def move(x, y):
    xtst.XTestFakeMotionEvent(d, -1, int(x), int(y), 0)

def click(b=1, hold=0.12):
    xtst.XTestFakeButtonEvent(d, b, True, 0); time.sleep(hold)
    xtst.XTestFakeButtonEvent(d, b, False, 0); x11.XFlush(d); time.sleep(0.3)

def _ctrl_key(letter):
    kc_ctrl = x11.XKeysymToKeycode(d, 0xffe3)
    xtst.XTestFakeKeyEvent(d, kc_ctrl, True, 0); time.sleep(0.03)
    kc = x11.XKeysymToKeycode(d, ord(letter))
    xtst.XTestFakeKeyEvent(d, kc, True, 0); time.sleep(0.03)
    xtst.XTestFakeKeyEvent(d, kc, False, 0)
    xtst.XTestFakeKeyEvent(d, kc_ctrl, False, 0); x11.XFlush(d); time.sleep(0.3)

def rename_device(label_x, label_y, name):
    """Inline rename: slow double-click on the device-name label line.

    A fast double-click opens the device window instead; the 1.2s gap
    after the first click selects the label, the second click opens the
    inline editor (ticket-01 spike, measured). Label name line is ~46px below
    the icon centre (second text line).
    """
    move(label_x, label_y); click(); time.sleep(1.2); click(); time.sleep(1.5)
    _ctrl_key('a')
    type_upper(name); time.sleep(0.4)
    press_ks(0xff0d); time.sleep(1.2)

def connect_auto(src_x, src_y, src_port_x, src_port_y, dst_x, dst_y):
    """Automatic-cable connection (ticket-01 spike, measured coordinates).

    Selects the Automatic cable tool (lightning icon, palette top row),
    clicks the source device, clicks its port popup entry, then clicks
    the destination device; PT auto-selects a compatible destination
    port. Straight/crossover tools can be rejected with 'The cable
    cannot be connected to that port' (e.g. AP-to-PC), so Automatic is
    the default for on-camera cabling.
    """
    move(125, 935); click(); time.sleep(1.0)   # Connections category
    move(265, 935); click(); time.sleep(1.0)   # Automatic cable type
    move(src_x, src_y); click(); time.sleep(1.2)
    move(src_port_x, src_port_y); click(); time.sleep(1.0)
    move(dst_x, dst_y); click(); time.sleep(1.5)

def save_as(name):
    """Ctrl+S save dialog: focus main window, type filename, Enter.

    Default folder is the PT saves directory; the filename field centre
    (~950,705) and dialog layout were measured in the ticket-01 spike.
    """
    focus_main(); time.sleep(0.5)
    _ctrl_key('s'); time.sleep(2.0)
    move(950, 705); click(); time.sleep(0.5)
    type_text(name); time.sleep(0.5)
    press_ks(0xff0d); time.sleep(2.5)

def drag_and_drop(x1, y1, x2, y2):
    """Button-down drag: move to start, press, stepped motion, release.

    PT 9.0.1 palette icons require a real drag gesture (press + motion
    while held); a synthetic click at the drop point does not place a
    device (ticket-01 spike). Pause after press so Qt registers the
    drag source, then move in steps so the drop target tracks.
    """
    steps, step_delay, b = 25, 0.08, 1
    move(x1, y1); time.sleep(0.4)
    xtst.XTestFakeButtonEvent(d, b, True, 0); x11.XFlush(d); time.sleep(0.5)
    for i in range(1, steps + 1):
        move(x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps)
        x11.XFlush(d); time.sleep(step_delay)
    time.sleep(0.4)
    xtst.XTestFakeButtonEvent(d, b, False, 0); x11.XFlush(d); time.sleep(0.8)

def press_ks(ks):
    kc = x11.XKeysymToKeycode(d, ks)
    xtst.XTestFakeKeyEvent(d, kc, True, 0); time.sleep(0.04)
    xtst.XTestFakeKeyEvent(d, kc, False, 0); x11.XFlush(d); time.sleep(0.12)

def type_text(s):
    for ch in s: press_ks(ord(ch))

def type_upper(s):
    for ch in s:
        if ch.isupper():
            ks = x11.XKeysymToKeycode(d, 0xffe1)
            xtst.XTestFakeKeyEvent(d, ks, True, 0); time.sleep(0.05)
            kc = x11.XKeysymToKeycode(d, ord(ch))
            xtst.XTestFakeKeyEvent(d, kc, True, 0); time.sleep(0.03)
            xtst.XTestFakeKeyEvent(d, kc, False, 0)
            xtst.XTestFakeKeyEvent(d, ks, False, 0); x11.XFlush(d); time.sleep(0.15)
        else:
            press_ks(ord(ch))

def focus_main():
    move(960, 12); click(); time.sleep(1)

def open_linkinfo(icon_x, moreinfo=False):
    focus_main()
    move(900, 600); click(); time.sleep(1)
    move(icon_x, 565); click(); time.sleep(0.25); click(); time.sleep(0.25); click()
    time.sleep(3)
    move(1271, 163); click(); time.sleep(2)          # maximize device window
    move(165, 50); click(); time.sleep(2)            # Desktop tab
    move(210, 320); click(); time.sleep(0.2); click(); time.sleep(3)  # PC Wireless
    if moreinfo:
        move(77, 468); click(); time.sleep(2)        # More Information

def close_device():
    move(568, 335); click(); time.sleep(1.5)         # PC Wireless app X (bottom-left layout)
    move(1905, 13); click(); time.sleep(2)           # device window X (fullscreen header)

def start_module(pts):
    focus_main()
    move(233, 36); time.sleep(0.6)
    xtst.XTestFakeButtonEvent(d, 1, True, 0); x11.XFlush(d); time.sleep(0.35)
    xtst.XTestFakeButtonEvent(d, 1, False, 0); x11.XFlush(d); time.sleep(1.5)
    move(260, 137); time.sleep(1.2); click(); time.sleep(1.5)   # Scripting
    move(540, 137); time.sleep(0.8); click(); time.sleep(3)     # Configure Modules
    move(840, 650); click(); time.sleep(2.5)                    # Add
    move(940, 640); click(); time.sleep(0.5)
    type_upper(pts); time.sleep(1)
    move(1209, 632); click(); time.sleep(2)                     # Open
    press_ks(0xff0d); time.sleep(2.5)                           # Enter
    move(618, 651); click(); time.sleep(3)                      # Start
    move(1375, 747); click(); time.sleep(2)                     # OK

def ent_wrong_pw():
    """Open EntLaptopA Config Wireless0 and set Password=wrongpass1151 (case6 runtime transform)."""
    focus_main()
    move(900, 600); click(); time.sleep(1)
    move(900, 565); click(); time.sleep(0.25); click(); time.sleep(0.25); click()
    time.sleep(3)
    move(1271, 163); click(); time.sleep(2)   # maximize
    move(105, 50); click(); time.sleep(2)     # Config tab
    move(80, 165); click(); time.sleep(2)     # Wireless0
    # Password field (WPA2 section, right column)
    move(1805, 288); click(); time.sleep(0.4)
    _ctrl_key('a')
    press_ks(0xff08)
    move(1805, 288); click(); time.sleep(0.3)
    type_upper('wrongpass1151'); press_ks(0xff09); time.sleep(1.5)
    move(1905, 13); click(); time.sleep(2)     # close device window (commit)

def ping_step(target_ip, wait_s=35):
    """Device window must already be open (maximized, Desktop tab active,
    PC Wireless app may be open). Close the app, open Command Prompt,
    type `ping <target>`, hold for replies/timeouts."""
    move(568, 335); click(); time.sleep(2)            # close PC Wireless app
    move(1335, 120); click(); time.sleep(0.2); click(); time.sleep(3)  # Command Prompt icon (Desktop grid row1 col4)
    type_text(f'ping {target_ip}')
    press_ks(0xff0d)                                   # Enter
    time.sleep(wait_s)

def ent_wrong_ping(target_ip='192.168.0.20'):
    """Case6 runtime transform + ping: set interface password wrong, then
    IMMEDIATELY (same window) Desktop -> Command Prompt -> ping target.
    The retry loop wedges the GUI within ~30-90s of the field commit."""
    focus_main()
    move(900, 600); click(); time.sleep(1)
    move(900, 565); click(); time.sleep(0.25); click(); time.sleep(0.25); click()
    time.sleep(3)
    move(1271, 163); click(); time.sleep(2)   # maximize
    move(105, 50); click(); time.sleep(2)     # Config tab
    move(80, 165); click(); time.sleep(2)     # Wireless0
    move(1805, 288); click(); time.sleep(0.4)
    _ctrl_key('a')
    press_ks(0xff08)
    move(1805, 288); click(); time.sleep(0.3)
    type_upper('wrongpass1151'); press_ks(0xff09); time.sleep(0.8)
    # race: Desktop -> Command Prompt -> ping before the wedge
    move(165, 50); click(); time.sleep(2)              # Desktop tab
    move(1335, 120); click(); time.sleep(0.2); click(); time.sleep(3)
    type_text(f'ping {target_ip}')
    press_ks(0xff0d)
    time.sleep(40)                                     # hold for timeouts/replies

def ent_wrong_linkinfo():
    """Set EntA interface password wrong, then IMMEDIATELY (same window, no
    close) switch to Desktop -> PC Wireless Link Information. PT 9.0.1's
    wrong-password 802.1X retry loop wedges the GUI within ~30-90s of the
    field commit; closing the window first loses that race."""
    focus_main()
    move(900, 600); click(); time.sleep(1)
    move(900, 565); click(); time.sleep(0.25); click(); time.sleep(0.25); click()
    time.sleep(3)
    move(1271, 163); click(); time.sleep(2)   # maximize
    move(105, 50); click(); time.sleep(2)     # Config tab
    move(80, 165); click(); time.sleep(2)     # Wireless0
    move(1805, 288); click(); time.sleep(0.4)
    _ctrl_key('a')
    press_ks(0xff08)
    move(1805, 288); click(); time.sleep(0.3)
    type_upper('wrongpass1151'); press_ks(0xff09); time.sleep(0.8)
    # race: Link Information within the pre-wedge window
    move(165, 50); click(); time.sleep(2)              # Desktop tab
    move(210, 320); click(); time.sleep(0.2); click(); time.sleep(4)  # PC Wireless
    time.sleep(6)                                      # hold for recording/screenshot

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'click':
        move(int(a[1]), int(a[2])); click()
    elif a[0] == 'triple':
        move(int(a[1]), int(a[2])); click(); time.sleep(0.25); click(); time.sleep(0.25); click()
    elif a[0] == 'open_linkinfo':
        open_linkinfo(int(a[1]), moreinfo=(len(a) > 2 and a[2] == '1'))
    elif a[0] == 'close_device':
        close_device()
    elif a[0] == 'drag_and_drop':
        drag_and_drop(int(a[1]), int(a[2]), int(a[3]), int(a[4]))
    elif a[0] == 'rename_device':
        rename_device(int(a[1]), int(a[2]), a[3])
    elif a[0] == 'connect_auto':
        connect_auto(int(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5]), int(a[6]))
    elif a[0] == 'save_as':
        save_as(a[1])
    elif a[0] == 'ent_wrong_pw':
        ent_wrong_pw()
    elif a[0] == 'ent_wrong_linkinfo':
        ent_wrong_linkinfo()
    elif a[0] == 'ping_step':
        ping_step(a[1], int(a[2]) if len(a) > 2 else 35)
    elif a[0] == 'ent_wrong_ping':
        ent_wrong_ping(a[1] if len(a) > 1 else '192.168.0.20')
    elif a[0] == 'start_module':
        start_module(a[1] if len(a) > 1 else os.path.expanduser('~/pt/extensions/MCP-Control-Center.pts'))
    else:
        raise SystemExit(f'unknown action {a[0]}')
