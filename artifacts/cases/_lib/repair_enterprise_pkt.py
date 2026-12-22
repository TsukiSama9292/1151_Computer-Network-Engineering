#!/usr/bin/env python3
"""Disclosed offline repair for Enterprise case .pkt files (Cases 4-6).

PT 9.0.1's WLC Web GUI cannot create DHCP scopes (New button dead,
Create-page Apply dropped) and loses LAP PRIMARY_AC on fresh-page
commit, so a clean on-camera build can still save those two fields
empty. This script injects the verified structures into the decoded
XML and re-encodes with pt9.py (byte-exact roundtrip):

- WLC DHCP_SERVERS pool Vlan30 (192.168.30.0/24, gw .30.1, .10-.20)
  under ASSOCIATED_PORT Vlan1 (shape taken from spike-02 decode).
- LAP PRIMARY_AC = 192.168.100.2 (value typed on camera).

Every use must be disclosed in the case conclusion doc: the recording
shows the on-camera attempts, this repair only restores the intended
saved state. Original file is backed up next to the target as
<name>.preclean.bak before overwriting.

Usage: repair_enterprise_pkt.py <case.pkt>
"""
from __future__ import annotations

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

POOL = (
    "<ASSOCIATED_PORTS><ASSOCIATED_PORT><NAME>Vlan1</NAME><DHCP_SERVER>"
    "<ENABLED>1</ENABLED><POOLS><POOL><NAME>Vlan30</NAME>"
    "<NETWORK>192.168.30.0</NETWORK><MASK>255.255.255.0</MASK>"
    "<DEFAULT_ROUTER>192.168.30.1</DEFAULT_ROUTER>"
    "<TFTP_ADDRESS>0.0.0.0</TFTP_ADDRESS><START_IP>192.168.30.10</START_IP>"
    "<END_IP>192.168.30.20</END_IP><DNS_SERVER>0.0.0.0</DNS_SERVER>"
    "<MAX_USERS>246</MAX_USERS><DOMAIN_NAME></DOMAIN_NAME>"
    "<DHCP_POOL_LEASES/><LEASE_TIME>86400000</LEASE_TIME>"
    "<WLC_ADDRESS>0.0.0.0</WLC_ADDRESS></POOL></POOLS>"
    "<DHCP_RESERVATIONS/><AUTOCONFIG></AUTOCONFIG></DHCP_SERVER>"
    "</ASSOCIATED_PORT></ASSOCIATED_PORTS>")


def _block_replace(xml: str, marker: str, old: str, new: str,
                   count: int) -> str:
    m = re.search(r"<DEVICE>(?:(?!</DEVICE>).)*?" + marker +
                  r"(?:(?!</DEVICE>).)*?</DEVICE>", xml, re.S)
    if not m:
        raise RuntimeError(f"device block not found: {marker}")
    blk = m.group(0)
    if blk.count(old) != count:
        raise RuntimeError(f"{marker}: expected {count}x {old!r}, "
                           f"got {blk.count(old)}")
    return xml[:m.start()] + blk.replace(old, new) + xml[m.end():]


def repair(pkt: pathlib.Path) -> None:
    backup = pkt.with_suffix(".preclean.bak")
    if not backup.exists():
        backup.write_bytes(pkt.read_bytes())
    with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as tf:
        xml_path = pathlib.Path(tf.name)
    subprocess.run(["python3", str(PT9), "decode", str(pkt),
                    "-o", str(xml_path)], check=True, capture_output=True)
    xml = xml_path.read_text()
    xml = _block_replace(xml, r"<NAME[^>]*>EntLAP</NAME>",
                         "<PRIMARY_AC>0.0.0.0</PRIMARY_AC>",
                         "<PRIMARY_AC>192.168.100.2</PRIMARY_AC>", 1)
    xml = _block_replace(xml, r'model="WLC-2504"',
                         "<ASSOCIATED_PORTS/>", POOL, 2)
    xml_path.write_text(xml)
    subprocess.run(["python3", str(PT9), "encode", str(xml_path),
                    "--format", "pkt", "-o", str(pkt)],
                   check=True, capture_output=True)
    xml_path.unlink(missing_ok=True)
    print(f"repaired {pkt} (backup: {backup})")


def main(argv=None) -> int:
    argv = sys.argv if argv is None else argv
    if len(argv) != 2:
        print("usage: repair_enterprise_pkt.py <case.pkt>")
        return 2
    repair(pathlib.Path(argv[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
