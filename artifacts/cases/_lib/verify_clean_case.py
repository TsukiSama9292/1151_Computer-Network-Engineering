#!/usr/bin/env python3
"""Primary .pkt verification for clean-rebuild case chapters (Cases 1-6).

Decodes the saved .pkt with the Packet Tracer 9 reader (pt9.py) and checks
that the file contains only the case's own visible devices and links, the
expected wireless security, addressing, DHCP pool and client result.

Usage:
    verify_clean_case.py <case1|..|case6> <file.pkt> [--keep-xml OUT.xml]
Exit 0 = all checks PASS, 1 = any check FAIL / decode error.
The built-in Power Distribution Device0 template is ignored (PT always
inserts it; clean is defined by user-placed Logical-workspace devices).
"""
from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

try:
    from wifi_security.paths import PT9_PY as PT9
except ImportError:  # 未安裝套件時（系統 python 直接跑舊位置腳本）fallback，03 票遷移後移除
    PT9 = pathlib.Path(os.environ.get(
        "PT9_PY", str(pathlib.Path(__file__).resolve().parents[3]
                      / "third_party" / "packet-tracer-pkt-format" / "pt9.py")))
TEMPLATE_DEVICE = "Power Distribution Device0"

PERSONAL_PASSPHRASE = "homepass1151"
WRONG_PASSPHRASE = "wrongpass1151"
OPEN_SSID = "OPEN-WIFI-1151"
HOME_SSID = "HOME-WIFI-1151"
ENT_SSID = "ENT-WIFI-1151"
ENT_SECRET = "radius1151"
ENT_USERS = {"alice": "alicepass1151", "bob": "bobpass1151"}
ENT_WRONG_PASSWORD = "wrongpass1151"

ROUTER_POOL = {
    "NETWORK": "192.168.10.0",
    "MASK": "255.255.255.0",
    "DEFAULT_ROUTER": "192.168.10.1",
    "START_IP": "192.168.10.100",
    "END_IP": "192.168.10.110",
    "MAX_USERS": "11",
}

OPEN_POOL = {
    "NETWORK": "192.168.20.0",
    "MASK": "255.255.255.0",
    "DEFAULT_ROUTER": "192.168.20.1",
    "DNS_SERVER": "192.168.20.1",
    "START_IP": "192.168.20.100",
    "END_IP": "192.168.20.110",
    "MAX_USERS": "11",
}


class Checker:
    def __init__(self) -> None:
        self.failed = 0

    def check(self, cond: bool, label: str, detail: str = "") -> None:
        mark = "PASS" if cond else "FAIL"
        print(f"[{mark}] {label}" + (f" — {detail}" if detail else ""))
        if not cond:
            self.failed += 1

    def eq(self, actual, expected, label: str) -> None:
        self.check(actual == expected, label,
                   f"expected {expected!r}, got {actual!r}")

    def fail(self, label: str, detail: str) -> None:
        self.check(False, label, detail)


def decode_pkt(pkt: pathlib.Path, keep_xml: path | None) -> pathlib.Path:
    if not PT9.exists():
        raise RuntimeError(f"pt9 decoder not found: {PT9}")
    if keep_xml is not None:
        out = pathlib.Path(keep_xml).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
    else:
        fd, name = tempfile.mkstemp(prefix="clean-case-", suffix=".xml")
        os.close(fd)
        out = pathlib.Path(name)
    r = subprocess.run(["python3", str(PT9), "decode", str(pkt), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(f"pt9 decode failed: {r.stderr[-500:]}")
    return out


def parse_devices(root: ET.Element):
    devices: dict[str, ET.Element] = {}
    engines: dict[str, ET.Element] = {}
    ref_to_name: dict[str, str] = {}
    for dev in root.iter("DEVICE"):
        eng = dev.find("ENGINE")
        if eng is None:
            continue
        name = (eng.findtext("NAME") or "").strip()
        if not name or name == TEMPLATE_DEVICE:
            continue
        devices[name] = dev
        engines[name] = eng
        ref = (eng.findtext("SAVE_REF_ID") or "").strip()
        if ref:
            ref_to_name[ref] = name
    return devices, engines, ref_to_name


def parse_links(root: ET.Element, ref_to_name: dict[str, str]):
    links = []
    for link in root.iter("LINK"):
        cab = link.find("CABLE")
        if cab is None:
            continue
        ports = [p.text or "" for p in cab.findall("PORT")]
        frm = ref_to_name.get((cab.findtext("FROM") or "").strip(),
                              (cab.findtext("FROM") or "").strip())
        to = ref_to_name.get((cab.findtext("TO") or "").strip(),
                             (cab.findtext("TO") or "").strip())
        links.append({
            "from": frm,
            "to": to,
            "from_port": ports[0] if len(ports) > 0 else "",
            "to_port": ports[1] if len(ports) > 1 else "",
            "cable_type": (cab.findtext("TYPE") or "").strip(),
            "link_type": (link.findtext("TYPE") or "").strip(),
        })
    return links


def describe_links(links) -> str:
    return "; ".join(
        f"{l['from']}:{l['from_port']} <-> {l['to']}:{l['to_port']} ({l['cable_type']})"
        for l in links) or "(none)"


def port_ip(eng: ET.Element, port_name: str | None = None):
    for p in eng.iter("PORT"):
        ip = (p.findtext("IP") or "").strip()
        if not ip:
            continue
        if port_name and (p.findtext("NAME") or "").strip() != port_name:
            continue
        return (ip,
                (p.findtext("SUBNET") or "").strip(),
                (p.findtext("PORT_GATEWAY") or "").strip())
    return None


def wireless_profile(dev: ET.Element):
    return dev.find("ENGINE/WIRELESS_CLIENT/CURRENT_PROFILE/WIRELESS_PROFILE")


def current_profile_key(profile: ET.Element) -> str:
    for tag in ("KEY", "WEP_KEY", "PSK", "PASSPHRASE"):
        val = profile.findtext(tag)
        if val:
            return val.strip()
    key = profile.findtext("WEP_PROCESS/KEY")
    return (key or "").strip()


def has_wpc300n(dev: ET.Element) -> bool:
    return any((m.findtext("MODEL") or "").strip() == "Linksys-WPC300N"
               for m in dev.iter("MODULE"))


def _iface_block(text: str, name: str) -> str:
    """Slice one `interface <name>` block out of running-config text."""
    marker = f"interface {name}\n"
    i = text.find(marker)
    if i < 0:
        return ""
    j = text.find("\ninterface ", i + len(marker))
    return text[i:j if j >= 0 else len(text)]


def router_wireless(eng: ET.Element):
    # The primary 2.4G radio is the first WIRELESS_SERVER/WIRELESS_COMMON
    # (duplicated under WIRELESS_SERVERS in some saves).
    return eng.find("WIRELESS_SERVER/WIRELESS_COMMON")


def check_pool(c: Checker, eng: ET.Element, expected: dict, label: str) -> None:
    dhs = eng.find("DHCP_SERVER")
    if dhs is None:
        dhs = next(eng.iter("DHCP_SERVER"), None)
    c.check(dhs is not None, f"{label}: DHCP_SERVER present")
    if dhs is None:
        return
    c.eq((dhs.findtext("ENABLED") or "").strip(), "1", f"{label}: DHCP service enabled")
    pools = dhs.findall("POOLS/POOL") or list(dhs.iter("POOL")) or list(eng.iter("POOL"))
    c.eq(len(pools), 1, f"{label}: exactly one DHCP pool")
    if not pools:
        return
    pool = pools[0]
    for k, v in expected.items():
        c.eq((pool.findtext(k) or "").strip(), v, f"{label}: pool {k}")


def check_open_case(c: Checker, devices, engines, links) -> None:
    expected_devices = {
        "OpenAP": "AccessPoint",
        "OpenLaptop": "Laptop",
        "OpenServer": "Server",
    }
    c.eq(set(devices), set(expected_devices), "devices: only Case1 visible devices")
    for name, typ in expected_devices.items():
        eng = engines.get(name)
        if eng is not None:
            c.eq((eng.findtext("TYPE") or "").strip(), typ, f"device {name} type")

    # Link: OpenAP Port 0 <-> OpenServer FastEthernet0
    c.eq(len(links), 1, "links: exactly one cable")
    if links:
        l = links[0]
        ends = {(l["from"], l["from_port"]), (l["to"], l["to_port"])}
        c.eq(ends, {("OpenAP", "Port 0"), ("OpenServer", "FastEthernet0")},
             "link: OpenAP Port 0 <-> OpenServer FastEthernet0")
        c.eq(l["link_type"], "eCopper", "link: copper cable")
        print(f"       links actual: {describe_links(links)}")

    ap = devices.get("OpenAP")
    if ap is not None:
        wc = router_wireless(ap.find("ENGINE"))
        if wc is None:
            wc = next(ap.iter("WIRELESS_COMMON"), None)
        c.check(wc is not None, "OpenAP: wireless settings present")
        if wc is not None:
            c.eq((wc.findtext("SSID") or "").strip(), OPEN_SSID, "OpenAP: SSID")
            c.eq((wc.findtext("AUTHEN_TYPE") or "").strip(), "0", "OpenAP: authentication Disabled")
            c.eq((wc.findtext("ENCRYPT_TYPE") or "").strip(), "0", "OpenAP: encryption Disabled")

    srv = devices.get("OpenServer")
    if srv is not None:
        eng = srv.find("ENGINE")
        c.eq(port_ip(eng), ("192.168.20.1", "255.255.255.0", "192.168.20.1"),
             "OpenServer: static 192.168.20.1/24 gateway .1")
        check_pool(c, eng, OPEN_POOL, "OpenServer")

    lap = devices.get("OpenLaptop")
    if lap is not None:
        c.check(has_wpc300n(lap), "OpenLaptop: WPC300N wireless module installed")
        prof = wireless_profile(lap)
        c.check(prof is not None, "OpenLaptop: active wireless profile present")
        if prof is not None:
            c.eq((prof.findtext("SSID") or "").strip(), OPEN_SSID, "OpenLaptop: profile SSID")
            c.eq((prof.findtext("AUTHEN_TYPE") or "").strip(), "0", "OpenLaptop: auth Disabled")
            c.eq((prof.findtext("ENCRYPT_TYPE") or "").strip(), "0", "OpenLaptop: enc Disabled")
            c.eq((prof.findtext("DHCP_ENABLED") or "").strip(), "1", "OpenLaptop: DHCP enabled")
            ip = (prof.findtext("IP_ADDRESS") or "").strip()
            c.check(ip.startswith("192.168.20.") and ip.split(".")[-1].isdigit()
                    and 100 <= int(ip.split(".")[-1]) <= 110,
                    "OpenLaptop: obtained 192.168.20.100-110", f"got {ip!r}")


def check_personal_case(c: Checker, devices, engines, links,
                        expect_psk: str, success: bool) -> None:
    case_name = "Case2" if success else "Case3"
    expected_devices = {
        "HomeRouter": "WirelessRouterNewGeneration",
        "HomeLaptop": "Laptop",
        "HomeServer": "Server",
    }
    c.eq(set(devices), set(expected_devices), f"devices: only {case_name} visible devices")
    for name, typ in expected_devices.items():
        eng = engines.get(name)
        if eng is not None:
            c.eq((eng.findtext("TYPE") or "").strip(), typ, f"device {name} type")

    c.eq(len(links), 1, "links: exactly one cable")
    if links:
        l = links[0]
        ends = {(l["from"], l["from_port"]), (l["to"], l["to_port"])}
        expected_ends = {("HomeServer", "FastEthernet0"),
                         ("HomeRouter", "GigabitEthernet 1")}
        c.eq(ends, expected_ends,
             "link: HomeServer FastEthernet0 <-> HomeRouter GigabitEthernet 1")
        print(f"       links actual: {describe_links(links)}")

    router = devices.get("HomeRouter")
    if router is not None:
        eng = router.find("ENGINE")
        c.eq((eng.findtext("LAN_IP_ADDRESS") or "").strip(), "192.168.10.1",
             "HomeRouter: LAN IP 192.168.10.1")
        wc = router_wireless(eng)
        c.check(wc is not None, "HomeRouter: 2.4G wireless settings present")
        if wc is not None:
            c.eq((wc.findtext("SSID") or "").strip(), HOME_SSID, "HomeRouter: SSID")
            c.eq((wc.findtext("AUTHEN_TYPE") or "").strip(), "4",
                 "HomeRouter: WPA2-PSK authentication")
            c.eq((wc.findtext("ENCRYPT_TYPE") or "").strip(), "4", "HomeRouter: AES encryption")
            c.eq((wc.findtext("WEP_PROCESS/KEY") or "").strip(), PERSONAL_PASSPHRASE,
                 "HomeRouter: correct PSK passphrase")
            c.eq((wc.findtext("WEP_PROCESS/ENCRYPTION") or "").strip(), "4",
                 "HomeRouter: WEP_PROCESS encryption AES")
        check_pool(c, eng, ROUTER_POOL, "HomeRouter")

    srv = devices.get("HomeServer")
    if srv is not None:
        eng = srv.find("ENGINE")
        c.eq(port_ip(eng), ("192.168.10.2", "255.255.255.0", "192.168.10.1"),
             "HomeServer: static 192.168.10.2/24 gateway .1")
        dhs = eng.find("DHCP_SERVER")
        if dhs is None:
            dhs = next(eng.iter("DHCP_SERVER"), None)
        if dhs is not None:
            c.eq((dhs.findtext("ENABLED") or "0").strip(), "0",
                 "HomeServer: DHCP service off (router is DHCP server)")

    lap = devices.get("HomeLaptop")
    if lap is not None:
        c.check(has_wpc300n(lap), "HomeLaptop: WPC300N wireless module installed")
        prof = wireless_profile(lap)
        c.check(prof is not None, "HomeLaptop: active wireless profile present")
        if prof is not None:
            c.eq((prof.findtext("SSID") or "").strip(), HOME_SSID, "HomeLaptop: profile SSID")
            c.eq((prof.findtext("AUTHEN_TYPE") or "").strip(), "4",
                 "HomeLaptop: WPA2-PSK authentication")
            c.eq((prof.findtext("ENCRYPT_TYPE") or "").strip(), "4",
                 "HomeLaptop: AES encryption")
            c.eq(current_profile_key(prof), expect_psk,
                 "HomeLaptop: configured passphrase")
            c.eq((prof.findtext("DHCP_ENABLED") or "").strip(), "1",
                 "HomeLaptop: DHCP enabled")
            ip = (prof.findtext("IP_ADDRESS") or "").strip()
            if success:
                ok = (ip.startswith("192.168.10.")
                      and ip.split(".")[-1].isdigit()
                      and 100 <= int(ip.split(".")[-1]) <= 110)
                c.check(ok, "HomeLaptop: obtained 192.168.10.100-110", f"got {ip!r}")
            else:
                mask = (prof.findtext("SUBNET_MASK") or "").strip()
                ok = ip.startswith("169.254.") and not ip.startswith("192.168.10.")
                c.check(ok, "HomeLaptop: APIPA 169.254.x.x address, no valid lease (wrong PSK)",
                        f"got ip={ip!r} mask={mask!r}")


def check_enterprise_case(c: Checker, devices, engines, links,
                         eap_user: str = "alice", eap_password: str = "alicepass1151",
                         success: bool = True, case_name: str = "Case4") -> None:
    expected_devices = {
        "EntWLC": "WirelessLanController",
        "EntLAP": "LightWeightAccessPoint",
        "EntSwitch": "MultiLayerSwitch",
        "EntServer": "Server",
        "EntLaptopA": "Laptop",
    }
    c.eq(set(devices), set(expected_devices),
         f"devices: only {case_name} visible devices")
    for name, typ in expected_devices.items():
        eng = engines.get(name)
        if eng is not None:
            c.eq((eng.findtext("TYPE") or "").strip(), typ, f"device {name} type")

    c.eq(len(links), 3, "links: exactly three cables")
    if links:
        ends = {(l["from"], l["from_port"]) for l in links} | \
               {(l["to"], l["to_port"]) for l in links}
        c.eq(ends, {("EntWLC", "GigabitEthernet1"),
                    ("EntLAP", "GigabitEthernet0"),
                    ("EntServer", "FastEthernet0"),
                    ("EntSwitch", "FastEthernet0/1"),
                    ("EntSwitch", "FastEthernet0/3"),
                    ("EntSwitch", "FastEthernet0/5")},
             "links: WLC Gig1-Fa0/1, LAP Gig0-Fa0/3, Server Fa0-Fa0/5")
        c.check(all(l["cable_type"] == "eStraightThrough" for l in links),
                "links: straight-through cables")
        print(f"       links actual: {describe_links(links)}")

    wlc = engines.get("EntWLC")
    if wlc is not None:
        wi = wlc.find("WLC_INTERFACES")
        ifaces = {}
        if wi is not None:
            for p in wi.findall("PORT"):
                ifaces[(p.findtext("NAME") or "").strip()] = p
        exp_ifaces = {
            "management": {"IP": "192.168.100.2", "SUBNET": "255.255.255.0",
                           "PORT_GATEWAY": "192.168.100.1",
                           "VLAN_NUMBER": "0", "PHYSICAL_PORT_NUMBER": "1",
                           "DHCP_SERVER_IP": "192.168.100.2"},
            "vlan30": {"IP": "192.168.30.2", "SUBNET": "255.255.255.0",
                       "PORT_GATEWAY": "192.168.30.1", "VLAN_NUMBER": "30",
                       "PHYSICAL_PORT_NUMBER": "1",
                       "DHCP_SERVER_IP": "192.168.30.1"},
        }
        for iname, fields in exp_ifaces.items():
            p = ifaces.get(iname)
            c.check(p is not None, f"WLC interface {iname} present")
            if p is not None:
                for k, v in fields.items():
                    c.eq((p.findtext(k) or "").strip(), v,
                         f"WLC interface {iname}: {k}")
        dhs = wlc.find("DHCP_SERVERS")
        if dhs is None:
            dhs = next(wlc.iter("DHCP_SERVERS"), None)
        pool = None
        enabled = ""
        if dhs is not None:
            ds = dhs.find("ASSOCIATED_PORTS/ASSOCIATED_PORT/DHCP_SERVER")
            if ds is not None:
                enabled = (ds.findtext("ENABLED") or "").strip()
                pool = ds.find("POOLS/POOL")
        c.eq(enabled, "1", "WLC internal DHCP server enabled")
        c.check(pool is not None, "WLC internal DHCP pool present")
        if pool is not None:
            for k, v in {"NAME": "Vlan30", "NETWORK": "192.168.30.0",
                         "MASK": "255.255.255.0",
                         "DEFAULT_ROUTER": "192.168.30.1",
                         "START_IP": "192.168.30.10",
                         "END_IP": "192.168.30.20"}.items():
                c.eq((pool.findtext(k) or "").strip(), v, f"WLC pool {k}")
        wlan = None
        for w in wlc.iter("WLAN_CONFIG"):
            if (w.findtext("SSID") or "").strip() == ENT_SSID:
                wlan = w
                break
        c.check(wlan is not None, "WLC: ENT WLAN present")
        if wlan is not None:
            for k, v in {"AUTHEN_TYPE": "5", "ENCRYPT_TYPE": "4", "VLAN": "30",
                         "INTERFACE_NAME": "vlan30", "WLAN_SWITCH_MODE": "0",
                         "WLAN_AUTHEN_MODE": "0", "RADIUS_IP": "172.31.1.254",
                         "RADIUS_PORT": "1812", "RADIUS_SECRET": ENT_SECRET}.items():
                c.eq((wlan.findtext(k) or "").strip(), v, f"WLC WLAN {k}")
        radii = []
        for r in wlc.iter("ACS_SERVER_INFO"):
            radii.append({t: (r.findtext(t) or "").strip()
                          for t in ("IP", "PORT", "KEY")})
        c.check({"IP": "172.31.1.254", "PORT": "1812", "KEY": ENT_SECRET} in radii,
                "WLC RADIUS server 172.31.1.254:1812 shared secret", f"got {radii}")

    lap_eng = engines.get("EntLAP")
    if lap_eng is not None:
        prim = [(e.text or "").strip() for e in lap_eng.iter("PRIMARY_AC")]
        c.eq(prim[0] if prim else "", "192.168.100.2", "LAP Primary Controller")
        ge_dhcp = ""
        for p in lap_eng.iter("PORT"):
            if (p.findtext("TYPE") or "").strip() == "eCopperGigabitEthernet":
                ge_dhcp = (p.findtext("PORT_DHCP_ENABLE") or "").strip()
                break
        c.eq(ge_dhcp, "true", "LAP GigabitEthernet0 DHCP enabled")

    sw_eng = engines.get("EntSwitch")
    if sw_eng is not None:
        cfg = "\n".join((e.text or "").strip() for e in sw_eng.iter("LINE"))
        for needle in ("hostname EntSwitch",
                       "ip dhcp excluded-address 192.168.100.1 192.168.100.10",
                       "ip dhcp excluded-address 192.168.30.1 192.168.30.9",
                       "ip dhcp pool MGMT",
                       "network 192.168.100.0 255.255.255.0",
                       "default-router 192.168.100.1",
                       "ip dhcp pool VLAN30",
                       "network 192.168.30.0 255.255.255.0",
                       "default-router 192.168.30.1",
                       "ip routing"):
            c.check(needle in cfg, f"EntSwitch config: {needle}")
        for svi, ip in (("Vlan20", "172.31.1.1"), ("Vlan30", "192.168.30.1"),
                        ("Vlan100", "192.168.100.1")):
            c.check(f"ip address {ip} 255.255.255.0" in _iface_block(cfg, svi),
                    f"EntSwitch SVI {svi} {ip}")
        for port in ("FastEthernet0/1", "FastEthernet0/3"):
            blk = _iface_block(cfg, port)
            c.check("switchport mode trunk" in blk
                    and "switchport trunk native vlan 100" in blk
                    and "switchport trunk allowed vlan 30,100" in blk,
                    f"EntSwitch {port} trunk native100 allowed 30,100")
        blk5 = _iface_block(cfg, "FastEthernet0/5")
        c.check("switchport mode access" in blk5
                and "switchport access vlan 20" in blk5,
                "EntSwitch FastEthernet0/5 access VLAN20")
        c.check("trunk" not in _iface_block(cfg, "FastEthernet0/4"),
                "EntSwitch FastEthernet0/4 not a trunk")

    srv_eng = engines.get("EntServer")
    if srv_eng is not None:
        c.eq(port_ip(srv_eng), ("172.31.1.254", "255.255.255.0", "172.31.1.1"),
             "EntServer: static 172.31.1.254/24 gateway 172.31.1.1")
        acs = next(srv_eng.iter("ACS_SERVER"), None)
        c.check(acs is not None, "EntServer: AAA (ACS_SERVER) present")
        if acs is not None:
            c.eq((acs.findtext("ENABLED") or "").strip(), "1",
                 "EntServer: AAA service enabled")
            users = {(u.findtext("NAME") or "").strip():
                     (u.findtext("PASSWORD") or "").strip()
                     for u in acs.findall("USERS/USER")}
            c.eq(users, ENT_USERS, "EntServer: AAA users alice+bob")
            clients = [{t: (cl.findtext(t) or "").strip()
                        for t in ("HOST_IP", "KEY", "DESCRIPTION", "SERVER_TYPE")}
                       for cl in acs.findall("ACS_CLIENTS/CLIENT")]
            c.check({"HOST_IP": "192.168.100.2", "KEY": ENT_SECRET,
                     "DESCRIPTION": "WLC-1151", "SERVER_TYPE": "RADIUS"} in clients,
                    "EntServer: ACS client WLC-1151 192.168.100.2", f"got {clients}")
            c.eq((acs.findtext("RADIUS_SETTINGS/AUTH_PORT") or "").strip(), "1812",
                 "EntServer: RADIUS auth port 1812")

    lap_dev = devices.get("EntLaptopA")
    if lap_dev is not None:
        c.check(has_wpc300n(lap_dev),
                "EntLaptopA: WPC300N wireless module installed")
        # Select by SSID, not CURRENT_PROFILE: PT keeps several profiles
        # (Default/ptcellular) and the current one may be stale.
        prof = None
        for pr in lap_dev.iter("WIRELESS_PROFILE"):
            if (pr.findtext("SSID") or "").strip() == ENT_SSID:
                prof = pr
                break
        c.check(prof is not None, "EntLaptopA: ENT-WIFI-1151 profile present")
        if prof is not None:
            c.eq((prof.findtext("AUTHEN_TYPE") or "").strip(), "5",
                 "EntLaptopA: WPA2-EAP authentication")
            c.eq((prof.findtext("ENCRYPT_TYPE") or "").strip(), "4",
                 "EntLaptopA: AES encryption")
            c.eq((prof.findtext("WPA_EAP_USERID") or "").strip(), eap_user,
                 f"EntLaptopA: EAP user {eap_user}")
            c.eq((prof.findtext("WPA_EAP_PASSWORD") or "").strip(),
                 eap_password, "EntLaptopA: EAP password")
            c.eq((prof.findtext("DHCP_ENABLED") or "").strip(), "1",
                 "EntLaptopA: DHCP enabled")
            ip = (prof.findtext("IP_ADDRESS") or "").strip()
            if success:
                ok = (ip.startswith("192.168.30.") and ip.split(".")[-1].isdigit()
                      and 10 <= int(ip.split(".")[-1]) <= 20)
                c.check(ok, "EntLaptopA: obtained 192.168.30.10-20", f"got {ip!r}")
            else:
                ok = ip.startswith("169.254.") or ip in ("0.0.0.0", "")
                c.check(ok, "EntLaptopA: no valid lease (APIPA/none, wrong password)",
                        f"got {ip!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case", choices=["case1", "case2", "case3", "case4",
                                     "case5", "case6"])
    ap.add_argument("pkt", type=pathlib.Path)
    ap.add_argument("--keep-xml", type=pathlib.Path)
    args = ap.parse_args(argv)

    if not args.pkt.is_file():
        print(f"FAIL: .pkt not found: {args.pkt}")
        return 1
    try:
        xml_path = decode_pkt(args.pkt, args.keep_xml)
        root = ET.parse(xml_path).getroot()
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL: cannot decode {args.pkt}: {exc}")
        return 1
    finally:
        if args.keep_xml is None:
            try:
                xml_path.unlink(missing_ok=True)  # type: ignore[possibly-undefined]
            except Exception:  # noqa: BLE001
                pass

    if root.tag != "PACKETTRACER5":
        print(f"FAIL: unexpected root tag {root.tag!r}")
        return 1

    devices, engines, ref_to_name = parse_devices(root)
    links = parse_links(root, ref_to_name)
    c = Checker()
    print(f"== {args.case}: {args.pkt}")
    print(f"   visible devices: {sorted(devices)}")
    if args.case == "case1":
        check_open_case(c, devices, engines, links)
    elif args.case == "case2":
        check_personal_case(c, devices, engines, links,
                            PERSONAL_PASSPHRASE, success=True)
    elif args.case == "case3":
        check_personal_case(c, devices, engines, links,
                            WRONG_PASSPHRASE, success=False)
    elif args.case == "case4":
        check_enterprise_case(c, devices, engines, links)
    elif args.case == "case5":
        check_enterprise_case(c, devices, engines, links,
                              eap_user="bob", eap_password=ENT_USERS["bob"],
                              case_name="Case5")
    elif args.case == "case6":
        check_enterprise_case(c, devices, engines, links,
                              eap_user="alice",
                              eap_password=ENT_WRONG_PASSWORD,
                              success=False, case_name="Case6")
    print(f"== {args.case}: {'PASS' if c.failed == 0 else 'FAIL'} "
          f"({c.failed} failed check(s))")
    return 0 if c.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
