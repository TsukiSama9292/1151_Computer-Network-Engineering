# 03: 遷移批次 A — 案例自動化程式碼入套件

**What to build:** 案例章節建置、GUI 驅動、X11 輔助、證據驗證、企業修復與錄影腳本資產遷入套件的 cases 子套件，腳本間引用改為套件內 import、`sys.path` 注入移除，舊位置副本由搬遷一併消除（git 保留歷史脈絡）。範圍外仍在倉庫外注入的兩個 GUI 輔助模組，先在此票確認所有權：是自有腳本才收進套件，否則維持外部引用並文件化。

**Blocked by:** 01 Expand — uv 專案骨架與中央路徑接縫；02 授權落地與 pt9 子模組

**Status:** completed

- [x] cases 子套件全部模組可 import（系統相依部分以系統 Python 驗證、套件安裝後以模組方式執行）
- [x] 腳本不再以相對父目錄推算倉庫路徑，改經中央 `paths` 模組
- [x] 輔助模組所有權結論已記錄並落實（收入套件或外部文件化，二擇一）
- [x] 舊位置的案例腳本副本不再存在於 tracked 檔案中

## Completion report

- 14 支 .py + record_window.sh 全數遷入 cases 子套件；import 全數套件化，舊位置 tracked 副本消除。驗證：import smoke 全過、case3/case4 verifier PASS、verify_design_table 7/7、wheel 建置確認含 record_window.sh。
- 所有權結論（本票檢查點）：atspi_probe/xtest 無著作權標頭、無法確認為自有作品 → 依 spec 安全預設維持外部引用，結論記錄於 NOTICE §5，系統相依細節待 06 票 README 補完。
- R03 Review 修復：record_window.sh 改經 paths 的 importlib.resources 定位（ptdriver/spike_drag 共用）、死 import 清除、import 位置整理、.venv/ 加入 .gitignore。verify_case.py 已隨遷移入套件，預定 05 票刪除。
