# Case5 結論 — Bob Enterprise 完整案例章節（Ticket 08）

驗證環境：Packet Tracer 9.0.1，與 Case4 相同堆疊自空白畫布重建。
交付：`clean/case5-enterprise-bob.pkt`、`recordings/clean/case5-enterprise-bob.mp4`。

## Runtime 結果（通過）

- 五台裝置完整重建並接線（規格同 Case4，半套不接受條款滿足）。
- RADIUS 伺服器建立 bob 帳號並與 alice 並存（AAA 表鏡頭前建立兩帳號，
  解碼核對 alice/bob 密碼皆正確）。
- 筆電以 **bob**（非 alice）帳密完成 WPA2-Enterprise 關聯，Link Info／
  More Info、ipconfig 顯示取得 VLAN30 位址（192.168.30.10–20），
  ping RADIUS 伺服器四個 Reply（錄影可見）。
- 對應 Q2：密碼由共用改為每人獨立帳號，中央可管理／撤銷。

## 離線修復揭露（同 Case4 處置）

原始鏡頭前存檔有 3 項未持久化：WLC internal DHCP pool×2（PT 9.0.1 GUI
建立路徑故障）與 LAP `PRIMARY_AC`（新鮮頁面提交遺失）。已以
`_lib/repair_enterprise_pkt.py` 離線注入並重新編碼，verifier 現為
**69 PASS / 0 FAIL**，並已以 PT 實際重開驗證可正常載入。錄影未修改，
其中可見 GUI 建立失敗與欄位輸入過程；runtime 租約由 Switch VLAN30
pool 提供（D-ENT-1 A），LAP 註冊經 CAPWAP discovery 實際發生。
