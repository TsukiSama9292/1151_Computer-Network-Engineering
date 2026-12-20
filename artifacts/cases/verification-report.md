# Verification Report — clean-rebuild 最終驗收（Ticket 13，學生確認前）

驗證環境：Packet Tracer 9.0.1；解碼器 pt9.py（byte-exact roundtrip）；
成片 artifacts/wifi-security-1151-cleanrebuilt.mp4（305.7 秒，1920x1080）。

## 六份乾淨 .pkt 一致性

| 案例 | 檔案 | verifier | 重開（PT 9.0.1） | 案例結果 |
|---|---|---|---|---|
| 1 Open | case1-open.pkt | PASS 0 FAIL | 原始建立（未修復） | 無密碼關聯、DHCP 192.168.20.100–110、ping Successful |
| 2 PSK 正確 | case2-psk-correct.pkt | PASS 0 FAIL | 原始建立（未修復） | WPA2-Personal 關聯、192.168.10.100–110、ping 4 Reply |
| 3 PSK 錯誤 | case3-psk-wrong.pkt | PASS 0 FAIL | 原始建立（未修復） | No association、APIPA、ping 全逾時 |
| 4 Alice | case4-enterprise-alice.pkt | PASS 0 FAIL* | 已實測重開正常 | WPA2-Enterprise alice、192.168.30.10、ping 4 Reply |
| 5 Bob | case5-enterprise-bob.pkt | PASS 0 FAIL* | 已實測重開正常 | WPA2-Enterprise bob、192.168.30.x、ping 4 Reply |
| 6 錯誤密碼 | case6-enterprise-wrong.pkt | PASS 0 FAIL* | 已實測重開正常 | No association、無租約、ping 全逾時 |

* Case4–6 的 WLC internal pool 與 LAP PRIMARY_AC 兩欄位經揭露之離線
injection 修復（見各案例結論文件；錄影未更動）。裝置清單皆只含本案例
裝置（PT 內建 Power Distribution Device0 除外，verifier 已排除）。

## 每章證據（抽幀複核）

- Case1／小題 1-a（成片 01:00–01:23）：Simulation ping 事件流＋結論字幕。
- Case2／小題 1-b（01:23–01:49）：路由器設定畫面＋結論字幕；錄影含 LinkInfo/IP/ping。
- Case3／小題 1-c（01:49–02:15）：無法關聯結論段（Simulation 只顯示空轉事件）＋
  錄影內 No association/APIPA/ping 逾時畫面。
- Case4／小題 2-a（02:28–03:15）：LAP 設定、ENT LinkInfo（192.168.30.10、WPA2-Enterprise）、
  ping 4 Reply、存檔對話框皆入鏡。
- Case5／小題 2-b（03:15–03:43）：同堆疊重建、bob 關聯、ping 成功（錄影）。
- Case6／小題 3-a（03:43–04:05）：錯誤密碼設定、DHCP request failed、ping 逾時；
  Simulation Access-Reject 未拍到（已嘗試，字幕註記見成片結論段）。

## 成片與簡報規格

- 成片：1920x1080、h264 30fps、AAC 48kHz stereo、305.7 秒；
  燒錄字幕與外掛 SRT 同源（build_film.py 由 timeline 生成 cues）。
- 簡報：11 頁 PPTX 與 11 頁 PDF 一致；第 9 頁矩陣含各章成片時間戳
  與對應乾淨 .pkt 檔名（渲染複核無溢出）。
- 動畫橋段：Case3 後（B1）與 Case6 後（B2）各一，不取代操作畫面。

## 待學生確認（未勾選前不宣稱完成）

- [ ] 學生親自看完整片並實聽克隆配音後明確確認通過（Ticket 13 閘門）。
- [ ] 舊交付物去留：舊母檔 wifi-security-1151.pkt/.sh 系列、舊成片
  wifi-security-1151.mp4、舊截圖 artifacts/screenshots/ ——
  建議保留於 git 歷史/gitignore 現況，不另刪除，待驗收會議定案。

## 已知落差（彙總，無隱藏跳過）

1. WLC DHCP pool 與 LAP PRIMARY_AC：錄影原始存檔未持久化，已離線修復
   並揭露（Case4–6 結論文件）；runtime 證據完整。
2. Simulation Access-Accept（Case4）與 Access-Reject（Case6）未拍到事件列；
   票面 fallback 以 LinkInfo＋IP＋ping 為準，字幕已含結論說明。
3. 成片章節採窗口蒙太奇（設定段加速保留、證據段低速），非連續即時播放；
   操作點擊本身維持即時速度，等待死空氣已去除。
