#!/usr/bin/env python3
"""Clean-rebuild Case 1 (Open Wi-Fi success) from a blank PT canvas.

All device creation, cabling, configuration, association, ping and Save As
are performed through real X11 input (XTest) on the live Packet Tracer
9.0.1 GUI. AT-SPI is used read-only for element locations.

Usage:
    build_case1.py --pkt OUT.pkt [--record OUT.mp4]
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import ptdriver as d  # noqa: E402

SSID = "OPEN-WIFI-1151"


def _build_steps(pkt: pathlib.Path) -> None:
    # Show the blank canvas explicitly on camera via File -> New, then turn
    # on Simulation mode before any operation (ICMP packets stay visible).
    d.ensure_blank_via_file_new()
    d.enable_simulation_mode()
    d.set_play_speed(80.0)
    d.log(f"play speed set to {d.get_play_speed()}")
    d.debug_shot("01-sim-on")
    d.record_canvas_hold(1.5)

    # 1. Drag three devices from the palette (kept on the left side of the
    # canvas so the device window never covers the simulated topology).
    d.add_device("AccessPoint-PT", 230, 340, category="Network Devices",
                 subcategory="Wireless Devices")
    d.sleep(0.5)
    d.add_device("Laptop-PT", 230, 640, category="End Devices")
    d.sleep(0.5)
    d.add_device("Server-PT", 520, 340, category="End Devices")
    d.record_canvas_hold(0.8)

    # 2. Cable AP Port 0 <-> Server FastEthernet0 (Automatic copper).
    d.connect_auto((228, 340), (273, 335), (519, 340))
    d.sleep(0.8)

    # 3. Access point: Open SSID, authentication/encryption Disabled.
    d.open_device(228, 340)
    d.configure_ap_open("AccessPoint-PT", "OpenAP", SSID)
    d.sleep(1.2)
    d.close_device()
    d.sleep(0.5)

    # 4. Server: static 192.168.20.1/24 + DHCP pool .100-.110.
    d.open_device(519, 340)
    d.configure_server_static("OpenServer", "192.168.20.1",
                              "255.255.255.0", "192.168.20.1")
    d.sleep(0.6)
    d.configure_server_dhcp("OpenServer", "serverPool", "192.168.20.1",
                            "192.168.20.1", "192.168.20.100",
                            "255.255.255.0", 11)
    d.sleep(1.5)
    d.close_device()
    d.sleep(0.5)

    # 5. Laptop: install WPC300N, join open SSID, DHCP.
    d.open_device(229, 640)
    d.laptop_swap_wireless("OpenLaptop")
    d.sleep(0.5)
    d.configure_laptop_wireless("OpenLaptop", SSID, security="open")
    d.sleep(1.2)
    d.close_device()
    d.sleep(0.5)

    # 6. Play all pending association/DHCP events to completion on camera.
    d.log("playing association/DHCP simulation events...")
    d.sim_play_until_drained(timeout=360.0, tag="assoc-dhcp")
    d.log(f"association/DHCP playback drained at {d.sim_captured_seconds()} s")
    d.debug_shot("04-sim-drained")
    d.record_canvas_hold(1.0)

    # 7. Trigger DHCP again from the laptop Command Prompt and play the
    # exchange to completion so the simulated wireless NIC actually applies
    # the leased IPv4 address (192.168.20.100) on screen.
    d.log("renewing DHCP lease in Simulation mode...")
    d.open_device(220, 630)
    d.open_command_prompt()
    d.xt.type_text("ipconfig /renew")
    d.xt.key("ENTER")
    d.sleep(0.8)
    d.debug_shot("05-renew-queued")
    d.sim_play_until_drained(timeout=300.0, tag="renew")
    d.log(f"DHCP renew playback drained at {d.sim_captured_seconds()} s")
    d.debug_shot("06-renew-drained")
    d.raise_device_window()
    d.sleep(0.5)
    d.debug_shot("06b-renew-raised")
    d.record_canvas_hold(2.0)
    d.close_desktop_app()
    d.sleep(0.5)

    # 8. Show Link Information / More Info while topology stays visible left.
    d.open_pc_wireless()
    d.sleep(2.0)
    d.debug_shot("07-link-info")
    d.record_canvas_hold(1.5)
    d.pc_wireless_more_info()
    d.sleep(1.2)
    d.debug_shot("08-more-info")
    d.record_canvas_hold(2.0)
    d.close_pc_wireless()
    d.sleep(0.5)

    # 9. Ping in Simulation mode: play the ICMP events on the topology, then
    # bring the Command Prompt back to show the four replies.
    d.send_ping_command("192.168.20.1")
    d.sim_play_until_drained(timeout=300.0, tag="ping")
    d.log(f"ping simulation drained at {d.sim_captured_seconds()} s")
    d.debug_shot("09-ping-settled")
    d.raise_device_window()
    d.sleep(0.5)
    d.debug_shot("09b-ping-raised")
    d.record_canvas_hold(2.5)
    d.close_device()
    d.record_canvas_hold(1.2)

    # 10. Save the clean file through the visible File -> Save As dialog.
    d.save_as(pkt)
    d.sleep(1.5)
    d.record_canvas_hold(1.0)


def build(pkt: pathlib.Path, record: pathlib.Path | None,
          fresh_launch: bool = True, start_record: bool = True) -> None:
    if fresh_launch:
        d.launch_pt(clean=True)
    # Remove stale recording target before starting the one-take capture.
    if record is not None and start_record:
        pathlib.Path(record).unlink(missing_ok=True)
        d.start_recording(record)
    try:
        _build_steps(pkt)
    finally:
        if record is not None and start_record:
            try:
                d.stop_recording(record)
            except Exception as exc:  # noqa: BLE001
                d.log(f"stop_recording cleanup failed: {exc}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkt", type=pathlib.Path, required=True)
    ap.add_argument("--record", type=pathlib.Path)
    ap.add_argument("--reuse-launch", action="store_true",
                    help="do not relaunch fresh (for debugging only)")
    args = ap.parse_args(argv)
    build(args.pkt, args.record, fresh_launch=not args.reuse_launch)
    print(f"CASE1_BUILD_OK pkt={args.pkt} record={args.record}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
