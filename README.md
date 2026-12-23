# 1151 電腦網路工程 — Wi-Fi 安全性

期末報告工具鏈：六個案例章節（Open、PSK 正確、PSK 錯誤、Alice、Bob、企業錯誤密碼）
在 Packet Tracer 9.0.1 自起始空白畫布完整建置、錄影、驗證，並剪接成影片、簡報與文件。

> 領域詞彙以 `GLOSSARY.md` 為準。`.scratch/clean-rebuild/spec.md` 是既有報告規格；
> `.scratch/uv-src-restructure/spec.md` 是本次 uv／src 重構的歷史工單，兩者不是正在執行的任務清單。

## 先看這裡：公開 clone 能跑什麼、不能跑什麼

| 管線 | 公開 clone 預設能跑嗎 | 缺什麼 |
|---|---|---|
| `.pkt` 驗證（`verify_clean_case`／`verify_design_table`） | ✅ 只要子模組與本機 `.pkt` 證據檔存在 | pt9 子模組、目標 `.pkt`（本機媒體，不入庫） |
| 影片組裝素材檢查 | ✅ 只檢查輸入缺檔（`build_film --help` 可先看參數） | 錄影、靜幀、旁白都是本機媒體，不入庫 |
| 案例建置（`build_case1`–`build_case6`） | ❌ 目前無法在公開 clone 直接執行 | Packet Tracer、X11/AT-SPI、`atspi_probe`/`xtest` 外部模組（見下方） |
| 簡報產生（`build_deck_v3`） | ❌ 缺範本時會直接停下並提示 | Smart-Pharma 範本 pptx（不在倉庫內） |
| 字幕對齊（`align_srt`/`verify_srt`） | ❌ 缺 ASR 模型或旁白時會提示 | SenseVoice 模型目錄、旁白 wav、既有 srt/timestamps |
| TTS 合成（`synth_narration2`） | ⚠️ 程式可跑，前提是模型與提示音齊全 | NVIDIA GPU/CUDA、模型 9 GB、提示音、`shape_one.py` |

案例建置不是「裝個套件就能跑」：驅動假設 **X11、1920×1080、Packet Tracer 最大化、KDE 面板在下方**，
且需要外部 `atspi_probe`/`xtest`（所有權未確認為自有作品，不隨倉庫散佈，見 `NOTICE` §5）。
沒有這些前置時，請不要把座標硬改到別的解析度硬跑，先看下方「外部檔案清單」。

## 快速開始

```bash
git clone --recurse-submodules https://github.com/TsukiSama9292/1151_Computer-Network-Engineering.git
cd 1151_Computer-Network-Engineering
uv sync --group deck --group asr --group tts   # 一次備齊三群組，之後指令不要再切換群組
git submodule update --init --recursive        # 確保 pt9 與 CosyVoice（含巢狀 Matcha-TTS）就位
git submodule status                           # pt9 應為 v3.4.1、CosyVoice 應為 074ca6d
uv run python -m unittest tests.test_paths     # 應 9 測通過（首跑需先 init 子模組）
```

> 已有 SSH key 的使用者可把 clone URL 換成 `git@github.com:...`，效果相同。
> 子模組升級政策見下方「子模組政策」；不要在快速開始直接 `git submodule update --remote`。

## 系統前置需求（pip 裝不了的部分）

- Python 3.11–3.12（`uv` 會依 `.python-version` 建立環境；案例驅動另需系統 Python 3.12）。
- Packet Tracer 9.0.1 應用程式（預設 `/opt/pt/packettracer.AppImage`；可由 `PT_APPIMAGE` 覆寫）。
- AT-SPI / X11：`python3-gi`、`gir1.2-atspi-2.0`、`libx11-6`、`libxtst6`、`x11-utils`
  （`xwininfo`/`xdpyinfo`）、ImageMagick（`import` 指令）。`xdotool` 為選用（聚焦加速），
  缺了只會少一個聚焦步驟，不會中止。
- `ffmpeg` / `ffprobe`（影片組裝與錄影）。
- `libgcrypt` 共享庫（pt9 以 `ctypes` 載入）。
- GPU（僅 TTS）：NVIDIA GPU + CUDA 函式庫（`libcublasLt.so.11` 等）。
  `tts` 群組鎖的是 CUDA 版 torch/onnxruntime-gpu；CPU-only 機器目前不保證可跑。
- 桌面版案例建置另需 X11、1920×1080（見上表）。

## 外部檔案清單（不在倉庫內，缺了就照「處理方式」停下）

| 檔案／目錄 | 用途 | 預設位置 | 處理方式 |
|---|---|---|---|
| `atspi_probe.py`、`xtest.py` | 案例驅動定位與 XTest 輸入 | `~/.agents/skills/atspi-xtest-gui-automation/scripts/`（`GUI_HELPERS_DIR`） | 自行放入該目錄或設定 `GUI_HELPERS_DIR`；沒有時案例建置停下，驗證/修復不受影響 |
| Smart-Pharma 範本 pptx | 簡報 masters/layouts/theme | `~/Desktop/Smart-Pharma-Factory_…2026-12-17.pptx`（`SMART_PHARMA_TEMPLATE`） | 自行提供範本並指向它；沒有就跳過簡報管線 |
| SenseVoice ASR 模型 | 字幕對齊／驗證 | `~/tts-work/asr/sherpa-onnx-…`（`ASR_MODEL_DIR`） | 自行提供模型目錄；缺檔時 `align_srt` 會提示後停止 |
| 提示音 wav | TTS zero-shot 提示 | `~/tts-work/voiceclone2/prompt-part3-original.wav`（`VOICE_PROMPT_WAV`） | 自行提供提示音；缺檔時 `synth_narration2` 會提示後停止 |
| `shape_one.py` | TTS 停頓後製 | `~/tts-work/shape_one.py`（`SHAPE_ONE`） | 自行提供；缺檔時合成在後製階段停下並顯示 stderr |
| Packet Tracer AppImage | 案例建置啟動 | `/opt/pt/packettracer.AppImage`（`PT_APPIMAGE`、`PT9HOME`） | 安裝 PT 9.0.1 並指向它；缺檔時啟動前就會提示 |
| 錄影、`.pkt`、靜幀、旁白 wav | 影片／驗證輸入 | `artifacts/cases/{recordings,clean}/`、`artifacts/video/{stills,narration}/` | 本機媒體，不入庫；需先跑案例建置與 TTS 才能組片 |

## Python 相依群組

- `deck`：python-pptx、python-docx、Pillow（簡報/文件/圖卡管線）。
- `asr`：sherpa-onnx、soundfile、numpy（字幕對齊與循序驗證；opencc 為選用，
  `align_srt` 無此套件時自動 fallback）。
- `tts`：CosyVoice 推論堆疊（併入自上游 requirements，見 `NOTICE` §4）。

群組用法：快速開始用 `uv sync --group deck --group asr --group tts` 一次備齊，
之後每支指令都帶它需要的群組（見下），不要在指令之間切換群組，
否則 uv 會反覆安裝／卸載並讓你以為做錯步驟。

## 環境變數（paths 模組單一來源，未設定時 fallback 至目前本機位置）

| 變數 | 用途 |
|---|---|
| `PT9_PY` | pt9 解碼器路徑（預設子模組位置） |
| `PT_APPIMAGE` | Packet Tracer 啟動檔（預設 `/opt/pt/packettracer.AppImage`） |
| `PT9HOME` | Packet Tracer 主目錄（預設 `/opt/pt`） |
| `SMART_PHARMA_TEMPLATE` | 簡報範本 pptx |
| `ASR_MODEL_DIR` | SenseVoice 模型目錄 |
| `COSYVOICE_DIR` | CosyVoice 目錄（預設 `third_party/CosyVoice` 子模組） |
| `TTS_MODEL_DIR` | CosyVoice3 模型權重目錄（預設 `models/Fun-CosyVoice3-0.5B`） |
| `VOICE_PROMPT_WAV` | 旁白合成提示音檔 |
| `SHAPE_ONE` | 旁白停頓後製輔助腳本 |
| `GUI_HELPERS_DIR` | 外部 `atspi_probe`/`xtest` 目錄 |

另：X11 驅動直接讀取的環境變數（`DISPLAY`、`XAUTHORITY`、`PT_DEBUG_DIR` 等）不在上表，見 `ptdriver` 原始碼。

## 執行管線（模組形式）

### 哪支指令用哪個 Python

| 指令類型 | Interpreter | 原因 |
|---|---|---|
| 案例建置（`build_case*`）、`spike_drag` 已刪（見下方歷史說明） | 系統 `python3`（需 `PYTHONPATH=src` 或已安裝套件） | 需要系統 AT-SPI `gi`，uv 環境沒有 |
| `.pkt` 驗證／修復 | `uv run` 或系統 `python3` 皆可（pt9 以子處理序呼叫） | 只需 stdlib + pt9 子模組 |
| 簡報／文件／圖卡／成片 | `uv run --group deck`（`build_film` 只需 stdlib + ffmpeg，帶 group 亦可） | pptx/docx/Pillow 在 uv 群組 |
| 字幕對齊／驗證 | `uv run --group asr` | sherpa-onnx 只在 asr 群組 |
| TTS 合成／模型下載 | `uv run --group tts` | CosyVoice 推論堆疊只在 tts 群組 |

```bash
# 案例建置（需要桌面、PT、GUI 輔助模組；不會執行，請先確認「外部檔案清單」）
PYTHONPATH=src python3 -m wifi_security.cases.build_case1 --help
PYTHONPATH=src python3 -m wifi_security.cases.build_case1 --pkt artifacts/cases/clean/case1-open.pkt

# 驗證與修復（不啟動 PT；只 decode/encode 既有 .pkt）
uv run python -m wifi_security.cases.verify_clean_case case1 artifacts/cases/clean/case1-open.pkt
uv run python -m wifi_security.cases.repair_enterprise_pkt artifacts/cases/clean/case4-enterprise-alice.pkt

# 圖卡 → 成片（先產圖卡，再確認錄影/靜幀/旁白齊全才組片；缺檔會列出清單）
uv run --group deck python -m wifi_security.video.build_diagrams
uv run python -m wifi_security.video.build_film --help
uv run --group deck python -m wifi_security.video.build_deck_v3
uv run --group deck python -m wifi_security.video.build_docx

# 字幕（需 ASR 模型與旁白齊全）
uv run --group asr python -m wifi_security.video.align_srt
uv run --group asr python -m wifi_security.video.verify_srt
```

成片的實際輸入依賴：六份案例錄影（`artifacts/cases/recordings/clean/*.mp4`）＋
旁白 wav（`artifacts/video/narration/*.wav`）＋靜幀（`artifacts/video/stills/*.jpg`）。
缺任何一項，`build_film` 會先列出缺檔清單再停止，不會默默產出半成品。

### TTS（需要 GPU；模型約 9 GB，依賴本身另有數 GB，請先確認磁碟）

```bash
uv sync --group deck --group asr --group tts
uv run --group tts python -m wifi_security.video.download_tts_model
uv run --group tts python -m wifi_security.video.synth_narration2 --only=C1
```

## 子模組政策

- pt9 釘選於上游 tag `v3.4.1`（commit `9d18190`）；CosyVoice 釘選於 `074ca6d`
  （含巢狀 `Matcha-TTS`，需 `git submodule update --init --recursive`）。都不浮動 `main`。
- 僅在驗證/修復或 TTS 管線需要新版時手動升級：
  先讀本節，再 `git submodule update --remote <path>`，
  並重跑對應驗證（pt9→`verify_clean_case` 六案；CosyVoice→`download_tts_model`＋一段合成冒煙），
  通過才可提交釘選變更。

## 授權邊界

- 本倉庫自有程式碼與文件：MIT License（見根目錄 `LICENSE`，逐檔 SPDX 標頭）。
- pt9 解碼器：GPL-3.0-or-later（© aacanadaa），以子模組引用，本專案以
  subprocess 呼叫、不 import。
- CosyVoice：Apache-2.0（上游授權，見子模組 `LICENSE`），以子模組引用；
  推論依賴由本專案 `tts` 群組管理。模型權重另依上游條款，下載後未隨倉庫散佈。
- 其餘外部檔案（範本、提示音、GUI 輔助模組、`shape_one.py`）所有權未確認為自有作品者，
  一律維持外部、只在 `NOTICE` 說明。完整邊界見根目錄 `NOTICE`（§1 pt9、§2 AI_Animation、
  §3 範本、§4 CosyVoice、§5 GUI 輔助模組、§6 shape_one）。
  決策理由見 `docs/adr/0001-mit-main-gpl-submodule.md`。

## 目錄地圖

| 路徑 | 內容 |
|---|---|
| `src/wifi_security/cases/` | 案例章節建置、GUI 驅動（`ptdriver`）、證據驗證、修復腳本、錄影腳本資產 |
| `src/wifi_security/video/` | 成片、簡報、文件、圖卡、旁白、字幕管線 |
| `src/wifi_security/paths.py` | 中央路徑接縫（根目錄/資料層/子模組/外部檔案/環境變數） |
| `artifacts/` | 資料層。**追蹤中**的文字資產：`wifi-security.srt`、`video/{script*,timestamps.json,cues.md}`、`*conclusion.md`、`verification-report.md`。**本機媒體（不入庫）**：錄影、`.pkt`、旁白 wav、靜幀、成片 `wifi-security.{mp4,pdf,pptx,docx}`（見 `.gitignore`） |
| `third_party/packet-tracer-pkt-format/` | pt9 解碼器子模組（GPL） |
| `third_party/CosyVoice/` | CosyVoice 子模組（Apache-2.0，含巢狀 Matcha-TTS） |
| `models/` | TTS 模型權重（untracked，約 9 GB，由 `download_tts_model` 下載） |
| `.venv/` | uv 建立的虛擬環境（untracked，約數 GB） |
| `tests/` | `paths` 接縫測試（`uv run python -m unittest tests.test_paths`；需先 init 子模組，否則部分測試 skip 並提示） |
| `docs/adr/` | 架構決策紀錄 |
| `.scratch/` | 正式收錄的規格與工單（**不是暫存目錄**；`clean-rebuild/` 為報告規格，`uv-src-restructure/` 為重構歷史） |
| `GLOSSARY.md` | 領域詞彙表 |
