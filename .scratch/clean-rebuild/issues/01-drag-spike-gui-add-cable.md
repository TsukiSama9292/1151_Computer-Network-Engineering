# 01: 拖拉 Spike — 空白畫布 GUI 新增、改名、拉線

**What to build:** 在起始空白畫布上以真實滑鼠操作驗證 Packet Tracer 是否接受拖拉新增裝置，作為所有案例章節錄影手法的生死閘門：通過才用真人拖拉錄影，失敗才依 spec 退用鏡頭前指令新增。此票只驗證可行性，錄影不進成片。

**Blocked by:** None (can start immediately)

**Status:** completed

- [x] 在空白畫布以滑鼠拖拉新增 1 台 AP 與 1 台筆電，全程不用 MCP 或指令新增
- [x] 以 GUI 完成裝置改名（SpikeAP）與一條銅線連接（Automatic），三件事都在畫面上完成
- [x] 記錄明確結論（通過）與失敗證據；未啟用指令新增退路
- [x] Spike 錄影/檔案被明確標記為驗證素材（spike-01/），不會被誤用為成片章節


## Completion report

- 拖拉/改名/拉線三準則全過；可重跑 harness（`_lib/spike_drag.py`）從空白畫布完整跑完並以存檔解碼驗證 PASS，證據見 `artifacts/cases/spike-01-conclusion.md` 與 `spike-01/`。
- 新增可重用原語於 `_lib/xt.py`：`drag_and_drop`、`rename_device`、`connect_auto`、`save_as`（含 CLI 動作）。
- 關鍵新知：PT 存檔必含畫面外 Power Distribution Device0（內建模板裝置，後續「乾淨」依 Logical 可見裝置認定）；AP↔PC 須用 Automatic 線材；新拖入 Laptop-PT 無 Wireless0，章節需在鏡頭前加模組。
