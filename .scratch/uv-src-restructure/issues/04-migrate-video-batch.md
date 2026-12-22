# 04: 遷移批次 B — 影片建置程式碼入套件

**What to build:** 成片、簡報、文件、圖卡、旁白合成與字幕對齊/驗證腳本遷入套件的 video 子套件；範本路徑、ASR 模型目錄、CosyVoice 目錄改經環境變數（fallback 現行位置）；旁白後製輔助腳本所有權在此票確認——是自有改為套件內模組呼叫（移除外部 venv 子進程依賴），否則維持外部並文件化。tracked 資料檔（脚本、cues、timestamps）留在資料層原位，腳本改經 `paths` 模組指向。

**Blocked by:** 01 Expand — uv 專案骨架與中央路徑接縫

**Status:** completed

- [x] video 子套件全部模組在 `uv sync` deck+asr 群組後可 import
- [x] 三個環境變數覆寫點皆生效且 fallback 正確；腳本內不再硬編碼使用者家目錄絕對路徑（fallback 常數除外）
- [x] 旁白輔助腳本所有權結論已記錄並落實（二擇一如 03 票規則）
- [x] 舊位置的影片腳本副本不再存在於 tracked 檔案中（死腳本的刪除屬 05 票）

## Completion report

- 9 支影片腳本遷入 video 子套件（build_deck_v2/update_slides 亦遷移，刪除屬 05 票）；資料檔留在 artifacts/video/ 原位，路徑改經 paths（VIDEO_DIR/CASES_DIR 新增）。
- 環境變數覆寫：SMART_PHARMA_TEMPLATE、ASR_MODEL_DIR、COSYVOICE_DIR 已生效且 fallback 正確；R04 修復後 PROMPT_WAV/SHAPE_ONE/VENV_PY 亦收進 paths fallback（VOICE_PROMPT_WAV/SHAPE_ONE/COSY_VENV_PYTHON），video 目錄內無 parents[] 與硬編碼家目錄路徑殘留。
- 所有權結論：shape_one 無標頭、無法確認自有 → 維持外部並記入 NOTICE §6（與 03 票 §5 同一安全預設）。
- Import 驗證詮釋：8/9 模組於 uv deck+asr 環境 import 通過；synth_narration2 頂層 import torch/CosyVoice，依 spec「tts 群組僅驗 lock 解析」以既有 cosy-venv + PYTHONPATH=src import 驗證通過（SYNTH_OK）。verify_srt 為無 main guard 的舊式腳本模組，import 時執行循序驗證（唯讀），結果 147 cues 通過。
