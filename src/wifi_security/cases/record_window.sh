#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
# Full-screen recording under X11 + KDE (1920x1080 entire screen).
#
# Method: query the X root window dimensions with xdpyinfo, then capture the
# whole screen at (0,0) with ffmpeg's x11grab. The KDE panel, desktop and all
# windows are included; nothing is cropped to the Packet Tracer window.
# No Wayland/wl-recorder involved (this host runs X11).
#
# Usage:
#   record_window.sh start <output.mp4>    # starts ffmpeg in background
#   record_window.sh stop                  # SIGINT ffmpeg (finalizes mp4)
# Env: DISPLAY (default :0), FRAMERATE (default 30), CRF (default 20),
#      PT_RECORD_PIDFILE (與 ptdriver 共用，預設 artifacts/.tmp/pt-record.pid)
set -euo pipefail
DISPLAY="${DISPLAY:-:0}"
export DISPLAY
FRAMERATE="${FRAMERATE:-30}"
CRF="${CRF:-20}"
PIDFILE="${PT_RECORD_PIDFILE:-artifacts/.tmp/pt-record.pid}"

screen_size() {
    # Read the full X screen size (expected 1920x1080 on this host).
    local dim
    dim="$(xdpyinfo 2>/dev/null | awk '/dimensions:/ {print $2; exit}')"
    [ -n "$dim" ] || dim="1920x1080"
    local w="${dim%x*}" h="${dim#*x}"
    # x11grab needs even dimensions for yuv420p
    w=$((w & ~1)); h=$((h & ~1))
    printf '%d %d\n' "$w" "$h"
}

case "${1:-}" in
start)
    out="${2:?usage: record_window.sh start <output.mp4>}"
    read -r W H <<<"$(screen_size)"
    echo "Recording full screen ${W}x${H}+0,0 -> $out"
    mkdir -p "$(dirname "$out")"
    # Resource caps: 4 threads max, 8 GiB address-space cap (OOM guard).
    ( ulimit -v 8388608; exec ffmpeg -threads 4 -y -v error -f x11grab -framerate "$FRAMERATE" \
        -video_size "${W}x${H}" -i "${DISPLAY}+0,0" \
        -c:v libx264 -pix_fmt yuv420p -preset veryfast -crf "$CRF" \
        "$out" </dev/null >/dev/null 2>&1 ) &
    echo $! >"$PIDFILE"
    sleep 2
    kill -0 "$(cat "$PIDFILE")" 2>/dev/null || { echo "ffmpeg failed to start" >&2; exit 1; }
    ;;
stop)
    pid="$(cat "$PIDFILE" 2>/dev/null || true)"
    [ -n "$pid" ] || { echo "no recording pidfile" >&2; exit 1; }
    kill -INT "$pid" 2>/dev/null || true
    # Wait for ffmpeg to finalize the mp4 (moov atom) before returning.
    for _ in $(seq 1 100); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.1
    done
    kill -0 "$pid" 2>/dev/null && kill -TERM "$pid" 2>/dev/null || true
    rm -f "$PIDFILE"
    echo "recording stopped"
    ;;
*)
    echo "usage: $0 {start <output.mp4>|stop}" >&2; exit 2 ;;
esac
