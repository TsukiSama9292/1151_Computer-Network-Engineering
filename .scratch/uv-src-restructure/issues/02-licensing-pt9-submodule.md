# 02: 授權落地與 pt9 子模組

**What to build:** 授權狀態一次到位：根目錄 MIT LICENSE（涵蓋自有 tracked 內容）、NOTICE 一行一項聲明第三方邊界、孤兒授權檔連同空目錄刪除（出處保留為 NOTICE 一行致謝）；pt9 解碼器由 vendor 副本改為釘選固定 commit 的 git 子模組（GPL 與著作權完整保留在子模組內），驗證/修復腳本的解碼器路徑改經中央 `paths` 模組取得。

**Blocked by:** 01 Expand — uv 專案骨架與中央路徑接縫

**Status:** completed

- [x] 根目錄 MIT LICENSE 存在；NOTICE 列明 pt9（GPL 子模組）、AI_Animation 致謝、Smart-Pharma 範本、CosyVoice 外部相依
- [x] 孤兒授權檔與其空目錄已刪除，倉庫不再含無對應程式碼的授權文字
- [x] 子模組釘選值經上游複查（tag 或既定 commit），`git submodule status` 顯示釘選 commit；vendor 副本已移除
- [x] 子模組內的 pt9 標頭與 LICENSE 完整，decode 一份既有乾淨 `.pkt` 通過（消費腳本路徑改經 `paths` 後行為不變）

## Completion report

- 根目錄 MIT LICENSE（© 2026 TsukiSama9292）+ NOTICE 四項邊界；孤兒 animations/ 授權檔刪除（致謝移入 NOTICE §2）；pyproject 加 license 欄位。
- pt9 子模組釘選 tag v3.4.1（commit 9d18190，ls-remote 複查）；vendor 副本刪除。case1/case2 verifier 經子模組 pt9 PASS 冒煙。
- R02 Review 修復：移除 paths 的 vendor fallback 死分支；四消費者 fallback 收窄 ImportError。殘留 per-script fallback 為遷移期安排，03 票入套件後直接 import paths 而移除。
