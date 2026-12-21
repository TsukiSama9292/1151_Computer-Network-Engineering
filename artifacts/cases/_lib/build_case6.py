#!/usr/bin/env python3
"""Clean-rebuild Case 6 (Enterprise wrong password) from a blank canvas.

Same Enterprise stack as Case 4; the laptop attempts alice with the
WRONG password (wrongpass1151), RADIUS rejects it, no association, no
lease, ping times out. Evidence is captured in realtime first and the
clean .pkt is saved before the optional Simulation Access-Reject
attempt, because PT may freeze the GUI on wrong-password retry.

All device creation, cabling, WLC/switch/server/LAP/laptop configuration,
association evidence and Save As are performed through real X11 input
(XTest) on the live Packet Tracer 9.0.1 GUI. AT-SPI is read-only lookup.

Design (approved D-ENT-1 option A): WLC 2504 + LAP 3702i + Catalyst 3560 +
RADIUS Server-PT + Laptop. Switch Fa0/1 & Fa0/3 trunks (native VLAN100,
allowed 30,100), Fa0/5 access VLAN20. Runtime VLAN30 lease is served by
the switch `ip dhcp pool VLAN30`; the WLC internal pool is configured
best-effort through its Web GUI and the saved .pkt is verified by
verify_clean_case.py (which reports honestly if PT drops the scope).

Usage:
    build_case6.py --pkt OUT.pkt [--record OUT.mp4]
    # Afterwards run repair_enterprise_pkt.py (disclosed offline repair
    # for the WLC pool / LAP primary fields PT's GUI cannot persist).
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

SSID = "ENT-WIFI-1151"
SECRET = "radius1151"
WLC_POS = (150, 300)
SERVER_POS = (520, 300)
LAP_POS = (300, 450)
SWITCH_POS = (380, 470)
LAPTOP_POS = (230, 660)

SWITCH_LINES = [
    "enable",
    "configure terminal",
    "hostname EntSwitch",
    "ip routing",
    "ip dhcp excluded-address 192.168.100.1 192.168.100.10",
    "ip dhcp excluded-address 192.168.30.1 192.168.30.9",
    "ip dhcp pool MGMT",
    "network 192.168.100.0 255.255.255.0",
    "default-router 192.168.100.1",
    "ip dhcp pool VLAN30",
    "network 192.168.30.0 255.255.255.0",
    "default-router 192.168.30.1",
    "interface Vlan20",
    "ip address 172.31.1.1 255.255.255.0",
    "no shutdown",
    "interface Vlan30",
    "ip address 192.168.30.1 255.255.255.0",
    "no shutdown",
    "interface Vlan100",
    "ip address 192.168.100.1 255.255.255.0",
    "no shutdown",
    "interface FastEthernet0/1",
    "switchport trunk encapsulation dot1q",
    "switchport mode trunk",
    "switchport trunk native vlan 100",
    "switchport trunk allowed vlan 30,100",
    "no shutdown",
    "interface FastEthernet0/3",
    "switchport trunk encapsulation dot1q",
    "switchport mode trunk",
    "switchport trunk native vlan 100",
    "switchport trunk allowed vlan 30,100",
    "no shutdown",
    "interface FastEthernet0/5",
    "switchport mode access",
    "switchport access vlan 20",
    "no shutdown",
    "end",
]


def _build_steps(pkt: pathlib.Path) -> None:
    d.ensure_blank_via_file_new()
    d.record_canvas_hold(1.5)

    # 1. Drag the five Enterprise devices from the palette.
    d.add_device("WLC-2504", *WLC_POS, category="Network Devices",
                 subcategory="Wireless Devices")
    d.sleep(0.5)
    d.add_device("3702i", *LAP_POS, category="Network Devices",
                 subcategory="Wireless Devices")
    d.sleep(0.5)
    d.add_device("3560-24PS", *SWITCH_POS, category="Network Devices",
                 subcategory="Switches")
    d.sleep(0.5)
    d.add_device("Server-PT", *SERVER_POS, category="End Devices")
    d.sleep(0.5)
    d.add_device("Laptop-PT", *LAPTOP_POS, category="End Devices")
    d.record_canvas_hold(1.0)

    # 2. Cable: WLC Gig1-Fa0/1, LAP Gig0-Fa0/3, Server Fa0-Fa0/5.
    # Displayed menu rows (Console=0; occupied Fa ports drop out):
    # Fa0/1 -> row 1, then Fa0/3 -> row 2, then Fa0/5 -> row 3.
    d.connect_to_switch_port(WLC_POS, SWITCH_POS, 1)
    d.sleep(0.8)
    d.connect_to_switch_port(LAP_POS, SWITCH_POS, 2)
    d.sleep(0.8)
    d.connect_to_switch_port(SERVER_POS, SWITCH_POS, 3)
    d.record_canvas_hold(1.0)

    # 3. RADIUS server: static IP, AAA service (client + alice/bob users).
    d.open_device(*SERVER_POS)
    d.configure_server_static("EntServer", "172.31.1.254", "255.255.255.0",
                              "172.31.1.1")
    d.sleep(1.0)
    d.configure_server_aaa("WLC-1151", "192.168.100.2", SECRET, "1812",
                           {"alice": "alicepass1151",
                            "bob": "bobpass1151"})
    d.record_canvas_hold(1.5)
    d.close_device()
    d.sleep(0.5)

    # 4. Catalyst 3560: VLANs/SVIs/DHCP pools/trunks via CLI.
    d.open_device(*SWITCH_POS)
    d.rename_device_config("EntSwitch")
    d.configure_switch_cli(SWITCH_LINES)
    d.record_canvas_hold(1.5)
    d.close_device()
    d.sleep(0.5)

    # 5. WLC: device-config management address, then browser wizard.
    d.open_device(*WLC_POS)
    d.rename_device_config("EntWLC")
    d.set_wlc_device_management("192.168.100.2", "192.168.100.1")
    d.close_device()
    d.sleep(0.5)
    d.open_device(*SERVER_POS)
    d.open_server_web_browser()
    d.wlc_wizard("WLC-1151", "192.168.100.2", "255.255.255.0",
                 "192.168.100.1", SSID, "172.31.1.254", SECRET,
                 "admin", "Admin1151")
    d.record_canvas_hold(1.5)
    # VLAN30 dynamic interface (+primary DHCP via switch), management
    # primary DHCP = WLC itself, WLAN interface binding + FlexConnect.
    d.wlc_create_vlan_interface("vlan30", "30", "192.168.30.2",
                                "255.255.255.0", "192.168.30.1",
                                "192.168.30.1")
    d.wlc_set_interface_primary_dhcp("management", "192.168.100.2")
    d.wlc_edit_wlan_to_interface("vlan30")
    d.wlc_dhcp_scope_attempt("Vlan30", "192.168.30.10", "192.168.30.20",
                             "192.168.30.0", "255.255.255.0", "192.168.30.1")
    d.wlc_save_configuration()
    d.record_canvas_hold(2.0)

    # 6. LAP: primary controller + Gig0 DHCP, then wait for registration.
    d.close_device()
    d.sleep(0.5)
    d.open_device(*LAP_POS)
    d.configure_lap("EntLAP", "192.168.100.2")
    d.record_canvas_hold(1.5)
    d.close_device()
    d.log("waiting for LAP registration (CAPWAP)...")
    d.sleep(90.0)

    # 7. On-camera Monitor > Access Points registration evidence.
    d.open_device(*SERVER_POS)
    d.open_server_web_browser()
    d.wlc_login_if_needed()
    d.wlc_monitor_access_points()
    d.record_canvas_hold(3.5)
    d.close_desktop_app()
    d.close_device()
    d.sleep(0.5)

    # 8. Laptop: WPC300N + WPA2-Enterprise profile for alice.
    d.open_device(*LAPTOP_POS)
    d.laptop_swap_wireless("EntLaptopA")
    d.sleep(0.5)
    d.configure_laptop_wireless("EntLaptopA", SSID, security="eap",
                                eap_user="alice",
                                eap_password="wrongpass1151")
    d.record_canvas_hold(1.5)
    d.close_device()
    d.log("waiting for RADIUS rejection (wrong password)...")
    d.sleep(20.0)

    # 9. Evidence in realtime BEFORE any Simulation attempt (PT may
    # freeze on wrong-password retry): No association, APIPA, ping loss.
    d.open_device(*LAPTOP_POS)
    d.open_pc_wireless()
    d.sleep(2.0)
    d.debug_shot("case6-link-info")
    d.record_canvas_hold(3.0)
    d.close_pc_wireless()
    d.sleep(0.5)
    d.open_command_prompt()
    d.xt.type_text("ipconfig /renew")
    d.xt.key("ENTER")
    d.sleep(8.0)
    d.xt.type_text("ipconfig")
    d.xt.key("ENTER")
    d.sleep(2.0)
    d.debug_shot("case6-ipconfig")
    d.record_canvas_hold(3.0)
    d.xt.type_text("ping 172.31.1.254")
    d.xt.key("ENTER")
    d.sleep(18.0)
    d.raise_device_window()
    d.debug_shot("case6-ping")
    d.record_canvas_hold(3.5)
    d.close_desktop_app()
    d.close_device()
    d.sleep(0.5)

    # 10. Save the clean file BEFORE the Simulation attempt, so a GUI
    # freeze during wrong-password retry cannot lose the deliverable.
    d.save_as(pkt)
    d.sleep(1.5)
    d.record_canvas_hold(1.0)

    # 11. Optional Simulation Access-Reject attempt (supporting evidence
    # only; No-association + APIPA + ping loss above govern the result).
    try:
        d.enable_simulation_mode()
        d.sleep(1.0)
        d.disable_simulation_stp_filter()
        d.set_play_speed(78.0)
        d.sim_play()
        d.sleep(25.0)
        d.sim_pause_now()
        d.record_canvas_hold(2.0)
    except Exception as exc:  # noqa: BLE001
        d.log(f"simulation capture skipped: {exc}")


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
    print(f"CASE6_BUILD_OK pkt={args.pkt} record={args.record}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
