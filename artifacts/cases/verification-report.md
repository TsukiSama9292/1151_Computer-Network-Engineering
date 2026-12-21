# Verification Report — clean-rebuild 最終驗收（Ticket 13，學生確認前）

驗證環境：Packet Tracer 9.0.1；解碼器 pt9.py（byte-exact roundtrip，
工作區 `artifacts/tools/packet-tracer-pkt-format/`）；
成片 artifacts/wifi-security-1151-cleanrebuilt.mp4（301.4 秒，1920x1080）。
六章錄影與 .pkt 皆存於工作區 `artifacts/cases/recordings/clean/` 與
`artifacts/cases/clean/`（不經 /tmp）；本批為 2026-12-21 修正座標後重錄。

## 六份乾淨 .pkt 一致性（verifier 實測）

| 案例 | 檔案 | 錄影時長 | verifier | 重開（PT 9.0.1） | 案例結果 |
|---|---|---|---|---|---|
| 1 Open | case1-open.pkt | 460s | PASS 0 FAIL | 原始建立（未修復） | 無密碼關聯、DHCP 192.168.20.100–110、ping Successful |
| 2 PSK 正確 | case2-psk-correct.pkt | 619s | PASS 0 FAIL | 原始建立（未修復） | WPA2-Personal 關聯、192.168.10.100–110、ping 4 Reply |
| 3 PSK 錯誤 | case3-psk-wrong.pkt | 300s | PASS 0 FAIL | 原始建立（未修復） | No association、APIPA、ping 全逾時 |
| 4 Alice | case4-enterprise-alice.pkt | 861s | PASS 0 FAIL* | 已實測重開正常 | WPA2-Enterprise alice、192.168.30.10、ping 4 Reply |
| 5 Bob | case5-enterprise-bob.pkt | 860s | PASS 0 FAIL* | 已實測重開正常 | WPA2-Enterprise bob、192.168.30.x、ping 4 Reply |
| 6 錯誤密碼 | case6-enterprise-wrong.pkt | 839s | PASS 0 FAIL* | 已實測重開正常 | No association、無租約、ping 全逾時 |

* Case4–6 的 WLC internal pool 與 LAP PRIMARY_AC 兩欄位經揭露之離線
injection 修復（見各案例結論文件；錄影未更動，修復前備份存
artifacts/.tmp/repair-backups/）。裝置清單皆只含本案例
裝置（PT 內建 Power Distribution Device0 除外，verifier 已排除）。

## 每章證據（抽幀複核）

- Case 1（成片 01:04–01:29）：拖放裝置、AP/Server 設定、Simulation
  關聯/DHCP/ping 事件流、ipconfig 192.168.20.100、存檔入鏡。
- Case 2（01:29–01:55）：HomeRouter 設定、正確密碼關聯、DHCP、ping 4 Reply。
- Case 3（01:55–02:23）：錯誤密碼無法關聯、APIPA、ping 全逾時。
- Case 4（02:35–03:22）：WLC wizard、介面綁定 vlan30、LAP 註冊、
  alice EAP 關聯、LinkInfo（192.168.30.10）、ping 4 Reply、存檔入鏡。
- Case 5（03:22–03:47）：同堆疊重建、bob 關聯、VLAN30 租約、ping 成功。
- Case 6（03:47–04:09）：錯誤密碼設定、DHCP request failed、ping 逾時；
  Simulation Access-Reject 未拍到（已嘗試，字幕註記見成片結論段）。

## 成片與簡報規格

- 成片：1920x1080、h264 30fps、AAC stereo、301.4 秒；章節為真實錄影
  窗口蒙太奇（設定段加速、證據段低速），封面/主題/橋段/結尾為新簡報頁；
  字幕僅外掛 SRT（wifi-security-1151-cleanrebuilt.srt），畫面不燒錄字幕；
  字幕時間經 ASR（SenseVoice）逐條對齊至實際發音（align_srt.py）。
- 簡報：11 頁 PPTX 與 11 頁 PDF 一致；第 10 頁矩陣含新成片時間戳
  （01:04/01:29/01:55/02:35/03:22/03:47）與對應乾淨 .pkt 檔名。
- 動畫橋段：Case3 後（B1）與 Case6 後（B2）各一，不取代操作畫面。

## 待學生確認（未勾選前不宣稱完成）

- [ ] 學生親自看完整片並實聽克隆配音後明確確認通過（Ticket 13 閘門）。
- [x] 舊交付物已於清理階段移除（舊母檔/舊成片/舊截圖）；
  本批交付物皆在工作區 artifacts/ 下（媒體依約定只存本機、不入 Git）。

## 已知落差（彙總，無隱藏跳過）

1. WLC DHCP pool 與 LAP PRIMARY_AC：錄影原始存檔未持久化，已離線修復
   並揭露（Case4–6 結論文件）；runtime 證據完整。
2. Simulation Access-Accept（Case4）與 Access-Reject（Case6）未拍到事件列；
   票面 fallback 以 LinkInfo＋IP＋ping 為準，字幕已含結論說明。
3. 成片章節採窗口蒙太奇（設定段加速保留、證據段低速），非連續即時播放；
   操作點擊本身維持即時速度，等待死空氣已去除。
