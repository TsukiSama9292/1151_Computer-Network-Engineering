# Todo — uv src 重構（Tickets 01–07 + 每票 Code Review）

依賴順序執行；每票：實作（TDD 於預同意接縫）→ code-review（Standards/Spec 雙軸）→ 修復 → commit + push。
Spec: `spec.md`（ready-for-agent）。ADR: `docs/adr/0001-mit-main-gpl-submodule.md`。

- [x] 01 Expand — uv 專案骨架與中央路徑接縫（Blocked by: 無）
- [x] R01 Code Review（01）
- [x] 02 授權落地與 pt9 子模組（Blocked by: 01）
- [x] R02 Code Review（02）
- [x] 03 遷移批次 A — 案例自動化程式碼入套件（Blocked by: 01, 02）
- [x] R03 Code Review（03）
- [x] 04 遷移批次 B — 影片建置程式碼入套件（Blocked by: 01）
- [x] R04 Code Review（04）
- [ ] 05 Contract — 刪除舊位置與死腳本（Blocked by: 03, 04）
- [ ] R05 Code Review（05）
- [ ] 06 文件與授權標頭補完（Blocked by: 03, 04）
- [ ] R06 Code Review（06）
- [ ] 07 整合驗收（輕量）（Blocked by: 05, 06）
- [ ] R07 Code Review（07）
