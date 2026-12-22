# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""中央路徑接縫：專案根目錄、資料層、暫存目錄與外部相依位置的唯一來源。

所有腳本經由此模組取得路徑，不再各自以相對父目錄推算。
環境變數覆寫（未設定時 fallback 至目前本機位置）：

- ``PT9_PY``：pt9 解碼器路徑
- ``SMART_PHARMA_TEMPLATE``：簡報範本 pptx 路徑
- ``ASR_MODEL_DIR``：語音辨識模型目錄
- ``COSYVOICE_DIR``：CosyVoice clone 目錄
- ``VOICE_PROMPT_WAV``：旁白合成提示音檔
- ``SHAPE_ONE``：旁白停頓後製輔助腳本
- ``COSY_VENV_PYTHON``：CosyVoice venv 的 python
"""
import importlib.resources
import os
import pathlib


def _find_root(start: pathlib.Path) -> pathlib.Path:
    for candidate in (start, *start.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise RuntimeError(f"找不到 pyproject.toml（自 {start} 向上）")


try:
    ROOT = _find_root(pathlib.Path.cwd())
except RuntimeError:
    ROOT = _find_root(pathlib.Path(__file__).resolve().parent)
ARTIFACTS = ROOT / "artifacts"
TMP_DIR = ARTIFACTS / ".tmp"
THIRD_PARTY = ROOT / "third_party"
VIDEO_DIR = ARTIFACTS / "video"
CASES_DIR = ARTIFACTS / "cases"


def _env_path(name: str, default: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(os.environ.get(name, str(default)))


PT9_PY = _env_path(
    "PT9_PY", THIRD_PARTY / "packet-tracer-pkt-format" / "pt9.py")

_HOME = pathlib.Path.home()
SMART_PHARMA_TEMPLATE = _env_path(
    "SMART_PHARMA_TEMPLATE",
    _HOME / "Desktop" / "Smart-Pharma-Factory_指針儀表PoC_三階段簡報_2026-12-17.pptx")
ASR_MODEL_DIR = _env_path(
    "ASR_MODEL_DIR",
    _HOME / "tts-work" / "asr"
    / "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
COSYVOICE_DIR = _env_path("COSYVOICE_DIR", _HOME / "tts-work" / "CosyVoice")

RECORD_SH = (importlib.resources.files("wifi_security.cases")
             / "record_window.sh")

VOICE_PROMPT_WAV = _env_path(
    "VOICE_PROMPT_WAV", _HOME / "tts-work" / "voiceclone2" / "prompt-part3-original.wav")
SHAPE_ONE = _env_path("SHAPE_ONE", _HOME / "tts-work" / "shape_one.py")
COSY_VENV_PYTHON = _env_path(
    "COSY_VENV_PYTHON", _HOME / "tts-work" / "cosy-venv" / "bin" / "python")
