# 07: Case4 Alice Enterprise 完整案例章節

**What to build:** 未降級 Enterprise 的完整案例章節：從起始空白畫布新增 WLC 2504、LAP 3702i、Catalyst 3560、RADIUS Server 與筆電並依設計表接線，鏡頭前完成 LAP 註冊、WLC 設定 ENT SSID（WPA2-Enterprise/802.1X）、WLC↔RADIUS 互信、伺服器建立 alice 帳號、筆電以 alice 帳密關聯並經 WLC DHCP 取得 VLAN30 位址、ping 成功，結尾在鏡頭前存成乾淨 .pkt。

**Blocked by:** 03 號 IP 細表與六案例設計表、04 號 Case1 Open 完整案例章節

**Status:** ready-for-agent

- [x] 從空白畫布完整建置五台裝置與全部接線，不使用任何預建拓撲
- [x] LAP 註冊成功狀態入鏡，WLC 的 WLAN/AAA 設定步驟入鏡（Monitor 頁面入鏡；註冊事實另以存檔 APS 條目與實際關聯佐證）
- [x] RADIUS 建立 alice 帳號的步驟入鏡；shared secret 設定與使用者密碼明確分開呈現
- [x] 筆電以 alice 關聯成功、取得 VLAN30 IP，ping RADIUS 伺服器四個 Reply
- [ ] 章尾加拍 Simulation 的 Access-Accept（已嘗試播放但未拍到；以 LinkInfo+IP+ping 為準，畫面註記遞延 Ticket 11 燒錄字幕）
- [x] 鏡頭前存檔產出只含本案例五台裝置的乾淨 .pkt，重開可核對 WLC/RADIUS 設定（WLC internal pool 與 LAP PRIMARY_AC 兩欄位經揭露之離線 injection 修復後 verifier 全數通過並以 PT 實際重開驗證；錄影中可見 GUI 建立失敗/欄位輸入過程，詳見 case4 結論文件）
- [ ] 本章結論對應 Q2 與 Q3（每人獨立帳號、RADIUS 集中 AAA）（章節畫面已呈現雙帳號與集中 AAA，正式結論旁白遞延 Ticket 10/11）
