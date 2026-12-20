#!/usr/bin/env python3
"""Read-only verification of a case .pkt via the Mats2208 file bridge.

Protocol (replicated from packet-tracer-mcp FileBridge, no repo dependency):
write req_<id>.js into ~/AppData/Local/packet-tracer-mcp/bridge/, poll for
res_<id>.txt. The .pts module must be started (see case .sh `start_module`).

Usage: verify_case.py <case1|case2|case3|case4|case5|case6>
Exit 0 = observed state matches the case expectation, 1 = mismatch.
Note: PT process reads can be stale right after a reset (cached association
values); the GUI Link Information screenshot in the recording is the primary
evidence. This script is a secondary check.
"""
import json, pathlib, sys, time, uuid

BRIDGE = pathlib.Path.home() / 'AppData/Local/packet-tracer-mcp/bridge'

def run_js(js, wait=30):
    name = 'p' + uuid.uuid4().hex[:10]
    (BRIDGE / f'req_{name}.js').write_text(js)
    for _ in range(int(wait * 2)):
        p = BRIDGE / f'res_{name}.txt'
        if p.exists():
            out = p.read_text(); p.unlink(missing_ok=True); return out
        time.sleep(0.5)
    return 'TIMEOUT'

READ_JS = '''(function(){var out={};function dev(n){return ipc.network().getDevice(n);}
try{var w=dev("OpenAP").getProcess("WirelessServerProcess");out.openClients=w.getMacAddressCount();}catch(e){}
["OpenLaptop","HomeLaptop","EntLaptopA","EntLaptopB"].forEach(function(n){
try{var d=dev(n);var p=d.getPort("Wireless0");var c=d.getProcess("WirelessClientProcess");
out[n]={ip:p.getIpAddress(),ssid:c.getSsid(),apMac:c.getCurrentApMac()||"(none)"};}catch(e){out[n]={err:""+e};}});
reportResult(JSON.stringify(out));})();'''

def host_ip_ok(dev):
    ip = dev.get('ip', '')
    return ip.startswith('192.168.0.') and dev.get('apMac', '(none)') != '(none)'

def host_ip_bad(dev):
    ip = dev.get('ip', '')
    return not ip.startswith('192.168.0.') or dev.get('apMac', '(none)') == '(none)'

CHECKS = {
    'case1': ('OpenLaptop', host_ip_ok, 'OpenLaptop associated with a 192.168.0.x address'),
    'case2': ('HomeLaptop', host_ip_ok, 'HomeLaptop associated with a 192.168.0.x address'),
    'case3': ('HomeLaptop', host_ip_bad, 'HomeLaptop NOT associated (wrong PSK)'),
    'case4': ('EntLaptopA', host_ip_ok, 'EntLaptopA (alice) associated via ENT-WIFI-1151'),
    'case5': ('EntLaptopB', host_ip_ok, 'EntLaptopB (bob) associated via ENT-WIFI-1151'),
    'case6': ('EntLaptopA', host_ip_bad, 'EntLaptopA NOT associated (wrong RADIUS password)'),
}

def main():
    case = sys.argv[1]
    dev_name, predicate, desc = CHECKS[case]
    raw = run_js(READ_JS)
    if raw == 'TIMEOUT':
        print(f'{case}: TIMEOUT (bridge module running? see README)')
        return 1
    state = json.loads(raw)
    dev = state.get(dev_name, {})
    ok = predicate(dev)
    print(f"{case}: {dev_name} ip={dev.get('ip')} ssid={dev.get('ssid')} apMac={dev.get('apMac')} "
          f"openClients={state.get('openClients')}")
    print(f"{case}: {'PASS' if ok else 'FAIL'} — expected: {desc}")
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
