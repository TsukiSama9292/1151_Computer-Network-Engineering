# 13: 最終驗收封裝與 Verification Report

**What to build:** 逐項驗證六份乾淨 .pkt、成片與簡報的一致性並產出驗收報告：每份乾淨 .pkt 重新開啟核對 SSID/安全模式/位址/RADIUS 帳號與案例結果，每章以 LinkInfo/IP/ping 抽幀佐證，成片與 PDF 通過規格檢查；報告交學生親自看完整片、實聽配音確認後才算完成，舊交付物去留在此定案。

**Blocked by:** 11 號成片組裝、12 號簡報與 PDF 同步更新

**Status:** ready-for-agent

- [x] 六份乾淨 .pkt 逐一重新開啟，裝置清單無不相關主機，設定與章節畫面一致（verifier 六案全 PASS；Case4–6 另以 PT 實際重開驗證）
- [x] 每章證據表完整：關聯畫面、取得 IP（或失敗狀態）、ping 結果（Reply/逾時）皆有抽幀佐證
- [x] 成片規格與字幕檢查通過，六章時間戳與簡報矩陣對應無誤
- [x] Verification Report 產出（逐案例通過/失敗與證據位置），無隱藏的跳過項目（artifacts/cases/verification-report.md）
- [ ] 學生看完整片並實聽配音後明確確認通過；未通過項目在同分支修正後重驗（待學生確認閘門）
- [ ] 依驗收結論決定舊髒 .pkt/舊成片/舊截圖的最終去留並執行（建議保留於 git 歷史，待閘門會議定案）
