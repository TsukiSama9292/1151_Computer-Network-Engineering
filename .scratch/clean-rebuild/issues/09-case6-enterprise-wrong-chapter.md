# 09: Case6 Enterprise 錯誤密碼完整案例章節

**What to build:** Enterprise 錯誤密碼的完整案例章節：從起始空白畫布完整重建 WLC 堆疊（不承接前章），伺服器備有 alice 帳號，筆電以 alice 錯誤密碼嘗試連線，畫面呈現 RADIUS 拒絕路徑、無法關聯、ping 全逾時，結尾存成乾淨 .pkt。因 PT 錯誤密碼重試可能凍結 GUI，錄影需搶在凍結前拍下關鍵畫面。

**Blocked by:** 07 號 Case4 Alice Enterprise 完整案例章節

**Status:** done (see TODO.md; pool/LAP fields restored by disclosed offline repair)

- [x] 從空白畫布完整重建五台堆疊並完成註冊與設定（半套不接受）
- [x] 筆電輸入錯誤密碼的步驟入鏡且可辨識為錯誤值（wrongpass1151）
- [x] Link Information 顯示 No association、無有效 IP，ping 四次全逾時
- [x] 章尾嘗試加拍 Simulation 的 Access-Reject（已嘗試播放，未拍到事件列；先存檔再嘗試以避凍結，Reject 以畫面證據為準，註記遞延 Ticket 11）
- [x] 鏡頭前存檔產出只含本案例裝置的乾淨 .pkt，重開可核對設定（pool/LAP 欄位經揭露之離線修復，見 case6 結論）
- [x] 本章結論一句對應 Q3（Reject 即拒絕、驗證不過不放行）（結論句落點於成片配音，見 Ticket 10/11）
