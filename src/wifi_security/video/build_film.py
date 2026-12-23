#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Ticket 11 film assembly: six clean chapters + animation bridges +
intro/outro synthesis, aligned to Ticket 10 narration.

Per chapter: trim head blank, mpdecimate static waits, uniform speed
to fit the chapter narration exactly (conclusion sentence lands at
segment end), freeze-pad if sped segment is short. Segments are
1920x1080 h264 30fps + AAC stereo; final pass burns subtitles from
the generated SRT (sentence cues distributed by character proportion)
and the SRT is also exported alongside. Chapter timestamps are
written to timestamps.json for the slides matrix (Ticket 12).

Usage: python3 build_film.py [--work-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import resource
import subprocess

from wifi_security.paths import ARTIFACTS, CASES_DIR, TMP_DIR, VIDEO_DIR

CASES = CASES_DIR
STILLS = VIDEO_DIR / "stills"
NARR = VIDEO_DIR / "narration"
SCRIPT = VIDEO_DIR / "script2.txt"
OUT_FILM = ARTIFACTS / "wifi-security.mp4"
OUT_SRT = ARTIFACTS / "wifi-security.srt"
GAP = 0.6  # silence/freeze between segments (baseline precedent)

CHAPTERS = {
    "c1": CASES / "recordings" / "clean" / "case1-open.mp4",
    "c2": CASES / "recordings" / "clean" / "case2-psk-correct.mp4",
    "c3": CASES / "recordings" / "clean" / "case3-psk-wrong.mp4",
    "c4": CASES / "recordings" / "clean" / "case4-enterprise-alice.mp4",
    "c5": CASES / "recordings" / "clean" / "case5-enterprise-bob.mp4",
    "c6": CASES / "recordings" / "clean" / "case6-enterprise-wrong.mp4",
}
# Per-chapter key windows (start_s, end_s, base_speed, evidence?) in
# recording seconds, derived from the build logs' step timestamps.
# Evidence windows (association/LinkInfo/ping/save) keep low speed;
# other windows are scaled uniformly to fill the narration target.
WINDOWS = {
    "c1": [(10, 26, 2, False), (37, 54, 2, False), (60, 105, 2.5, False),
           (312, 322, 1.5, True), (427, 437, 1.5, True)],
    "c2": [(25, 45, 2, False), (56, 90, 2, False), (120, 160, 2.5, False),
           (455, 465, 1.5, True), (584, 594, 1.5, True)],
    "c3": [(25, 45, 2, False), (57, 90, 2, False), (120, 160, 2.5, False),
           (206, 216, 1.5, True), (267, 277, 1.5, True)],
    "c4": [(8, 20, 2, False), (60, 95, 2.5, False), (115, 170, 2.5, False),
           (190, 235, 2.5, False), (300, 380, 3, False),
           (490, 520, 2.5, False), (610, 650, 2, False),
           (700, 720, 1.5, True), (760, 785, 1.5, True)],
    "c5": [(8, 20, 2, False), (60, 95, 2.5, False), (115, 170, 2.5, False),
           (190, 235, 2.5, False), (300, 380, 3, False),
           (490, 520, 2.5, False), (610, 650, 2, False),
           (700, 720, 1.5, True), (760, 785, 1.5, True)],
    "c6": [(8, 20, 2, False), (60, 95, 2.5, False), (115, 170, 2.5, False),
           (190, 235, 2.5, False), (300, 380, 3, False),
           (490, 520, 2.5, False), (610, 650, 2, False),
           (700, 720, 1.5, True), (740, 765, 1.5, True)],
}
SEGMENTS = [  # (name, kind, source, narration)
    ("S0", "still", STILLS / "cover.jpg", "s0.wav"),
    ("S1", "still", STILLS / "topic.jpg", "s1.wav"),
    # Chapters use REAL operation-video montages (key-window policy
    # in encode_segment); deck pages interleave as intro/bridges.
    ("C1", "chapter", CHAPTERS["c1"], "c1.wav"),
    ("C2", "chapter", CHAPTERS["c2"], "c2.wav"),
    ("C3", "chapter", CHAPTERS["c3"], "c3.wav"),
    ("B1", "still", STILLS / "modes.jpg", "b1.wav"),
    ("C4", "chapter", CHAPTERS["c4"], "c4.wav"),
    ("C5", "chapter", CHAPTERS["c5"], "c5.wav"),
    ("C6", "chapter", CHAPTERS["c6"], "c6.wav"),
    ("B2", "still", STILLS / "diagram-8021x.jpg", "b2.wav"),
    ("S-OUT", "still", STILLS / "closing.jpg", "s-out.wav"),
]


def probe_duration(path: pathlib.Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def run(cmd: list[str]) -> None:
    print(" ".join(cmd[:6]) + " ...", flush=True)
    limited = limit_ffmpeg(cmd)
    # 8 GiB address-space cap + at most 4 threads; serial by design.
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    result = subprocess.run(limited, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(
            f"ffmpeg 失敗（exit {result.returncode}）：{' '.join(cmd[:6])} ...\n{detail[-2000:]}")


def limit_ffmpeg(cmd: list[str]) -> list[str]:
    """Bound every ffmpeg invocation (fix for OOM during film builds)."""
    if not cmd or cmd[0] != "ffmpeg":
        return cmd
    out = [cmd[0], "-threads", "4"]
    for tok in cmd[1:]:
        out.append(tok)
        if tok in ("-c:v", "-preset"):
            pass
    # x264 threads are set via -threads before -c:v as well; keep a
    # single global cap instead of per-filter thread storms.
    return out


def encode_segment(src: pathlib.Path, kind: str, narr: pathlib.Path,
                   target: float, out: pathlib.Path,
                   work: pathlib.Path, name: str = "") -> None:
    # Trim long hissy lead-in of the narration wav and delay back
    # by the same amount (net timing unchanged, room-tone hiss
    # during the pause removed); 80ms fades smooth segment joins.
    _iv = _speech_intervals(narr)
    _lead_ms = int(max(0.0, (_iv[0][0] - 0.12)) * 1000) if _iv else 0
    _gate = (f"silenceremove=start_periods=1:start_threshold=-40dB:"
             f"start_silence=0.12,adelay={_lead_ms},"
             if _lead_ms > 0 else "")
    audio = (f"[1:a]{_gate}apad,"
             f"afade=t=in:st=0:d=0.08,"
             f"afade=t=out:st={max(0.0, target - 0.08):.3f}:d=0.08,"
             f"atrim=end={target:.3f},aresample=48000,"
             f"aformat=channel_layouts=stereo[aout]")
    enc = ["-c:v", "libx264", "-crf", "18", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]
    if kind == "still":
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30",
             "-i", str(src), "-i", str(narr),
             "-filter_complex",
             f"[0:v]scale=1920:1080:flags=lanczos,format=yuv420p,"
             f"tpad=stop_mode=clone:stop_duration={target:.3f},"
             f"trim=end={target:.3f},settb=AVTB,fps=30[vout];{audio}",
             "-map", "[vout]", "-map", "[aout]", "-t", f"{target:.3f}",
             *enc, str(out)])
        return
    if kind == "animation":
        run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-i", str(narr),
             "-filter_complex",
             f"[0:v]fps=30,tpad=stop_mode=clone:stop_duration={target:.3f},"
             f"trim=end={target:.3f},settb=AVTB,format=yuv420p[vout];{audio}",
             "-map", "[vout]", "-map", "[aout]", "-t", f"{target:.3f}",
             *enc, str(out)])
        return
    if not src.exists():
        raise FileNotFoundError(f"chapter source missing: {src}")
    # chapter: key-window montage extracted one window at a time
    # (multi-trim graph on one long input stalls), then concatenated.
    # Policy: evidence windows preferred at <=3x (base speeds 1.5-2x,
    # uniformly raised only if needed); config windows fill the rest
    # at <=6x from the front; freeze-pad absorbs any remainder.
    windows = list(WINDOWS[name.lower()])
    ev = [w for w in windows if w[3]]
    cfg = [w for w in windows if not w[3]]
    ev_raw = [(e - s) for s, e, sp, _ in ev]
    ev_base = sum((e - s) / sp for s, e, sp, _ in ev)
    ev_boost = 1.0
    if ev_base > target * 0.55:
        ev_boost = ev_base / (target * 0.55)
    ev_sped = ev_base / ev_boost if ev_boost > 1 else ev_base
    budget = target - ev_sped
    kept_cfg: list[tuple[int, int, float]] = []
    used = 0.0
    for s, e, sp, _ in cfg:
        d = (e - s) / sp
        if used + d <= budget:
            kept_cfg.append((s, e, sp))
            used += d
        elif budget - used > 1.5:
            # faster slice: use the whole window at up to 6x
            need = budget - used
            speed = min(6.0, max(sp, (e - s) / need))
            kept_cfg.append((s, e, round(speed, 3)))
            used = budget
            break
    print(f"  {out.stem}: ev_boost={ev_boost:.2f} ev={ev_sped:.1f}s "
          f"cfg_kept={len(kept_cfg)}/{len(cfg)} cfg_used={used:.1f}s "
          f"target={target:.1f}s", flush=True)
    pieces: list[pathlib.Path] = []
    # restore chronological order
    ordered = sorted([(s, e, sp * ev_boost) for (s, e, sp, _) in ev] +
                     kept_cfg)
    for i, (s, e, speed) in enumerate(ordered):
        piece = work / f"{out.stem}-w{i}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(s), "-to", str(e),
             "-i", str(src),
             "-vf", f"setpts=PTS/{speed:.4f},fps=30,format=yuv420p",
             "-an", "-c:v", "libx264", "-crf", "10", "-preset", "veryfast",
             str(piece)])
        pieces.append(piece)
    plist = work / f"{out.stem}-pieces.txt"
    plist.write_text("".join(f"file '{p}'\n" for p in pieces))
    joined = work / f"{out.stem}-joined.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(plist), "-c", "copy", str(joined)])
    run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), "-i", str(narr),
         "-filter_complex",
         f"[0:v]tpad=stop_mode=clone:stop_duration={target:.3f},"
         f"trim=end={target:.3f},settb=AVTB,fps=30,format=yuv420p[vout];"
         f"{audio}",
         "-map", "[vout]", "-map", "[aout]", "-t", f"{target:.3f}",
         *enc, str(out)])


def srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _shorten(text: str, limit: int = 34) -> list[str]:
    """Split one sentence into short display cues (comma/semicolon
    clauses), so the screen shows only the clause being spoken."""
    parts = [s for s in re.split(r"(?<=[，、；：])", text) if s.strip()]
    out: list[str] = []
    buf = ""
    for part in parts:
        if len(buf) + len(part) <= limit:
            buf += part
        else:
            if buf:
                out.append(buf)
            # hard-split overlong clause by character count
            while len(part) > limit:
                out.append(part[:limit])
                part = part[limit:]
            buf = part
    if buf:
        out.append(buf)
    return out


def _speech_intervals(wav: pathlib.Path) -> list[tuple[float, float]]:
    """Speech-active ranges of a narration wav via silencedetect."""
    r = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(wav), "-af",
         "silencedetect=noise=-40dB:d=0.2", "-f", "null", "-"],
        capture_output=True, text=True)
    silences: list[tuple[float, float]] = []
    start = None
    for line in r.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", line)
        if m:
            start = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+)", line)
        if m and start is not None:
            silences.append((start, float(m.group(1))))
            start = None
    dur = probe_duration(wav)
    speech = []
    cur = 0.0
    for ss, se in silences:
        if ss > cur:
            speech.append((cur, ss))
        cur = max(cur, se)
    if cur < dur:
        speech.append((cur, dur))
    return speech or [(0.0, dur)]


def _active_to_wall(intervals: list[tuple[float, float]], pos: float) -> float:
    acc = 0.0
    for s, e in intervals:
        if pos <= acc + (e - s):
            return s + (pos - acc)
        acc += (e - s)
    return intervals[-1][1]


def build_srt(timeline: dict[str, tuple[float, float]],
              display_text: dict[str, str]) -> str:
    # Cues are laid out over SPEECH-ACTIVE time only (silence-detected
    # ranges of each narration wav), not wall-clock proportion: the
    # old char-proportional layout drifted early by every inter-
    # sentence pause (~0.27s each), so later cues preceded speech.
    # Final timing is then refined per-cue by align_srt.py (ASR
    # word timestamps) — run it after every film rebuild.
    narr_by_name = {name: NARR / narr for name, _k, _s, narr in SEGMENTS}
    cues: list[str] = []
    idx = 1
    for name, (start, end) in timeline.items():
        text = display_text[name]
        sentences = [s for s in re.split(r"(?<=[。！？])", text) if s.strip()]
        shorts: list[str] = []
        for sent in sentences:
            shorts.extend(_shorten(sent.strip()))
        intervals = _speech_intervals(narr_by_name[name])
        total_speech = sum(e - s for s, e in intervals) or 1.0
        total_chars = sum(len(s) for s in shorts) or 1
        cum = 0
        for sent in shorts:
            t0 = start + _active_to_wall(intervals,
                                         total_speech * cum / total_chars)
            cum += len(sent)
            t1 = start + _active_to_wall(intervals,
                                         total_speech * cum / total_chars)
            cues.append(f"{idx}\n{srt_time(t0)} --> {srt_time(t1)}\n"
                        f"{sent.strip()}\n")
            idx += 1
    return "\n".join(cues)


def parse_display_script() -> dict[str, str]:
    out: dict[str, str] = {}
    current: str | None = None
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("[") and "]" in line:
            current = line[1:line.index("]")].split()[0]
            out[current] = ""
        elif current and line:
            out[current] += line
    return out


def _require_inputs() -> None:
    missing = [src for _name, _kind, src, _narr in SEGMENTS if not src.is_file()]
    missing += [NARR / narr for _name, _kind, _src, narr in SEGMENTS
                if not (NARR / narr).is_file()]
    if missing:
        lines = "\n".join(f"  - {p}" for p in missing)
        raise SystemExit(
            "缺少成片輸入檔案（全新 clone 本來就沒有這些本機媒體）：\n"
            f"{lines}\n"
            "錄影與旁白需先由案例建置與 TTS 管線產生；"
            "請見 README「執行管線」的輸入依賴說明，不要直接重跑本腳本補檔。")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=pathlib.Path,
                    default=TMP_DIR / "film-work")
    ap.add_argument("--output", type=pathlib.Path, default=OUT_FILM,
                    help="成片輸出路徑（預設 artifacts/wifi-security.mp4）")
    ap.add_argument("--yes-overwrite", action="store_true",
                    help="允許覆寫既有成片/字幕/時間戳（預設會先備份再寫入 work 目錄）")
    args = ap.parse_args()
    _require_inputs()
    work = args.work_dir
    work.mkdir(parents=True, exist_ok=True)
    display = parse_display_script()
    seg_files: list[pathlib.Path] = []
    timeline: dict[str, tuple[float, float]] = {}
    cursor = 0.0
    for name, kind, src, narr_name in SEGMENTS:
        narr = NARR / narr_name
        narr_dur = probe_duration(narr)
        target = narr_dur + (GAP if name != "S-OUT" else 0.0)
        out = work / f"seg-{name.lower()}.mp4"
        if out.exists():
            try:
                probe_duration(out)
                print(f"{name}: reuse {out.name}", flush=True)
                actual = probe_duration(out)
                timeline[name] = (cursor, cursor + actual)
                cursor += actual
                seg_files.append(out)
                continue
            except Exception:
                out.unlink(missing_ok=True)
        encode_segment(src, kind, narr, round(target, 3), out, work,
                       name=name)
        actual = probe_duration(out)
        timeline[name] = (cursor, cursor + actual)
        cursor += actual
        seg_files.append(out)
        print(f"{name}: {actual:.1f}s (narration {narr_dur:.1f}s)",
              flush=True)
    list_file = work / "segments.txt"
    list_file.write_text("".join(f"file '{p}'\n" for p in seg_files))
    nosub = work / "film-nosub.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(list_file), "-c", "copy", str(nosub)])
    srt_text = build_srt(timeline, display)
    out_film = args.output
    out_srt = out_film.with_suffix(".srt")
    import time as _time

    _suffix = _time.strftime("%Y%m%d%H%M%S")
    if (out_film.exists() or out_srt.exists()) and not args.yes_overwrite:
        if out_film.exists():
            out_film.with_suffix(f".mp4.{_suffix}.bak").write_bytes(
                out_film.read_bytes())
        if out_srt.exists():
            out_srt.with_suffix(f".srt.{_suffix}.bak").write_text(
                out_srt.read_text(encoding="utf-8"), encoding="utf-8")
        _ts = VIDEO_DIR / "timestamps.json"
        if _ts.is_file():
            _ts.with_suffix(f".json.{_suffix}.bak").write_text(
                _ts.read_text(encoding="utf-8"), encoding="utf-8")
    out_srt.write_text(srt_text, encoding="utf-8")
    # External subtitles only (no burn-in): ship the clean concat
    # as the film; the generated SRT sits alongside it.
    import shutil
    shutil.copyfile(nosub, out_film)
    (VIDEO_DIR / "timestamps.json").write_text(
        json.dumps({k: {"start": round(v[0], 2), "end": round(v[1], 2)}
                    for k, v in timeline.items()}, ensure_ascii=False,
                   indent=1), encoding="utf-8")
    print(f"FILM_OK {out_film} duration={probe_duration(out_film):.1f}s",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
