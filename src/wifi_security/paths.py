# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""中央路徑接縫：專案根目錄、資料層、暫存目錄與外部相依位置的唯一來源。

所有腳本經由此模組取得路徑，不再各自以相對父目錄推算。
環境變數覆寫（未設定時 fallback 至目前本機位置）：

- ``PT9_PY``：pt9 解碼器路徑
- ``PT_APPIMAGE``：Packet Tracer 啟動檔（預設 /opt/pt/packettracer.AppImage）
- ``PT9HOME``：Packet Tracer 主目錄（預設 /opt/pt）
- ``SMART_PHARMA_TEMPLATE``：簡報範本 pptx 路徑
- ``ASR_MODEL_DIR``：語音辨識模型目錄
- ``COSYVOICE_DIR``：CosyVoice clone 目錄（預設子模組）
- ``TTS_MODEL_DIR``：CosyVoice3 模型權重目錄（uv 腳本下載）
- ``VOICE_PROMPT_WAV``：旁白合成提示音檔
- ``SHAPE_ONE``：旁白停頓後製輔助腳本
- ``GUI_HELPERS_DIR``：外部 atspi_probe/xtest 目錄（預設 skill scripts）
"""
import importlib.resources
import os
import pathlib


def _find_root(start: pathlib.Path) -> pathlib.Path:
    for candidate in (start, *start.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise RuntimeError(f"找不到 pyproject.toml（自 {start} 向上）")


# 以套件所在位置為準，避免使用者在另一個含 pyproject.toml 的目錄執行時
# 被錯誤的 cwd 帶到別的專案。cwd 探測只作為套件不在專案樹內的 fallback。
try:
    ROOT = _find_root(pathlib.Path(__file__).resolve().parent)
except RuntimeError:
    ROOT = _find_root(pathlib.Path.cwd())
ARTIFACTS = ROOT / "artifacts"
TMP_DIR = ARTIFACTS / ".tmp"
THIRD_PARTY = ROOT / "third_party"
VIDEO_DIR = ARTIFACTS / "video"
CASES_DIR = ARTIFACTS / "cases"


def _env_path(name: str, default: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(os.environ.get(name, str(default)))


PT9_PY = _env_path(
    "PT9_PY", THIRD_PARTY / "packet-tracer-pkt-format" / "pt9.py")
PT_APPIMAGE = _env_path("PT_APPIMAGE", pathlib.Path("/opt/pt/packettracer.AppImage"))
PT9HOME = _env_path("PT9HOME", pathlib.Path("/opt/pt"))


def pt9_missing_hint() -> str:
    return (f"找不到 pt9 解碼器：{PT9_PY}\n"
            "請先執行：git submodule update --init --recursive\n"
            "或設定 PT9_PY 指向既有的 pt9.py。")


_HOME = pathlib.Path.home()
SMART_PHARMA_TEMPLATE = _env_path(
    "SMART_PHARMA_TEMPLATE",
    _HOME / "Desktop" / "Smart-Pharma-Factory_指針儀表PoC_三階段簡報_2026-12-17.pptx")
ASR_MODEL_DIR = _env_path(
    "ASR_MODEL_DIR",
    _HOME / "tts-work" / "asr"
    / "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09")
COSYVOICE_DIR = _env_path(
    "COSYVOICE_DIR", ROOT / "third_party" / "CosyVoice")
TTS_MODEL_DIR = _env_path(
    "TTS_MODEL_DIR", ROOT / "models" / "Fun-CosyVoice3-0.5B")

RECORD_SH = (importlib.resources.files("wifi_security.cases")
             / "record_window.sh")

VOICE_PROMPT_WAV = _env_path(
    "VOICE_PROMPT_WAV", _HOME / "tts-work" / "voiceclone2" / "prompt-part3-original.wav")
SHAPE_ONE = _env_path("SHAPE_ONE", _HOME / "tts-work" / "shape_one.py")
GUI_HELPERS_DIR = _env_path(
    "GUI_HELPERS_DIR",
    _HOME / ".agents" / "skills" / "atspi-xtest-gui-automation" / "scripts")


def run_checked(cmd, **kwargs):
    """執行子處理序；失敗時把 stderr 帶進 RuntimeError，避免 CalledProcessError 吞掉原因。"""
    import subprocess

    kwargs.setdefault("text", True)
    result = subprocess.run(cmd, capture_output=True, **kwargs)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(
            f"指令失敗（exit {result.returncode}）：{' '.join(str(c) for c in cmd[:6])} ...\n{detail[-2000:]}")
    return result


def gui_helpers_missing_hint() -> str:
    return (f"找不到 GUI 輔助模組（atspi_probe/xtest）：{GUI_HELPERS_DIR}\n"
            "案例建置管線目前需要這兩個外部檔案；它們不在本倉庫內"
            "（見 NOTICE §5，權利狀態未確認為自有作品）。\n"
            "請將檔案放進該目錄、或設定 GUI_HELPERS_DIR 指向其所在目錄；"
            "無法取得時，案例建置管線目前無法執行。"
            "驗證/修復管線（verify_*、repair_*）不受此限制。")
