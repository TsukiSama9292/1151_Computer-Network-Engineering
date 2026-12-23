#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Align SRT cues to actual speech via SenseVoice ASR timestamps.

Run via uv:
    uv run --group asr python -m wifi_security.video.align_srt

For each film segment, ASR the narration wav (token timestamps),
DP-align the concatenated cue texts to the ASR character stream,
then rewrite each cue to start 0.15s before its first spoken
character and end shortly after its last one. Prints per-segment
offset statistics (cue_start - spoken_start) before rewriting.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import numpy as np
import sherpa_onnx
import soundfile as sf

try:
    from opencc import OpenCC

    s2t = OpenCC("s2t")

    def _to_trad(text: str) -> str:
        return s2t.convert(text)
except Exception:  # DP alignment tolerates s/t mismatch via substitutions
    def _to_trad(text: str) -> str:
        return text

from wifi_security.paths import ARTIFACTS, VIDEO_DIR
SRT = ARTIFACTS / "wifi-security.srt"
TIMESTAMPS = VIDEO_DIR / "timestamps.json"
NARR = VIDEO_DIR / "narration"
from wifi_security.paths import ASR_MODEL_DIR

MDIR = ASR_MODEL_DIR
SEG_WAV = {"S0": "s0.wav", "S1": "s1.wav", "C1": "c1.wav",
           "C2": "c2.wav", "C3": "c3.wav", "B1": "b1.wav",
           "C4": "c4.wav", "C5": "c5.wav", "C6": "c6.wav",
           "B2": "b2.wav", "S-OUT": "s-out.wav"}
CANON = {"鑰": "要"}

_rec = None


def _get_rec():
    global _rec
    if _rec is None:
        for req in (MDIR / "tokens.txt", MDIR / "model.int8.onnx"):
            if not req.is_file():
                raise SystemExit(
                    f"找不到 ASR 模型檔：{req}\n"
                    "請先以 ASR_MODEL_DIR 指向 SenseVoice 模型目錄，"
                    "或將模型放到預設位置；見 README「外部檔案清單」。")
        _rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            tokens=str(MDIR / "tokens.txt"), model=str(MDIR / "model.int8.onnx"),
            num_threads=4, sample_rate=16000, feature_dim=80,
            decoding_method="greedy_search", debug=False, provider="cpu",
            language="auto", use_itn=True)
    return _rec


def asr_chars(wav: pathlib.Path) -> tuple[list[str], list[float]]:
    samples, sr = sf.read(str(wav), always_2d=False)
    if samples.ndim > 1:
        samples = samples[:, 0]
    if sr != 16000:
        n = int(round(len(samples) * 16000 / sr))
        samples = np.interp(np.linspace(0, len(samples) - 1, n),
                            np.arange(len(samples)),
                            samples).astype("float32")
    recognizer = _get_rec()
    stream = recognizer.create_stream()
    stream.accept_waveform(16000, samples.astype("float32"))
    recognizer.decode_stream(stream)
    r = stream.result
    chars: list[str] = []
    times: list[float] = []
    for tok, ts in zip(r.tokens, r.timestamps):
        for ch in _to_trad(tok):
            if ch.isspace() or ch in "，。！？；：、,.!?;:()（）-":
                continue
            chars.append(CANON.get(ch, ch.lower()))
            times.append(float(ts))
    return chars, times


def norm_chars(text: str) -> list[str]:
    out = []
    for ch in text:
        if ch.isspace() or ch in "，。！？；：、,.!?;:()（）-":
            continue
        out.append(CANON.get(ch, ch.lower()))
    return out


def dp_align(tts: list[str], asr: list[str]) -> dict[int, int]:
    n, m = len(tts), len(asr)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i
    for j in range(1, m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        Di, Dim = D[i], D[i - 1]
        ti = tts[i - 1]
        for j in range(1, m + 1):
            # Substitution costs 2 > indel 1: prefer inserting an
            # extra ASR token over shifting the whole alignment by
            # one (the old cost-1 substitution cascaded after
            # English/number tokens like "WPA two Personal").
            cost = 0 if ti == asr[j - 1] else 2
            Di[j] = min(Dim[j - 1] + cost, Dim[j] + 1, Di[j - 1] + 1)
    mp: dict[int, int] = {}
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i][j] == D[i - 1][j - 1] + (
                0 if tts[i - 1] == asr[j - 1] else 2):
            mp[i - 1] = j - 1
            i -= 1
            j -= 1
        elif i > 0 and D[i][j] == D[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return mp


def parse_ts(s: str) -> float:
    h, m, rest = s.split(":")
    sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def fmt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_long(text: str, limit: int = 18) -> list[str]:
    """Split long cues at conjunction/comma boundaries near the
    middle so names (alice/bob) appear when spoken, not a whole
    sentence ahead."""
    if len(text) <= limit:
        return [text]
    cands = [i for i, ch in enumerate(text)
             if ch in "與和，、 " and 6 <= i <= len(text) - 6]
    if not cands:
        return [text]
    i = min(cands, key=lambda k: abs(k - len(text) // 2))
    head = text[:i + 1].rstrip()
    tail = text[i + 1:].lstrip()
    return split_long(head, limit) + split_long(tail, limit)


def main() -> int:
    check_only = "--check" in sys.argv
    timeline = json.loads(TIMESTAMPS.read_text(encoding="utf-8"))
    blocks = [b for b in SRT.read_text(encoding="utf-8").strip().split(
        "\n\n") if b.strip()]
    cues = []
    for b in blocks:
        lines = b.splitlines()
        m = re.match(r"(\d\d:\d\d:\d\d,\d+)\s-->\s(\d\d:\d\d:\d\d,\d+)",
                     lines[1])
        cues.append({"start": parse_ts(m.group(1)),
                     "end": parse_ts(m.group(2)),
                     "text": "\n".join(lines[2:])})
    # Expand long cues into sub-cues (initial times proportional;
    # ASR alignment below assigns the real spoken times).
    expanded = []
    for c in cues:
        parts = split_long(c["text"].replace("\n", ""))
        if len(parts) == 1:
            expanded.append(c)
            continue
        total = sum(len(x) for x in parts) or 1
        t = c["start"]
        for part in parts:
            span = (c["end"] - c["start"]) * len(part) / total
            expanded.append({"start": t, "end": t + span, "text": part})
            t += span
    cues = expanded
    seg_names = list(timeline.keys())

    def seg_of(t: float) -> str:
        # Reverse-order with a small lead tolerance: a cue starting
        # at/near a boundary belongs to the NEXT segment. (Forward
        # half-open matching mis-assigned boundary cues to the
        # previous segment when timestamps.json rounding shifted
        # the boundary by a millisecond — corrupting the whole
        # chapter's alignment.)
        for name in reversed(seg_names):
            if timeline[name]["start"] - 0.6 <= t < timeline[name]["end"]:
                return name
        return seg_names[-1]

    for name in seg_names:
        seg_cues = [c for c in cues if seg_of(c["start"]) == name]
        if not seg_cues:
            continue
        asr, atimes = asr_chars(NARR / SEG_WAV[name])
        tts: list[str] = []
        spans: list[tuple[int, int]] = []
        for c in seg_cues:
            nc = norm_chars(c["text"])
            spans.append((len(tts), len(tts) + len(nc)))
            tts.extend(nc)
        mp = dp_align(tts, asr)
        matched = sum(1 for i, j in mp.items()
                      if i < len(tts) and tts[i] == asr[j])
        ratio = matched / max(1, len(tts))
        if ratio < 0.40:
            print(f"{name}: WARNING alignment ratio {ratio:.2f} "
                  f"— keeping unaligned times")
            continue
        seg_start = timeline[name]["start"]
        offsets = []
        for c, (a, b) in zip(seg_cues, spans):
            idxs = [mp[i] for i in range(a, b) if i in mp]
            if not idxs:
                continue
            spoken0 = seg_start + atimes[min(idxs)]
            spoken1 = seg_start + atimes[max(idxs)] + 0.25
            c["spoken"] = (spoken0, spoken1)
            offsets.append(c["start"] - spoken0)
        if offsets:
            print(f"{name}: cues={len(seg_cues)} aligned={len(offsets)} "
                  f"match={ratio:.2f} "
                  f"offset min={min(offsets):+.2f}s "
                  f"max={max(offsets):+.2f}s "
                  f"mean={sum(offsets) / len(offsets):+.2f}s")
        if not check_only:
            prev_end = seg_start
            for c in seg_cues:
                if "spoken" in c:
                    ns = max(prev_end, c["spoken"][0] - 0.15)
                    ne = max(ns + 0.4, c["spoken"][1] + 0.2)
                    c["new"] = (ns, ne)
                    prev_end = ns
    if check_only:
        return 0
    # Final pass: monotonic starts, no overlaps (next cue never
    # starts before the previous cue ends), capped at segment end.
    out_blocks = []
    prev_end = 0.0
    for i, c in enumerate(cues):
        if "new" in c:
            ns, ne = c["new"]
            cap = timeline[seg_of(c["start"])]["end"]
            ns = max(ns, prev_end)
            ne = max(ns + 0.3, ne)
            ne = min(ne, cap) if cap > ns else ns + 0.3
            if ne <= ns:
                ne = ns + 0.3
        else:
            ns, ne = c["start"], c["end"]
            ns = max(ns, prev_end)
            ne = max(ne, ns + 0.3)
        prev_end = ne
        out_blocks.append(f"{i + 1}\n{fmt_ts(ns)} --> {fmt_ts(ne)}\n"
                          f"{c['text']}")
    SRT.write_text("\n\n".join(out_blocks) + "\n", encoding="utf-8")
    print(f"rewrote {SRT} ({len(cues)} cues)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
