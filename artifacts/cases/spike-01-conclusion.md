# Spike 01 結論：拖拉新增、改名、拉線（Ticket 01）

結論：**PASS**。空白畫布上以真實滑鼠拖拉（XTest 按住＋分步移動＋放開）新增裝置、GUI 改名、Automatic 拉線三件事全數在 GUI 完成，不需要 Script Engine 退路。可重跑 harness：`_lib/spike_drag.py`（先殺 PT 開空白、依序拖 AP→改名 SpikeAP→拖 Laptop→拉線→存檔，最後解碼存檔驗證），連續兩次完整流程 PASS。

## 驗證證據

- 錄影：`spike-01/spike-drag.mp4`（42 秒，只錄 PT 視窗）完整呈現空白畫布→拖入 AP→改名編輯器→拖入 Laptop→拉線→Save 對話框→連線完成。
- 存檔解碼：`spike-01/spike-drag-test.pkt` 解出裝置 SpikeAP（AccessPoint-PT）＋Laptop0（Laptop-PT），嚴格驗證只含這兩台使用者裝置（不計內建 PDD0）與唯一一條 Port 0 ↔ FastEthernet0 連線（端點已解析核對）。
- Mailbox 列舉改為非主證據：一次啟動 bridge module 的 GUI 點擊誤觸 Exam Player 彈窗導致逾時，故驗證改走「存檔解碼」主 seam（spec Testing Decisions 的第一 seam）。

## 量測座標（1920×1080 最大化，後續章節沿用）

- Wireless Devices 子類別 (140,1015)；End Devices 類別 (55,935)；Connections 類別 (125,935)，Automatic 線材 (265,935)。
- 模型圖示：AccessPoint-PT (531,935)、Laptop-PT (303,935)、PC-PT (265,935)、WLC (455,935)、3702i (341,935)。
- 裝置放置後圖示中心約落點 (x−15, y−10)；名稱行在圖示中心下方約 +46px，慢速雙擊（間隔 1.2 秒）開行內改名編輯器，快雙擊會開裝置視窗。
- AP 埠彈出選單在 AP 圖示中心右方約 (+45,−5)。

## 關鍵發現（影響後續章節定義）

1. **Power Distribution Device0 是 PT 內建、不可在 Logical 畫布移除**：全新空白畫布拖兩台裝置存檔，解出仍含 PDD0（畫面外座標 3899,3900、零連線）。它存在於每個 PT 存檔、Logical 視角看不到。後續「乾淨 .pkt」應定義為 Logical 可見裝置乾淨；PDD0 若要連 XML 都移除需另行評估（PT 重存可能再產生），本票不處理。
2. **AP↔PC 直通線被 PT 拒絕**（Connection Error），必須用 Automatic 線材（自動選交叉）。`connect_auto` 已固化此流程；注意須先選 Connections 類別再點 Automatic 圖示，順序錯會點到 End Devices 的 PC 圖示誤放裝置。
3. **全新拖入的 Laptop-PT 預設沒有 Wireless0**（只有 FastEthernet0＋Bluetooth）。章節內筆電無線模組須在錄影中另外安裝/替換（Physical 分頁模組拖放），列入章節票的建置步驟，spike 不處理。
4. PT 視窗在無檔案啟動時就是真空白（無預設裝置），章節開頭的「File→New」不是必要步驟，空白啟動即可；但錄影規範仍要求畫面先呈現空白畫布。
