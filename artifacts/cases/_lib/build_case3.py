#!/usr/bin/env python3
"""Clean-rebuild Case 3 (WPA2-Personal, wrong PSK) from a blank PT canvas.

All device creation, cabling, configuration, association, ping and Save As
are performed through real X11 input (XTest) on the live Packet Tracer
9.0.1 GUI. AT-SPI is used read-only for element locations.

Usage:
    build_case3.py --pkt OUT.pkt [--record OUT.mp4]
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

SSID = "HOME-WIFI-1151"
PASSPHRASE = "homepass1151"
WRONG_PASSPHRASE = "wrongpass1151"
ROUTER_MODEL = "HomeRouter-PT-AC"


def _build_steps(pkt: pathlib.Path) -> None:
    # Show the blank canvas explicitly on camera via File -> New, then turn
    # on Simulation mode before any operation (ICMP packets stay visible).
    d.ensure_blank_via_file_new()
    d.enable_simulation_mode()
    d.disable_simulation_stp_filter()
    d.set_play_speed(78.0)
    d.log(f"play speed set to {d.get_play_speed()}")
    d.debug_shot("01-sim-on")
    d.record_canvas_hold(1.5)

    # 1. Drag three devices from the palette (kept on the left side of the
    # canvas so the device window never covers the simulated topology).
    d.add_device(ROUTER_MODEL, 230, 340, category="Network Devices",
                 subcategory="Wireless Devices")
    d.sleep(0.5)
    d.add_device("Laptop-PT", 230, 640, category="End Devices")
    d.sleep(0.5)
    d.add_device("Server-PT", 520, 340, category="End Devices")
    d.record_canvas_hold(0.8)

    # 2. Cable HomeRouter GigabitEthernet1 <-> HomeServer FastEthernet0.
    d.connect_router_lan_to_server((228, 340), (519, 340))
    d.sleep(0.8)

    # 3. Router: same Home configuration as Case2 (correct router PSK).
    d.open_device(228, 340)
    d.configure_home_router("HomeRouter", SSID, PASSPHRASE,
                            "192.168.10.1", 11)
    d.sleep(1.2)
    d.close_device()
    d.sleep(0.5)

    # 4. Server: static 192.168.10.2/24 gateway .1 (router is DHCP server).
    d.open_device(519, 340)
    d.configure_server_static("HomeServer", "192.168.10.2",
                              "255.255.255.0", "192.168.10.1")
    d.sleep(1.2)
    d.close_device()
    d.sleep(0.5)

    # 5. Laptop: install WPC300N, join HOME-WIFI-1151 with the WRONG PSK.
    d.open_device(229, 640)
    d.laptop_swap_wireless("HomeLaptop")
    d.sleep(0.5)
    d.configure_laptop_wireless("HomeLaptop", SSID, security="psk",
                                passphrase=WRONG_PASSPHRASE)
    d.sleep(1.2)
    d.close_device()
    d.sleep(0.5)

    # 6. Play the failed association attempt on camera.
    d.log("playing failed-association simulation events...")
    d.sim_play_until_drained(timeout=400.0, tag="assoc-fail")
    d.log(f"failed-association playback drained at {d.sim_captured_seconds()} s")
    d.debug_shot("04-sim-drained")
    d.record_canvas_hold(1.0)

    # 7. Renew DHCP in Simulation mode; no valid lease is offered because the
    # client cannot associate. Play any queued frames to completion.
    d.log("renewing DHCP lease in Simulation mode (expected failure)...")
    d.open_device(220, 630)
    d.open_command_prompt()
    d.xt.type_text("ipconfig /renew")
    d.xt.key("ENTER")
    d.sleep(0.8)
    d.debug_shot("05-renew-queued")
    d.sim_play_until_drained(timeout=420.0, tag="renew-fail")
    d.log(f"failed renew playback drained at {d.sim_captured_seconds()} s")
    d.debug_shot("06-renew-drained")
    d.raise_device_window()
    d.sleep(0.5)
    d.debug_shot("06b-renew-raised")
    # Show the failure state: DHCP request failed and ipconfig reports a
    # 169.254.x.x APIPA address with 0.0.0.0 gateway.
    d.xt.type_text("ipconfig")
    d.xt.key("ENTER")
    d.sleep(0.8)
    d.debug_shot("06c-ipconfig")
    d.record_canvas_hold(3.5)
    d.close_desktop_app()
    d.sleep(0.5)

    # 8. Link Information must show No association / Adapter is Inactive.
    # (The More Info button does not exist in the unassociated state.)
    d.open_pc_wireless()
    d.sleep(2.0)
    d.debug_shot("07-link-info")
    d.record_canvas_hold(3.0)
    d.close_pc_wireless()
    d.sleep(0.5)

    # 9. Ping in Simulation mode: all four echoes must time out.
    d.send_ping_command("192.168.10.2")
    d.sim_play_until_drained(timeout=360.0, tag="ping-fail")
    d.log(f"failed ping simulation drained at {d.sim_captured_seconds()} s")
    d.debug_shot("09-ping-settled")
    d.raise_device_window()
    d.sleep(0.5)
    d.debug_shot("09b-ping-raised")
    d.record_canvas_hold(3.5)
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
    print(f"CASE3_BUILD_OK pkt={args.pkt} record={args.record}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
