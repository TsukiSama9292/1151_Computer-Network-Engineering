# 06: 文件與授權標頭補完

**What to build:** 授權完整性最後一哩：全部自有 Python 與 shell 腳本補 SPDX MIT 標頭；根目錄 README 完整章節——專案簡介、快速開始（含子模組 clone 與更新流程）、Python 相依群組與系統前置需求（X11/AT-SPI 工具、編碼工具、應用程式、模型目錄）、環境變數清單、各管線階段的模組執行指令、授權邊界說明、目錄地圖。領域詞彙表不動（工具術語只出現在 README/NOTICE/ADR）。

**Blocked by:** 03 遷移批次 A — 案例自動化程式碼入套件；04 遷移批次 B — 影片建置程式碼入套件

**Status:** completed

- [x] 套件內每個自有 `.py`/`.sh` 檔首含 SPDX MIT 標頭；子模組檔案標頭維持原 GPL 不動
- [x] README 各指令可直接複製執行（路徑為套件模組形式），系統前置需求與環境變數章節完整
- [x] README 明載子模組釘選政策：手動按需升級、升級須重跑案例驗證
- [x] `GLOSSARY.md` 未被修改

## Completion report

- 26 支自有檔案（src 套件 py/sh + tests 接縫測試）補 SPDX MIT 標頭，子模組 GPL 原封不動。
- README 完整章節：快速開始（含子模組）、系統前置需求、三群組、7 環境變數表、各管線模組指令、子模組政策（手動按需 + 升級重驗六案）、授權邊界、目錄地圖。GLOSSARY.md 未修改（diff 確認）。
- R06 Review 修復：快速開始移除 --remote、測試指令改 uv run、deck 指令補 --group deck、synth 指令改用 COSY_VENV_PYTHON、補 build_diagrams/repair 指令、paths docstring 補齊 7 環境變數、授權 bullet 補 NOTICE §2/§6。
