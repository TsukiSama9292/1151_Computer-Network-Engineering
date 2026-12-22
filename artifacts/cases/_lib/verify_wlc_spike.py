#!/usr/bin/env python3
"""Ticket 02 WLC spike verification via saved .pkt decode (primary seam).

Expected values are literals from spec.md Implementation Decisions
(canonical demo values + addressing intent), independent of the build:
SSID ENT-WIFI-1151, shared secret radius1151, alice/alicepass1151,
management 192.168.100.0/24, wireless VLAN30 192.168.30.0/24,
RADIUS server 172.31.1.254/24.

File-side checks (this script):
 1. WLC management interface IP in 192.168.100.0/24
 2. WLC dynamic/VLAN30 interface IP in 192.168.30.0/24 with DHCP pool
    network 192.168.30.0 and enabled server
 3. WLC WLAN_CONFIG for SSID ENT-WIFI-1151 has AUTHEN_TYPE=5
    (WPA2-EAP) and ENCRYPT_TYPE=4 (AES)
 4. WLC RADIUS_SERVERS contains 172.31.1.254 with secret radius1151
 5. LAP registered: WLC APS non-empty and LAP PRIMARY_AC set (not 0.0.0.0)
 6. Server0 IP 172.31.1.254, AAA user alice/alicepass1151, ACS client
    HOST_IP == WLC management IP with KEY radius1151
 7. Laptop0 wireless profile: SSID ENT-WIFI-1151, WPA_EAP_USERID alice,
    DHCP_ENABLED=1 (a saved DHCP lease IP_ADDRESS is acceptable)
 8. Topology: exactly the 5 visible devices (plus PT's inherent
    Power Distribution Device0) and 3 links, all into the switch

Runtime criteria (association, obtained VLAN30 address, ping) are NOT
provable from the file; they require on-screen LinkInfo/ping evidence
captured during the spike run and reviewed by a human/agent. This
script prints them as MANUAL lines; exit code covers file checks only.

Usage: verify_wlc_spike.py [pkt_path]   Exit 0 = PASS, 1 = FAIL.
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

try:
    from wifi_security.paths import PT9_PY as PT9
except ImportError:  # 未安裝套件時（系統 python 直接跑舊位置腳本）fallback，03 票遷移後移除
    PT9 = pathlib.Path(os.environ.get(
        "PT9_PY", str(pathlib.Path(__file__).resolve().parents[3]
                      / "third_party" / "packet-tracer-pkt-format" / "pt9.py")))
DEFAULT_PKT = pathlib.Path.home() / "pt/saves/spike-wlc822-topo.pkt"

SSID = "ENT-WIFI-1151"
SECRET = "radius1151"
ALICE = "alice"
ALICE_PW = "alicepass1151"
RADIUS_IP = "172.31.1.254"
MGMT_PREFIX = "192.168.100."
VLAN30_PREFIX = "192.168.30."


def decode(pkt):
    with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as f:
        out = f.name
    r = subprocess.run(["python3", str(PT9), "decode", str(pkt), "-o", out],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"pt9 decode failed: {r.stderr[-400:]}")
    return pathlib.Path(out).read_text(errors="ignore")


def devices(text):
    devs, ref2name = {}, {}
    for blk in re.findall(r"<DEVICE>(.*?)</DEVICE>", text, flags=re.S):
        nm = re.search(r"<NAME[^>]*>([^<]*)</NAME>", blk)
        rf = re.search(r"<SAVE_REF_ID>([^<]+)</SAVE_REF_ID>", blk)
        if nm:
            devs[nm.group(1)] = blk
            if rf:
                ref2name[rf.group(1)] = nm.group(1)
    return devs, ref2name


def links(text, ref2name):
    out = []
    for lb in re.findall(r"<LINK>(.*?)</LINK>", text, flags=re.S):
        frm = re.search(r"<FROM>([^<]+)</FROM>\s*<PORT>([^<]*)</PORT>", lb, flags=re.S)
        to = re.search(r"<TO>([^<]+)</TO>\s*<PORT>([^<]*)</PORT>", lb, flags=re.S)
        if frm and to:
            out.append((ref2name.get(frm.group(1), frm.group(1)), frm.group(2),
                        ref2name.get(to.group(1), to.group(1)), to.group(2)))
    return out


def first_tag(blk, tag):
    m = re.search(rf"<{tag}>([^<]*)</{tag}>", blk)
    return m.group(1).strip() if m else ""


def section(blk, tag):
    m = re.search(rf"<{tag}>(.*?)</{tag}>", blk, flags=re.S)
    return m.group(1) if m else ""


def main():
    pkt = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PKT
    text = decode(pkt)
    devs, ref2name = devices(text)
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok, detail))
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))

    visible = {d for d in devs if d != "Power Distribution Device0"}
    check("device set is exactly the 5 spike devices",
          visible == {"Server0", "Laptop0", "Light Weight Access Point0",
                      "Multilayer Switch1", "Wireless LAN Controller1"},
          f"got {sorted(visible)}")

    wlc = devs.get("Wireless LAN Controller1", "")
    lap_ap = devs.get("Light Weight Access Point0", "")
    srv = devs.get("Server0", "")
    laptop = devs.get("Laptop0", "")

    ifaces = re.findall(r"<PORT>(.*?)</PORT>", section(wlc, "WLC_INTERFACES"), flags=re.S)
    mgmt_ip = ""
    vlan30_ip = ""
    for p in ifaces:
        nm, ip, vlan = first_tag(p, "NAME"), first_tag(p, "IP"), first_tag(p, "VLAN_NUMBER")
        if nm == "management":
            mgmt_ip = ip
        if vlan == "30" and ip:
            vlan30_ip = ip
    check("WLC management IP in 192.168.100.0/24",
          mgmt_ip.startswith(MGMT_PREFIX), f"mgmt={mgmt_ip or '(none)'}")
    check("WLC VLAN30 interface IP in 192.168.30.0/24",
          vlan30_ip.startswith(VLAN30_PREFIX), f"vlan30={vlan30_ip or '(none)'}")

    dhcp_sec = section(wlc, "DHCP_SERVERS")
    pool_ok = bool(re.search(r"<NAME>[Vv]lan30</NAME>", dhcp_sec)) and \
        bool(re.search(r"<ENABLED>1</ENABLED>", dhcp_sec)) and \
        bool(re.search(r"<NETWORK>192\.168\.30\.0</NETWORK>", dhcp_sec))
    check("WLC DHCP pool enabled for 192.168.30.0/24 (Vlan30 associated port)", pool_ok)

    capwap = section(wlc, "CAPWAP_AC")
    wlans = section(capwap, "WLANS")
    wlan_ok = any(f"<SSID>{SSID}</SSID>" in b and "<AUTHEN_TYPE>5</AUTHEN_TYPE>" in b
                  and "<ENCRYPT_TYPE>4</ENCRYPT_TYPE>" in b
                  for b in re.findall(r"<WLAN_CONFIG>(.*?)</WLAN_CONFIG>", wlans, flags=re.S))
    check("WLC WLAN ENT-WIFI-1151 WPA2-EAP/AES exists", wlan_ok,
          f"WLANS={re.sub(r'\\s+', ' ', wlans)[:160]}")

    radius_sec = section(capwap, "RADIUS_SERVERS")
    check("WLC RADIUS server 172.31.1.254 secret radius1151",
          RADIUS_IP in radius_sec and SECRET in radius_sec,
          f"RADIUS_SERVERS={re.sub(r'\\s+', ' ', radius_sec)[:200]}")

    aps = section(capwap, "APS")
    lap_ac = first_tag(section(lap_ap, "CAPWAP"), "PRIMARY_AC")
    check("LAP registered (WLC APS entry + LAP PRIMARY_AC set)",
          bool(aps.strip()) and lap_ac not in ("", "0.0.0.0"),
          f"APS={re.sub(r'\\s+', ' ', aps)[:120]!r} PRIMARY_AC={lap_ac}")

    # Server FastEthernet port IP is the first <IP> in its PORTS section
    ports_m = re.search(r"<PORT>.*?<IP>([^<]*)</IP>", srv, flags=re.S)
    srv_ip = ports_m.group(1).strip() if ports_m else ""
    check("Server0 IP is 172.31.1.254", srv_ip == RADIUS_IP, f"got {srv_ip}")
    check("Server AAA user alice/alicepass1151",
          f"<NAME>{ALICE}</NAME>" in srv and f"<PASSWORD>{ALICE_PW}</PASSWORD>" in srv)
    check("Server ACS client trusts WLC mgmt IP with key radius1151",
          f"<HOST_IP>{mgmt_ip}</HOST_IP>" in srv and f"<KEY>{SECRET}</KEY>" in srv,
          f"WLC mgmt={mgmt_ip or '(unset)'}")

    prof = ""
    for m in re.finditer(r"<WIRELESS_PROFILE>(.*?)</WIRELESS_PROFILE>", laptop, flags=re.S):
        if f"<SSID>{SSID}</SSID>" in m.group(1):
            prof = m.group(1)
            break
    check("Laptop wireless profile SSID ENT-WIFI-1151 + alice + DHCP",
          bool(prof) and f"<WPA_EAP_USERID>{ALICE}</WPA_EAP_USERID>" in prof
          and "<DHCP_ENABLED>1</DHCP_ENABLED>" in prof,
          f"profile={'found' if prof else 'absent'}")

    lnk = links(text, ref2name)
    by_pair = {frozenset([a, c]): (b, d) for a, b, c, d in lnk}
    topo_ok = len(lnk) == 3 and all(
        frozenset([x, "Multilayer Switch1"]) in by_pair for x in
        ["Wireless LAN Controller1", "Light Weight Access Point0", "Server0"])
    check("topology: WLC/LAP/Server each linked to switch, exactly 3 links",
          topo_ok, f"links={lnk}")

    print("MANUAL  runtime: alice associated via ENT-WIFI-1151 (LinkInfo screenshot)")
    print("MANUAL  runtime: laptop obtained 192.168.30.x address (LinkInfo/IP screenshot)")
    print("MANUAL  runtime: ping to RADIUS/server replies x4 (Command Prompt screenshot)")

    ok = all(r[1] for r in results)
    print(f"verify_wlc_spike: {'PASS' if ok else 'FAIL'} "
          f"({sum(r[1] for r in results)}/{len(results)} file checks)")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # exit contract: 1 on any failure, no traceback-only runs
        print(f"FAIL: verify_wlc_spike aborted: {e}")
        sys.exit(1)
