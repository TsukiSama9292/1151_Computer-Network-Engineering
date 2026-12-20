# 06: Case3 PSK 錯誤完整案例章節

**What to build:** WPA2-Personal 錯誤密碼案例的完整案例章節：從起始空白畫布完整重建與 Case2相同的三台拓撲（不承接 Case2 錄影），路由器設定同 Case2，但筆電輸入錯誤密碼，畫面呈現無法關聯、取得 link-local 位址、ping 全逾時，結尾在鏡頭前存成乾淨 .pkt。

**Blocked by:** 04 號 Case1 Open 完整案例章節（管線已證明）

**Status:** completed

- [x] 從空白畫布完整重建，不沿用 Case2 的畫面或拓撲檔（半套不接受）
- [x] 筆電輸入錯誤密碼的那一步入鏡且可辨識為錯誤值
- [x] Link Information 畫面顯示 No association，IP 為 169.254.x.x，無有效網路位址
- [x] ping 四次全逾時（100% loss），結果可讀
- [x] 鏡頭前存檔產出只含本案例裝置的乾淨 .pkt，重開可核對錯誤密碼狀態
- [x] 本章結論一句對應 Q1（密碼錯在驗證階段即失敗，後續無金鑰無加密）

## Completion report

- 證據（主要 seam 雙證據）：
  - 乾淨存檔 `artifacts/cases/clean/case3-psk-wrong.pkt`（56,422 bytes）：`verify_clean_case.py case3` → PASS（0 failed）。可見裝置僅 `HomeRouter`/`HomeLaptop`/`HomeServer`；銅線 `HomeRouter GigabitEthernet 1 ↔ HomeServer FastEthernet0`；HomeRouter LAN `192.168.10.1/24`、SSID `HOME-WIFI-1151`、WPA2-PSK/AES、passphrase `homepass1151`、DHCP pool `192.168.10.100–110` max 11；HomeServer 靜態 `192.168.10.2/24` gw `.1`、DHCP 關閉；HomeLaptop WPC300N、active profile WPA2-PSK/AES 且 key 為錯誤值 `wrongpass1151`、DHCP enabled、IP `169.254.147.117` mask `255.255.0.0`（APIPA，無 192.168.10.x 有效租約）。
  - 一鏡到底錄影 `artifacts/cases/recordings/clean/case3-psk-wrong.mp4`（6,436,822 bytes；1920x1080 h264 30fps 8,938 frames 297.9s，全螢幕 x11grab）：開場 File→New 空白畫布→Simulation 模式（同 Case2 停用週期背景協定濾鏡，play speed 78）→三台裝置拖入/拉線（GigabitEthernet 1 ↔ FastEthernet0）→HomeRouter 與 Case2 相同設定（LAN 192.168.10.1、SSID HOME-WIFI-1151、WPA2-PSK/AES、passphrase homepass1151、max users 11）→HomeServer 靜態 192.168.10.2→HomeLaptop 加裝 WPC300N，介面設定 SSID HOME-WIFI-1151/WPA2-PSK/AES，密碼欄清楚輸入 `wrongpass1151`→失敗關聯事件播放（drained at 220.197 s）→`ipconfig /renew` 回報 `DHCP request failed.`（drained at 380.397 s）→`ipconfig` 顯示 Wireless0 Autoconfiguration IPv4 Address `169.254.147.117`、Subnet Mask `255.255.0.0`、Default Gateway `0.0.0.0`→PC Wireless Link Information 顯示「No association with access point」與「Adapter is Inactive」（此狀態無 More Info 按鈕）→ping 192.168.10.2 模擬播放（drained at 548.592 s）後顯示四次 `Request timed out.` 與 `Sent = 4, Received = 0, Lost = 4 (100% loss)`→鏡頭前 File→Save As 存檔。
  - 抽幀與 log：`/tmp/opencode/final-frames-fullscreen/`、`/tmp/opencode/verify-link/`、`/tmp/opencode/verify-keyframes/`、`/tmp/opencode/rec-clean-case3.log`。
- 建置腳本：`artifacts/cases/_lib/build_case3.py`（全 GUI XTest 操作；AT-SPI 僅唯讀定位），共用 `ptdriver.py`、`verify_clean_case.py`；本票修復 `launch_pt()` 等候主視窗 Map State IsViewable 再 focus（避免 X BadMatch 起始競態）、`verify_clean_case.py` 對 Case3 要求 APIPA `169.254.x.x` 並修正 HomeServer DHCP 檢查縮排；Case2 `verify_clean_case.py case2` 回歸 PASS。`record_window.sh` 已改為 1920x1080 全螢幕錄影；2026-12-20 依學生指示重新完整錄製本案（新檔取代先前 1920x1008 視窗裁切版）。
- 本章結論（對應 Q1）：密碼錯誤會在 WPA2-PSK 驗證/四次握手階段即失敗，不建立關聯、不衍生加密金鑰，因此無有效 IP 且後續封包無法傳送。
- 備註：本票在學生自主執行指令下先產出；Ticket 03 設計表的逐項核准與 D-ENT-1 裁決仍待學生最終於最終回報審定，並未宣稱 Ticket 03 已完成。
