#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Ticket 03 design-table completeness check (seam: table file content).

Required tokens per case come from the ticket checklist + spec canonical
values (SSIDs, subnets, DHCP sources, ping targets). Password/secret
literals are asserted by reference tokens, not values.

Usage: verify_design_table.py [table.md]  Exit 0 = PASS, 1 = FAIL.
"""
import pathlib
import re
import sys

from wifi_security.paths import ROOT

DEFAULT = ROOT / ".scratch/clean-rebuild/design-table.md"

REQUIRED = {
    "case1": ["OPEN-WIFI-1151", "192.168.20.", "DHCP", "OpenServer", "Reply"],
    "case2": ["HOME-WIFI-1151", "WPA2-Personal", "192.168.10.", "WPA2", "DHCP", "Reply"],
    "case3": ["HOME-WIFI-1151", "WPA2-Personal", "wrongpass", "No association", "169.254", "逾時"],
    "case4": ["ENT-WIFI-1151", "192.168.100.", "192.168.30.", "172.31.1.254",
              "FastEthernet0/1", "FastEthernet0/3", "FastEthernet0/5",
              "alice", "1812", "Reply"],
    "case5": ["ENT-WIFI-1151", "bob", "192.168.30.", "Reply"],
    "case6": ["ENT-WIFI-1151", "alice", "wrongpass", "No association", "逾時"],
}
GLOBAL = ["閘道", "ping", "DHCP", "學生"]  # gateway/ping/DHCP/student-approval gate


def main():
    path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    if not path.exists():
        print(f"FAIL: design table missing: {path}")
        return 1
    text = path.read_text(errors="ignore")
    results = []
    for case, tokens in REQUIRED.items():
        # bound the search to this case's section (heading to next heading)
        heads = [(m.start(), m.group(1)) for m in re.finditer(r"^## (case\d+)\b", text, flags=re.M)]
        sec = ""
        for i, (pos, name) in enumerate(heads):
            if name == case:
                end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
                sec = text[pos:end]
                break
        missing = [tok for tok in tokens if tok not in sec]
        ok = bool(sec) and not missing
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {case}" + (f"  missing={missing}" if missing else ""))
    g_missing = [tok for tok in GLOBAL if tok not in text]
    results.append(not g_missing)
    print(f"{'PASS' if not g_missing else 'FAIL'}  global tokens" +
          (f"  missing={g_missing}" if g_missing else ""))
    ok = all(results)
    print(f"verify_design_table: {'PASS' if ok else 'FAIL'} ({sum(results)}/{len(results)})")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"FAIL: verify_design_table aborted: {e}")
        sys.exit(1)
