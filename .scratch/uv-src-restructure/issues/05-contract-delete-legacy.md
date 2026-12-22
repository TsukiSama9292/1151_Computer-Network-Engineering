# 05: Contract — 刪除舊位置與死腳本

**What to build:** 收縮階段：三支死腳本刪除（已被取代的舊版 deck 建置、讀取已消失暫存截圖的 updater、綁定無關外部 bridge 協定的舊 verifier），舊目錄清空後移除；刪除後倉庫 tracked Python 只剩套件內程式碼與子模組內容，無任何腳本再以舊位置或消失的暫存路徑為前提。

**Blocked by:** 03 遷移批次 A — 案例自動化程式碼入套件；04 遷移批次 B — 影片建置程式碼入套件

**Status:** completed

- [x] 三支死腳本不在 tracked 檔案中，全倉 grep 無指向已消失暫存路徑的引用
- [x] `git ls-files` 的 Python 檔案全數位於套件目錄或子模組內（tests/ 接縫測試除外，見結案報告）
- [x] 全倉無殘留的相對父目錄路徑推算（`parents[...]` 形式），路徑皆經中央 `paths` 模組或套件相對引用
- [x] 資料層與交付物未被觸碰（本機媒體與 tracked 資料檔位置不變）

## Completion report

- 三支死腳本刪除（634 行），全倉 tracked 檔案無指向已消失暫存/bridge 路徑的引用；src/ 無 parents[] 殘留（paths 的向上探測為設計本身）。刪除後 import smoke：uv 環境影片/驗證模組 OK、系統 Python 案例模組 OK（AT-SPI 的 gi 為系統相依，uv venv 無法 import ptdriver，屬預期邊界，06 票 README 明載）。
- 字面落差揭露：`tests/test_paths.py` 依 TDD 慣例位於根目錄 tests/（01 票既定、wheel 不收），故「Python 檔案全數位於套件目錄」一項僅此例外——生產程式碼（套件）全數在 src/，此測試檔為預同意接縫的驗證資產而非產品程式碼。若需字面 compliance 可於後續票面調整，本票不刪測試。
