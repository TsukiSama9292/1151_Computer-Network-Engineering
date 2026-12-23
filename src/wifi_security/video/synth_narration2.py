#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Ticket 10 narration synthesis (script2) with the approved recipe.

Recipe (定版, per artifacts/video/cues.md):
- Fun-CosyVoice3-0.5B, FP32 (fp16=False), inference_zero_shot
- Prompt wav: ~/tts-work/voiceclone2/prompt-part3-original.wav
  (user re-recorded part 3, converted only to 24kHz mono, unedited)
- Post: shape_one pause grading + loudnorm x2 (ffmpeg)
Rejected approaches (stock prompt, instruct mode, pitch/breath
processing) are not used. Run via uv:
  uv run --group tts python -m wifi_security.video.synth_narration2 --only=C1
(Model weights: wifi_security.video.download_tts_model.)
"""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

from wifi_security.paths import (
    COSYVOICE_DIR,
    SHAPE_ONE,
    TTS_MODEL_DIR,
    VIDEO_DIR,
    VOICE_PROMPT_WAV,
    run_checked,
)

sys.path.append(str(COSYVOICE_DIR / "third_party" / "Matcha-TTS"))
sys.path.insert(0, str(COSYVOICE_DIR))

import gc  # noqa: E402

import torch  # noqa: E402
import torchaudio  # noqa: E402
from cosyvoice.cli.cosyvoice import AutoModel  # noqa: E402

TTS_SCRIPT = VIDEO_DIR / "script2-tts.txt"
PROMPT_WAV = VOICE_PROMPT_WAV
# Transcript of the reference recording (part 3), pronunciation-aligned.
# CosyVoice3 zero-shot requires "<instruction><|endofprompt|><transcript>".
PROMPT_TEXT = ("You are a helpful assistant.<|endofprompt|>"
               "這就是家庭 WiFi 與企業 WiFi 的根本差異，"
               "企業要用獨立帳號，密碼足夠長才能建立金要。")
RAW_DIR = VIDEO_DIR / "narration-raw"
OUT_DIR = VIDEO_DIR / "narration"


def parse_segments(path: pathlib.Path) -> list[tuple[str, str]]:
    segments: list[tuple[str, str]] = []
    current: tuple[str, list[str]] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("[") and "]" in line:
            if current:
                segments.append((current[0], "".join(current[1])))
            name = line[1:line.index("]")].split()[0]
            current = (name, [])
        elif current is not None and line:
            current[1].append(line)
    if current:
        segments.append((current[0], "".join(current[1])))
    return segments


def md5_of(path: pathlib.Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def loudnorm_x2(src: pathlib.Path, dst: pathlib.Path) -> None:
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    subprocess.run(
        ["ffmpeg", "-threads", "2", "-y", "-v", "error", "-i", str(src),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "24000", "-ac", "1", str(dst)],
        check=True)


def main() -> int:
    _hints = {
        PROMPT_WAV: "請以 VOICE_PROMPT_WAV 指向提示音 wav（見 NOTICE §4）。",
        TTS_MODEL_DIR: "請先執行 download_tts_model 下載模型，"
                       "或以 TTS_MODEL_DIR 指向既有模型目錄。",
        SHAPE_ONE: "請以 SHAPE_ONE 指向 shape_one.py（見 NOTICE §6）。",
    }
    for label, path in (("提示音", PROMPT_WAV), ("TTS 模型目錄", TTS_MODEL_DIR),
                        ("shape_one 輔助腳本", SHAPE_ONE)):
        if not path.exists():
            raise SystemExit(f"找不到{label}：{path}\n{_hints[path]}")
    print(f"prompt md5: {md5_of(PROMPT_WAV)}  {PROMPT_WAV}", flush=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    segments = parse_segments(TTS_SCRIPT)
    print(f"segments: {[name for name, _ in segments]}", flush=True)
    model = AutoModel(model_dir=str(TTS_MODEL_DIR), fp16=False)
    import sys as _sys
    only = {x for a in _sys.argv[1:] if a.startswith("--only=")
            for x in a.split("=", 1)[1].split(",") if x}
    for name, text in segments:
        if only and name not in only:
            continue
        raw = RAW_DIR / f"{name.lower()}.wav"
        outs = []
        # Synthesize sentence by sentence: a single very short chunk
        # trips the vocoder; per-sentence chunks always stay long.
        import re as _re
        sents = [s for s in _re.split(r"(?<=[。！？])", text) if s.strip()]
        for sent in sents:
            for chunk in model.inference_zero_shot(
                    sent, PROMPT_TEXT, str(PROMPT_WAV), stream=False):
                outs.append(chunk["tts_speech"])
        if not outs:
            for chunk in model.inference_zero_shot(
                    text, PROMPT_TEXT, str(PROMPT_WAV), stream=False):
                outs.append(chunk["tts_speech"])
        speech = torch.cat(outs, dim=1) if len(outs) > 1 else outs[0]
        torchaudio.save(str(raw), speech, model.sample_rate)
        shaped = OUT_DIR / f"{name.lower()}-shaped.wav"
        final = OUT_DIR / f"{name.lower()}.wav"
        run_checked([sys.executable, str(SHAPE_ONE), str(raw), str(shaped)])
        loudnorm_x2(shaped, final)
        dur = speech.shape[1] / model.sample_rate
        print(f"{name}: {len(text)} chars, {dur:.1f}s -> {final}", flush=True)
        del outs, speech
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    sys.exit(main())
