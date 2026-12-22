#!/usr/bin/env python3
"""Ticket 01 drag spike — reproducible blank-to-saved harness (TDD seam).

Seam under test (spec Testing Decisions): observable behaviour on the
Packet Tracer window plus the file saved at the end. This script:
  1. kills any PT, launches a blank canvas, waits for the window;
  2. selects Wireless Devices, drags AccessPoint-PT to the canvas;
  3. renames it inline to SpikeAP;
  4. selects End Devices, drags Laptop-PT to the canvas;
  5. connects them with the Automatic cable tool (GUI clicks only);
  6. saves via the GUI Save dialog;
  7. decodes the saved .pkt with the PT9 container tool and asserts
     SpikeAP + Laptop0 exist with a Port 0 <-> FastEthernet0 link.

The mailbox bridge is deliberately NOT used: starting its module via
GUI clicks was observed to launch an unrelated Exam Player modal in
the spike session. Saved-file decode is the stronger, primary seam.

Requires the pt9 decoder: PT9_PY env var or the default clone path.
Exit 0 = PASS, 1 = FAIL.
"""
import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
mod_spec = importlib.util.spec_from_file_location("xt", HERE / "xt.py")
xt = importlib.util.module_from_spec(mod_spec)
mod_spec.loader.exec_module(xt)

try:
    from wifi_security.paths import PT9_PY as PT9
except ImportError:  # 未安裝套件時（系統 python 直接跑舊位置腳本）fallback，03 票遷移後移除
    PT9 = pathlib.Path(os.environ.get(
        "PT9_PY", str(pathlib.Path(__file__).resolve().parents[3]
                      / "third_party" / "packet-tracer-pkt-format" / "pt9.py")))
SAVES = pathlib.Path.home() / "pt/saves"
OUT_NAME = "spike-drag-test.pkt"
OUT_XML = pathlib.Path(__file__).resolve().parents[2] / ".tmp" / "spike-drag-test.xml"

# Measured palette/canvas coordinates (1920x1080 maximized, spike session).
WIRELESS_SUBCAT = (140, 1015)
AP_PT_ICON = (531, 935)
END_CAT = (55, 935)
LAPTOP_ICON = (303, 935)
AP_DROP = (600, 400)
LAP_DROP = (950, 400)
AP_ICON_C = (585, 390)          # measured placed-icon centre
AP_LABEL = (588, 436)           # name line under the icon
AP_PORT_POPUP = (630, 385)      # Port 0 entry right of the AP icon
LAP_ICON_C = (960, 390)


def fresh_blank_pt():
    subprocess.run(["pkill", "-x", "PacketTracer"], check=False)
    time.sleep(2)
    subprocess.run(["pkill", "-9", "-x", "PacketTracer"], check=False)
    time.sleep(1)
    log = open(pathlib.Path(__file__).resolve().parents[2] / ".tmp" / "pt-spike-drag-harness.log", "wb")
    proc = subprocess.Popen(["packettracer"], stdout=log, stderr=log)
    deadline = time.time() + 90
    while time.time() < deadline:
        r = subprocess.run(["xwininfo", "-root", "-tree"],
                           capture_output=True, text=True)
        if "Cisco Packet Tracer" in r.stdout:
            return proc
        time.sleep(2)
    raise RuntimeError("Packet Tracer window did not appear in 90s")


def main():
    proc = fresh_blank_pt()
    time.sleep(5)  # let the palette finish rendering
    xt.move(960, 600); xt.click(); time.sleep(1)  # focus canvas
    # On-camera evidence: record the PT window for the whole build.
    rec_path = HERE.parent / "spike-01/spike-drag.mp4"
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    # DEVNULL (not PIPE): the background ffmpeg inherits stdout/stderr;
    # capturing them would block run() until recording stops (deadlock).
    subprocess.run(["bash", str(HERE / "record_window.sh"), "start",
                    str(rec_path)], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)  # blank canvas visible at the head of the recording
    # Wireless Devices subcategory -> drag AP -> rename.
    xt.move(*WIRELESS_SUBCAT); xt.click(); time.sleep(2)
    xt.drag_and_drop(*AP_PT_ICON, *AP_DROP)
    xt.rename_device(*AP_LABEL, "SpikeAP")
    # End Devices -> drag Laptop -> Automatic cable AP<->Laptop.
    xt.move(*END_CAT); xt.click(); time.sleep(2)
    xt.drag_and_drop(*LAPTOP_ICON, *LAP_DROP)
    xt.connect_auto(*AP_ICON_C, *AP_PORT_POPUP, *LAP_ICON_C)
    # Save on camera (GUI dialog) into the default saves folder.
    xt.save_as(OUT_NAME)
    subprocess.run(["bash", str(HERE / "record_window.sh"), "stop"],
                   check=False, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    saved = SAVES / OUT_NAME
    if saved.exists():  # provenance: scripted copy into the spike evidence dir
        import shutil
        shutil.copy2(saved, HERE.parent / "spike-01/spike-drag-test.pkt")
    if not saved.exists():
        print(f"FAIL: saved file missing: {saved}")
        return 1
    r = subprocess.run(["python3", str(PT9), "decode", str(saved),
                        "-o", str(OUT_XML)], capture_output=True, text=True,
                       timeout=120)
    if r.returncode != 0:
        print(f"FAIL: pt9 decode failed: {r.stderr[-500:]}")
        return 1
    text = OUT_XML.read_text(errors="ignore")
    ref2name, devices = {}, []
    for blk in re.findall(r"<DEVICE>(.*?)</DEVICE>", text, flags=re.S):
        nm = re.search(r"<NAME[^>]*>([^<]*)</NAME>", blk)
        rf = re.search(r"<SAVE_REF_ID>([^<]+)</SAVE_REF_ID>", blk)
        if nm:
            devices.append(nm.group(1))
            if rf:
                ref2name[rf.group(1)] = nm.group(1)
    links = re.findall(r"<LINK>(.*?)</LINK>", text, flags=re.S)
    resolved = []
    for lb in links:
        frm = re.search(r"<FROM>([^<]+)</FROM>\s*<PORT>([^<]*)</PORT>", lb, flags=re.S)
        to = re.search(r"<TO>([^<]+)</TO>\s*<PORT>([^<]*)</PORT>", lb, flags=re.S)
        if frm and to:
            resolved.append((ref2name.get(frm.group(1), frm.group(1)), frm.group(2),
                             ref2name.get(to.group(1), to.group(1)), to.group(2)))
    print(f"devices in saved pkt: {devices}")
    print(f"resolved links: {resolved}")
    want_link = {("SpikeAP", "Port 0", "Laptop0", "FastEthernet0"),
                 ("Laptop0", "FastEthernet0", "SpikeAP", "Port 0")}
    visible = {d for d in devices if d != "Power Distribution Device0"}
    ok = (visible == {"SpikeAP", "Laptop0"} and len(links) == 1
          and resolved and tuple(resolved[0]) in want_link)
    print(f"spike_drag: {'PASS' if ok else 'FAIL'} "
          f"(drag+rename+cable on blank canvas, saved file verified)")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # exit contract: 1 on any failure, no traceback-only runs
        print(f"FAIL: spike_drag aborted: {e}")
        sys.exit(1)
