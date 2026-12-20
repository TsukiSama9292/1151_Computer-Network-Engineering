#!/usr/bin/env bash
# WPA2-Enterprise wrong password (EntLaptopA)
# Opens case6-enterprise-wrong.pkt in Packet Tracer, waits for boot/convergence, records the
# entire 1920x1080 screen (X11 x11grab full-screen, see _lib/record_window.sh),
# opens the case client's PC Wireless Link Information on camera, saves a
# window-only screenshot, then (VERIFY=1) starts the MCP bridge module and
# checks the observed association state. Expected: EntLaptopA NOT associated (alice password preset wrongpass1151): RADIUS Access-Reject path, No association
#
# Env knobs: RECORD=1|0 (default 1), VERIFY=1|0 (default 1),
#            BOOT_WAIT=<seconds> (default 85), KEEP_OPEN=1 leaves PT running.
set -uo pipefail
cd "$(dirname "$0")"
CASE_ID="case6"
PKT="case6-enterprise-wrong.pkt"
DEVICE_X=900
MOREINFO=0
EXPECTED="EntLaptopA NOT associated (alice password preset wrongpass1151): RADIUS Access-Reject path, No association"
RECORD="${RECORD:-1}"
VERIFY="${VERIFY:-1}"
BOOT_WAIT="${BOOT_WAIT:-70}"
KEEP_OPEN="${KEEP_OPEN:-0}"
export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"

echo "== $CASE_ID: $PKT =="
echo "== Expected: $EXPECTED"
pkill -x PacketTracer 2>/dev/null || true
sleep 3
pkill -x PacketTracer 2>/dev/null || true
sleep 2
pkill -9 -x PacketTracer 2>/dev/null || true
sleep 1
rm -f "$HOME/AppData/Local/packet-tracer-mcp/bridge/req_"*.js 2>/dev/null || true

nohup packettracer "$PWD/$PKT" >"/tmp/pt-$CASE_ID.log" 2>&1 &
echo "PT launched pid $!, waiting ${BOOT_WAIT}s for boot/convergence..."
sleep "$BOOT_WAIT"

if [ "$RECORD" = "1" ]; then
  bash _lib/record_window.sh start "recordings/$CASE_ID.mp4" || echo "WARN: recording failed to start"
fi

# Runtime transform: preset .pkt has the wrong profile password; set the
# interface password wrong on camera (GUI field), then IMMEDIATELY show
# Link Information in the same window (wrong-password retry loop wedges
# PT 9.0.1 GUI within ~30-90s; closing the window first loses it).
python3 _lib/xt.py ent_wrong_ping 192.168.0.20
sleep 8

XID="$(xwininfo -root -tree 2>/dev/null | grep 'Cisco Packet Tracer' | head -1 | awk '{print $1}')"
if [ -n "$XID" ] && command -v import >/dev/null 2>&1; then
  read -r GX GY GW GH <<<"$(xwininfo -id "$XID" 2>/dev/null | awk '/Absolute upper-left X:/{x=$4} /Absolute upper-left Y:/{y=$4} /Width:/{w=$2} /Height:/{h=$2} END{printf "%d %d %d %d", x, y, w, h}')"
  import -window root -crop "${GW}x${GH}+${GX}+${GY}" "recordings/$CASE_ID.png" 2>/dev/null || true
fi
python3 _lib/xt.py close_device

if [ "$RECORD" = "1" ]; then
  bash _lib/record_window.sh stop || true
  ffprobe -v error -show_entries format=duration:stream=width,height -of default=noprint_wrappers=1 "recordings/$CASE_ID.mp4" 2>/dev/null || true
fi

VERIFY_RC=0
if [ "$VERIFY" = "1" ]; then
  python3 _lib/xt.py start_module || true
  sleep 5
  python3 _lib/verify_case.py "$CASE_ID" || VERIFY_RC=$?
fi

if [ "$KEEP_OPEN" != "1" ]; then
  pkill -x PacketTracer 2>/dev/null || true
  sleep 2
  pkill -9 -x PacketTracer 2>/dev/null || true
fi
echo "== $CASE_ID done (expected: $EXPECTED; verify rc=$VERIFY_RC) =="
