# 1151 電腦網路工程 — Wi-Fi 安全性

期末報告工具鏈：六個案例章節（Open、PSK 正確、PSK 錯誤、Alice、Bob、企業錯誤密碼）
在 Packet Tracer 9.0.1 自起始空白畫布完整建置、錄影、驗證，並剪接成影片、簡報與文件。
權威規格在 `.scratch/clean-rebuild/spec.md`，領域詞彙在 `GLOSSARY.md`。

## 快速開始

```bash
git clone --recurse-submodules git@github.com:TsukiSama9292/1151_Computer-Network-Engineering.git
cd 1151_Computer-Network-Engineering
uv sync --group deck --group asr   # 簡報/文件/影片與字幕管線
```

子模組（pt9 解碼器，GPL）以釘選 commit 引用：

```bash
git submodule update --init            # clone 時已含子模組可省略
git submodule status                   # 應顯示釘選 commit（v3.4.1）
# 升級子模組前先讀下方「子模組政策」（手動按需、升級須重驗）
```

## 系統前置需求（pip 裝不了的部分）

- Python 3.12（`uv` 會依 `.python-version` 建立環境）；系統需有能找到的 `python3` 供案例驅動使用。
- Packet Tracer 9.0.1 應用程式（預設 `/opt/pt/packettracer.AppImage`）。
- AT-SPI / X11：`python3-gi`、`gir1.2-atspi-2.0`、`libx11-6`、`libxtst6`、`x11-utils`
  （`xwininfo`/`xdpyinfo`）、`xdotool`、ImageMagick（`import` 指令）。
- `ffmpeg` / `ffprobe`（影片組裝與錄影）。
- `libgcrypt` 共享庫（pt9 以 `ctypes` 載入）。
- GUI 輔助模組 `atspi_probe` / `xtest`：位於本機 skill 目錄
  `~/.agents/skills/atspi-xtest-gui-automation/scripts/`（所有權未確認為自有作品，
  維持外部引用，見 `NOTICE` §5）。
- 依管線選擇性需要：Smart-Pharma 簡報範本（見環境變數）、SenseVoice ASR 模型目錄、
  旁白提示音檔與 `shape_one.py`（見 `NOTICE` §3/§4/§6）。CosyVoice 程式碼以子模組引用、模型由 uv 腳本下載，不需外部 venv。

## Python 相依群組

- `deck`：python-pptx、python-docx、Pillow（簡報/文件/圖卡管線）。
- `asr`：sherpa-onnx、soundfile、numpy（字幕對齊與循序驗證；opencc 為選用，
  `align_srt` 無此套件時自動 fallback）。
- `tts`：CosyVoice 推論堆疊（torch 2.3.1 等，併入自上游 requirements；
  CosyVoice 本體見 `third_party/CosyVoice` 子模組，見 `NOTICE` §4）。

## 環境變數（paths 模組單一來源，未設定時 fallback 至目前本機位置）

| 變數 | 用途 |
|---|---|
| `PT9_PY` | pt9 解碼器路徑（預設子模組位置） |
| `SMART_PHARMA_TEMPLATE` | 簡報範本 pptx |
| `ASR_MODEL_DIR` | SenseVoice 模型目錄 |
| `COSYVOICE_DIR` | CosyVoice 目錄（預設 `third_party/CosyVoice` 子模組） |
| `TTS_MODEL_DIR` | CosyVoice3 模型權重目錄（預設 `models/Fun-CosyVoice3-0.5B`） |
| `VOICE_PROMPT_WAV` | 旁白合成提示音檔 |
| `SHAPE_ONE` | 旁白停頓後製輔助腳本 |

另：X11 驅動直接讀取的環境變數（`DISPLAY`、`XAUTHORITY`、`PT_DEBUG_DIR` 等）不在上表，見 `ptdriver` 原始碼。

## 執行管線（模組形式）

案例章節建置與驅動需要系統 AT-SPI（`gi`），以系統 Python 執行
（需先安裝套件或設 `PYTHONPATH=src`）：

```bash
PYTHONPATH=src python3 -m wifi_security.cases.build_case1 --pkt artifacts/cases/clean/case1-open.pkt
uv run python -m wifi_security.cases.verify_clean_case case1 artifacts/cases/clean/case1-open.pkt
PYTHONPATH=src python3 -m wifi_security.cases.repair_enterprise_pkt artifacts/cases/clean/case4-enterprise-alice.pkt
```

影片/簡報/文件/字幕管線（uv 環境）：

```bash
uv run --group deck python -m wifi_security.video.build_diagrams
uv run python -m wifi_security.video.build_film
uv run --group deck python -m wifi_security.video.build_deck_v3
uv run --group deck python -m wifi_security.video.build_docx
uv run --group asr python -m wifi_security.video.align_srt
uv run --group asr python -m wifi_security.video.verify_srt
```

旁白合成（先下載模型一次，約 9 GB，下載到 untracked 的 `models/`）：

```bash
uv sync --group tts
uv run --group tts python -m wifi_security.video.download_tts_model
uv run --group tts python -m wifi_security.video.synth_narration2 --only=C1
```

## 子模組政策

pt9 子模組釘選於上游 tag `v3.4.1`（commit `9d18190`），不浮動 `main`。
僅在驗證/修復管線需要新版時手動升級：`git submodule update --remote` 後
必須重跑案例驗證（`verify_clean_case` 六案）通過，方可提交釘選變更。

## 授權邊界

- 本倉庫自有程式碼與文件：MIT License（見根目錄 `LICENSE`，逐檔 SPDX 標頭）。
- pt9 解碼器：GPL-3.0-or-later（© aacanadaa），以子模組引用，本專案以
  subprocess 呼叫、不 import。細節見根目錄 `NOTICE`（§2 AI_Animation 致謝、
  §3 範本、§4 CosyVoice、§5 GUI 輔助模組、§6 shape_one）。決策理由見
  `docs/adr/0001-mit-main-gpl-submodule.md`。

## 目錄地圖

| 路徑 | 內容 |
|---|---|
| `src/wifi_security/cases/` | 案例章節建置、GUI 驅動、證據驗證、修復腳本 |
| `src/wifi_security/video/` | 成片、簡報、文件、圖卡、旁白、字幕管線 |
| `src/wifi_security/paths.py` | 中央路徑接縫（根目錄/資料層/子模組/環境變數） |
| `artifacts/` | 資料層：錄影、`.pkt` 證據、旁白、靜幀、交付物 `wifi-security.*`（多數為本機媒體，不入庫） |
| `third_party/packet-tracer-pkt-format/` | pt9 解碼器子模組（GPL） |
| `tests/` | `paths` 接縫測試（`uv run python -m unittest tests.test_paths`） |
| `docs/adr/` | 架構決策紀錄 |
| `.scratch/` | 規格與工單（clean-rebuild、uv-src-restructure） |
| `GLOSSARY.md` | 領域詞彙表 |
