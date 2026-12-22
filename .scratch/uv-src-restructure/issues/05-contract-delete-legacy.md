# 05: Contract — 刪除舊位置與死腳本

**What to build:** 收縮階段：三支死腳本刪除（已被取代的舊版 deck 建置、讀取已消失暫存截圖的 updater、綁定無關外部 bridge 協定的舊 verifier），舊目錄清空後移除；刪除後倉庫 tracked Python 只剩套件內程式碼與子模組內容，無任何腳本再以舊位置或消失的暫存路徑為前提。

**Blocked by:** 03 遷移批次 A — 案例自動化程式碼入套件；04 遷移批次 B — 影片建置程式碼入套件

**Status:** ready-for-agent

- [ ] 三支死腳本不在 tracked 檔案中，全倉 grep 無指向已消失暫存路徑的引用
- [ ] `git ls-files` 的 Python 檔案全數位於套件目錄或子模組內
- [ ] 全倉無殘留的相對父目錄路徑推算（`parents[...]` 形式），路徑皆經中央 `paths` 模組或套件相對引用
- [ ] 資料層與交付物未被觸碰（本機媒體與 tracked 資料檔位置不變）
