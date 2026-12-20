# Case6 結論 — Enterprise 錯誤密碼完整案例章節（Ticket 09）

驗證環境：Packet Tracer 9.0.1，與 Case4 相同堆疊自空白畫布重建。
交付：`clean/case6-enterprise-wrong.pkt`、`recordings/clean/case6-enterprise-wrong.mp4`。

## Runtime 結果（通過）

- 五台裝置完整重建、LAP 註冊、WLC/RADIUS 設定入鏡（半套不接受條款滿足）。
- 筆電以 alice 帳號輸入**錯誤密碼** `wrongpass1151`（鏡頭前於 Wireless0
  設定中可辨識為錯誤值，與正確密碼 `alicepass1151` 明確不同）。
- RADIUS 拒絕路徑：Link Information 顯示 **No association**、無有效 IP，
  `ipconfig /renew` 回報 DHCP request failed，ping RADIUS 伺服器
  **四次全逾時（100% loss）**（錄影可見）。
- 對應 Q3：Reject 即拒絕，驗證不過不放行、無金鑰無加密。

## Simulation Access-Reject 與凍結風險處置

章尾於存檔後嘗試 Simulation 捕捉（播放事件清單），未見 Access-Reject
事件列（PT 9.0.1 WLC re-auth 幀未進事件清單；過程中開啟了篩選器對話框）。
因 PT 錯誤密碼重試有凍結 GUI 之已知風險，本章先以 Realtime 拍齊關鍵
證據並存檔，再嘗試 Simulation，故凍結未影響交付。既有先前 Reject 證據
（`artifacts/sim-case6-reject.txt`，舊拓撲 RADIUS 決策軌跡）僅作支持參考，
不取代本章畫面。字幕註記遞延 Ticket 11。

## 離線修復揭露（同 Case4/5 處置）

原始存檔另有 WLC internal DHCP pool×2 與 LAP `PRIMARY_AC` 未持久化
（原因同 Case4 結論），已以 `_lib/repair_enterprise_pkt.py` 離線注入
並揭露，verifier 現為 **69 PASS / 0 FAIL**（含錯誤密碼 profile 與
無租約檢查），PT 重開載入正常。錄影未修改。
