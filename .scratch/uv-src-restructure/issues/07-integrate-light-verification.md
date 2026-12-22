# 07: 整合驗收（輕量）

**What to build:** 重構的最終驗收，全程不重跑錄影/建置管線：相依可安裝、套件可 import、子模組可取得且釘選正確、解碼器對既有乾淨證據檔的 decode 冒煙測試通過、推送後託管站顯示 MIT 為主倉庫授權。通過即宣稱重構完成；六案例完整驗證與管線重跑不在此票範圍。

**Blocked by:** 05 Contract — 刪除舊位置與死腳本；06 文件與授權標頭補完

**Status:** ready-for-agent

- [ ] `uv sync` deck+asr 群組成功；tts 群組 lock 解析通過（不要求安裝 GPU torch 堆疊）
- [ ] 套件全部模組 import smoke 通過
- [ ] 暫存目錄 fresh clone（含子模組）後，`git submodule status` 為釘選 commit，pt9 decode 一份既有乾淨 `.pkt` 成功
- [ ] 推送後倉庫頁主授權顯示 MIT，git status 乾淨
- [ ] 驗收紀錄寫入本票完成報告（結果與未跑管線的事實如實揭露）
