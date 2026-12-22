# 04: 遷移批次 B — 影片建置程式碼入套件

**What to build:** 成片、簡報、文件、圖卡、旁白合成與字幕對齊/驗證腳本遷入套件的 video 子套件；範本路徑、ASR 模型目錄、CosyVoice 目錄改經環境變數（fallback 現行位置）；旁白後製輔助腳本所有權在此票確認——是自有改為套件內模組呼叫（移除外部 venv 子進程依賴），否則維持外部並文件化。tracked 資料檔（脚本、cues、timestamps）留在資料層原位，腳本改經 `paths` 模組指向。

**Blocked by:** 01 Expand — uv 專案骨架與中央路徑接縫

**Status:** ready-for-agent

- [ ] video 子套件全部模組在 `uv sync` deck+asr 群組後可 import
- [ ] 三個環境變數覆寫點皆生效且 fallback 正確；腳本內不再硬編碼使用者家目錄絕對路徑（fallback 常數除外）
- [ ] 旁白輔助腳本所有權結論已記錄並落實（二擇一如 03 票規則）
- [ ] 舊位置的影片腳本副本不再存在於 tracked 檔案中（死腳本的刪除屬 05 票）
