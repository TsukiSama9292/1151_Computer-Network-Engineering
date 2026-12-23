#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Download the CosyVoice3 TTS model snapshot via modelscope.

Run: uv run --group tts python -m wifi_security.video.download_tts_model
Downloads Fun-CosyVoice3-0.5B into <repo>/models/ (untracked, ~9 GB).
"""
from __future__ import annotations

import sys

from wifi_security.paths import TTS_MODEL_DIR

MODEL_ID = "FunAudioLLM/Fun-CosyVoice3-0.5B-2512"


def main() -> int:
    from modelscope import snapshot_download

    path = snapshot_download(MODEL_ID, local_dir=str(TTS_MODEL_DIR))
    print(f"model ready: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
