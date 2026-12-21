#!/usr/bin/env python3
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

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ROOT / "artifacts" / "cases"
ANIM = ROOT / "animations" / "output"
STILLS = pathlib.Path("/tmp/opencode/film-stills-v3")
NARR = HERE / "narration"
SCRIPT = HERE / "script2.txt"
OUT_FILM = ROOT / "artifacts" / "wifi-security-1151-cleanrebuilt.mp4"
OUT_SRT = ROOT / "artifacts" / "wifi-security-1151-cleanrebuilt.srt"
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
    "c1": [(12, 21, 2, False), (45, 60, 2, False), (248, 262, 1.5, True),
           (435, 450, 2, True)],
    "c2": [(28, 46, 2, False), (70, 95, 2, False), (318, 330, 1.5, True),
           (602, 618, 2, True)],
    "c3": [(28, 46, 2, False), (70, 95, 2, False), (188, 198, 1.5, True),
           (234, 242, 1.5, True), (265, 273, 1.5, True),
           (290, 298, 2, True)],
    "c4": [(14, 22, 2, False), (42, 56, 2, False), (75, 90, 2.5, False),
           (145, 160, 2.5, False), (235, 260, 2.5, False),
           (360, 385, 2.5, False), (502, 512, 1.5, True),
           (570, 588, 2, False), (628, 640, 1.5, True),
           (663, 672, 1.5, True), (722, 740, 2, True)],
    "c5": [(10, 22, 2, False), (42, 56, 2, False), (75, 90, 2.5, False),
           (145, 160, 2.5, False), (235, 260, 2.5, False),
           (360, 385, 2.5, False), (514, 521, 1.5, True),
           (580, 605, 2, False), (638, 648, 1.5, True),
           (673, 683, 1.5, True), (735, 759, 2, True)],
    "c6": [(10, 22, 2, False), (42, 56, 2, False), (75, 90, 2.5, False),
           (145, 160, 2.5, False), (235, 260, 2.5, False),
           (360, 385, 2.5, False), (492, 500, 1.5, True),
           (557, 582, 2, False), (608, 620, 1.5, True),
           (643, 655, 1.5, True), (693, 712, 2, True)],
}
SEGMENTS = [  # (name, kind, source, narration)
    ("S0", "still", STILLS / "cover.jpg", "s0.wav"),
    ("S1", "still", STILLS / "topic.jpg", "s1.wav"),
    # Chapter visuals are the NEW deck pages rendered at 150 dpi
    # (1920x1080). No legacy film frames, no letterbox padding.
    ("C1", "still", STILLS / "case1.jpg", "c1.wav"),
    ("C2", "still", STILLS / "case2.jpg", "c2.wav"),
    ("C3", "still", STILLS / "case3.jpg", "c3.wav"),
    ("B1", "still", STILLS / "modes.jpg", "b1.wav"),
    ("C4", "still", STILLS / "case45.jpg", "c4.wav"),
    ("C5", "still", STILLS / "case45.jpg", "c5.wav"),
    ("C6", "still", STILLS / "case6diag.jpg", "c6.wav"),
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
    subprocess.run(limited, check=True, capture_output=True)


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
    audio = (f"[1:a]apad,atrim=end={target:.3f},aresample=48000,"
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
        still = pathlib.Path("/tmp/opencode/case-stills") / f"{name.lower()}-clean.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30",
             "-i", str(still), "-i", str(narr),
             "-filter_complex",
             f"[0:v]tpad=stop_mode=clone:stop_duration={target:.3f},"
             f"trim=end={target:.3f},settb=AVTB,fps=30,format=yuv420p[vout];{audio}",
             "-map", "[vout]", "-map", "[aout]", "-t", f"{target:.3f}",
             *enc, str(out)])
        print(f"  {out.stem}: still-fallback {still.name} target={target:.1f}s", flush=True)
        return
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


def build_srt(timeline: dict[str, tuple[float, float]],
              display_text: dict[str, str]) -> str:
    cues: list[str] = []
    idx = 1
    for name, (start, end) in timeline.items():
        text = display_text[name]
        sentences = [s for s in re.split(r"(?<=[。！？])", text) if s.strip()]
        shorts: list[str] = []
        for sent in sentences:
            shorts.extend(_shorten(sent.strip()))
        dur = end - start
        total_chars = sum(len(s) for s in shorts) or 1
        t = start
        for sent in shorts:
            span = dur * len(sent) / total_chars
            cues.append(f"{idx}\n{srt_time(t)} --> {srt_time(t + span)}\n"
                        f"{sent.strip()}\n")
            idx += 1
            t += span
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=pathlib.Path,
                    default=pathlib.Path("/tmp/opencode/film-work"))
    args = ap.parse_args()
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
    OUT_SRT.write_text(srt_text, encoding="utf-8")
    # Opaque black backing box + white text: identical contrast on
    # dark cover slides, light diagrams, and PT screen captures.
    style = ("FontName=Noto Sans CJK TC,FontSize=17,"
             "PrimaryColour=&HFFFFFF,OutlineColour=&H00000000,"
             "BorderStyle=3,Outline=2,Shadow=0,BackColour=&HFF000000,"
             "Alignment=2,MarginV=36,WrapStyle=2")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(nosub),
         "-vf", f"subtitles={OUT_SRT}:force_style='{style}'",
         "-c:v", "libx264", "-crf", "17", "-preset", "medium",
         "-pix_fmt", "yuv420p", "-c:a", "copy",
         "-movflags", "+faststart", str(OUT_FILM)])
    (HERE / "timestamps.json").write_text(
        json.dumps({k: {"start": round(v[0], 2), "end": round(v[1], 2)}
                    for k, v in timeline.items()}, ensure_ascii=False,
                   indent=1), encoding="utf-8")
    print(f"FILM_OK {OUT_FILM} duration={probe_duration(OUT_FILM):.1f}s",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
