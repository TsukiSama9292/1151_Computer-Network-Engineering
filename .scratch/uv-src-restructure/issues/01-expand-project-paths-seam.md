# 01: Expand — uv 專案骨架與中央路徑接縫

**What to build:** 正式 uv 專案成立：manifest 宣告 deck/asr/tts 三個相依群組並產生 lockfile，套件骨架就位，中央 `paths` 模組成為根目錄探測、資料層位置、暫存目錄、解碼器位置的唯一來源，環境變數覆寫（範本、ASR 模型、CosyVoice 目錄）皆有現行位置 fallback。此票只新增不搬遷：既有腳本原封不動、仍以原方式運行（expand 階段）。

**Blocked by:** None (can start immediately)

**Status:** completed

- [x] `uv lock` 對三個相依群組解析成功（tts 群組此票只驗 lock 解析，不實際安裝 GPU torch 堆疊）；若 pinned interpreter 無相容 wheel，明確回報不硬裝
- [x] 從任意巢狀工作目錄 import `paths` 模組，根目錄探測、資料層與暫存目錄常數皆指向真實位置
- [x] 三個環境變數覆寫皆生效，未設定時 fallback 回現行位置
- [x] 既有腳本未被修改、未搬遷，舊位置檔案全數保留

## Completion report

- `uv lock` 解析三群組共 40 packages（tts torch==2.3.1 lock-only，未安裝 GPU 堆疊）；asr 的 opencc 因註冊表缺套件移除（`align_srt` 有 fallback），與 spec 字面清單的落差在此揭露。
- 接縫測試 `tests/test_paths.py` 6 測全綠（使用者本輪指示 TDD，故與 spec「不另建測試套件」字面有落差，僅限此接縫的最小測試）。
- R01 Review 修復：ADR `third_party/` 拼字對齊、PT9_PY 改存在性 fallback（子模組落地自動切換）、root 探測改 cwd 優先、env 路徑抽 `_env_path` helper；LICENSE/NOTICE/SPDX 依票面排程屬 02/06 票，非本票缺失。
