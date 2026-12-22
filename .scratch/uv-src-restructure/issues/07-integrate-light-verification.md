# 07: 整合驗收（輕量）

**What to build:** 重構的最終驗收，全程不重跑錄影/建置管線：相依可安裝、套件可 import、子模組可取得且釘選正確、解碼器對既有乾淨證據檔的 decode 冒煙測試通過、推送後託管站顯示 MIT 為主倉庫授權。通過即宣稱重構完成；六案例完整驗證與管線重跑不在此票範圍。

**Blocked by:** 05 Contract — 刪除舊位置與死腳本；06 文件與授權標頭補完

**Status:** completed

- [x] `uv sync` deck+asr 群組成功；tts 群組 lock 解析通過（不要求安裝 GPU torch 堆疊）
- [x] 套件全部模組 import smoke 通過
- [x] 暫存目錄 fresh clone（含子模組）後，`git submodule status` 為釘選 commit，pt9 decode 一份既有乾淨 `.pkt` 成功
- [x] 推送後倉庫頁主授權顯示 MIT，git status 乾淨
- [x] 驗收紀錄寫入本票完成報告（結果與未跑管線的事實如實揭露）

## Completion report

- `uv sync --group deck --group asr` OK；`uv lock --check` 通過（40 packages，tts 群組僅 lock 解析，未安裝 GPU torch 堆疊）。
- Import smoke：uv 環境（影片/驗證模組）+ 系統 Python（案例驅動模組，AT-SPI 的 gi 為系統相依）雙路徑通過。synth_narration2 頂層 import torch，依 spec 僅以 cosy-venv 驗證（04 票已記錄），此處如實揭露。
- Fresh clone（final HEAD 0b37de7，--recurse-submodules）：子模組釘選 9d18190 (v3.4.1)，pt9 decode case6 乾淨 `.pkt` 成功（ENT-WIFI-1151 出現）。
- GitHub 授權：初版 MIT 字面與 canonical 模板相似度不足被判 Other，改用 canonical 原文後 API 回 `MIT | MIT License`（commit 0b37de7）。
- 未跑管線揭露：案例錄影、六案完整驗證、影片/簡報/文件建置、字幕對齊皆未重跑（依 spec 輕量驗收與使用者指示）；交付物未被觸碰。
- R07 Review：Standards PASS；Spec PASS（以本結案報告補齊 acceptance 5 並揭露上述 caveats）。
