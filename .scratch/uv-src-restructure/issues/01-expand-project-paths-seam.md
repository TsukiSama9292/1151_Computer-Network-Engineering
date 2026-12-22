# 01: Expand — uv 專案骨架與中央路徑接縫

**What to build:** 正式 uv 專案成立：manifest 宣告 deck/asr/tts 三個相依群組並產生 lockfile，套件骨架就位，中央 `paths` 模組成為根目錄探測、資料層位置、暫存目錄、解碼器位置的唯一來源，環境變數覆寫（範本、ASR 模型、CosyVoice 目錄）皆有現行位置 fallback。此票只新增不搬遷：既有腳本原封不動、仍以原方式運行（expand 階段）。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] `uv lock` 對三個相依群組解析成功（tts 群組此票只驗 lock 解析，不實際安裝 GPU torch 堆疊）；若 pinned interpreter 無相容 wheel，明確回報不硬裝
- [ ] 從任意巢狀工作目錄 import `paths` 模組，根目錄探測、資料層與暫存目錄常數皆指向真實位置
- [ ] 三個環境變數覆寫皆生效，未設定時 fallback 回現行位置
- [ ] 既有腳本未被修改、未搬遷，舊位置檔案全數保留
