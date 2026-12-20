# 05: Case2 PSK 正確完整案例章節

**What to build:** WPA2-Personal 正確密碼案例的完整案例章節：從起始空白畫布新增 HomeRouter、HomeLaptop、HomeServer 並連接，路由器設 HOME-WIFI-1151/WPA2-PSK/AES 並開 DHCP，筆電輸入正確密碼後取得 IP 並 ping 成功，結尾在鏡頭前存成乾淨 .pkt。

**Blocked by:** 04 號 Case1 Open 完整案例章節（管線已證明）

**Status:** completed

- [x] 從空白畫布完整重建三台裝置與連線，不承接 Case1 的拓撲
- [x] 路由器無線設定的每一步入鏡（SSID、WPA2-PSK/AES、passphrase、DHCP）
- [x] 筆電輸入正確密碼後畫面可見關聯、取得 Home 網段 IP
- [x] ping 目標成功（四個 Reply），結果可讀
- [x] 鏡頭前存檔產出只含本案例裝置的乾淨 .pkt，重開可核對 PSK 與 DHCP 設定
- [x] 本章結論一句對應 Q1 後半（PSK 驗證並建立加密金鑰）

## Completion report

- 證據（主要 seam 雙證據）：
  - 乾淨存檔 `artifacts/cases/clean/case2-psk-correct.pkt`（56,372 bytes）：`verify_clean_case.py case2` → PASS（0 failed）。可見裝置僅 `HomeRouter`/`HomeLaptop`/`HomeServer`；銅線 `HomeRouter GigabitEthernet 1 ↔ HomeServer FastEthernet0`；HomeRouter LAN `192.168.10.1/24`、2.4G SSID `HOME-WIFI-1151`、WPA2-PSK (`AUTHEN_TYPE 4`) / AES (`ENCRYPT_TYPE 4`, `WEP_PROCESS/ENCRYPTION 4`)、passphrase `homepass1151`、DHCP pool `192.168.10.100–110` max 11；HomeServer 靜態 `192.168.10.2/24` gw `.1`、DHCP 服務關閉；HomeLaptop WPC300N、active profile SSID/PSK/AES 正確、DHCP 取得 `192.168.10.100`。
  - 一鏡到底錄影 `artifacts/cases/recordings/clean/case2-psk-correct.mp4`（12,163,697 bytes；1920x1080 h264 30fps 18,543 frames 618.1s，全螢幕 x11grab）：開場 File→New 空白畫布→Simulation 模式（停用 STP/DTP/CDP/LACP/LLDP/PAgP/VTP 與 DHCPv6/ICMPv6/NDP 週期事件濾鏡，play speed 78）→三台裝置拖入/拉線（路由器 popup 明確選 GigabitEthernet 1、Server popup 選 FastEthernet0）→HomeRouter Config 設定 Display Name/LAN IP 與 Wireless 2.4G（SSID、WPA2-PSK、passphrase、AES）並於 GUI 設 max users 11/Save Settings→HomeServer 靜態 IP→HomeLaptop 加裝 WPC300N 與 WPA2-PSK profile→關聯/DHCP 播放（drained at 185.018 s）→`ipconfig /renew` 播放（drained at 398.224 s，IP 192.168.10.100）→PC Wireless Link Information「successfully connected」+ More Information（SSID HOME-WIFI-1151、WPA2-Personal、IP 192.168.10.100、gateway 192.168.10.1）→ping 192.168.10.2 模擬播放（drained at 551.368 s）並顯示四個 Reply（0% loss, 4 received）→鏡頭前 File→Save As 存檔。
  - 抽幀與 log：`/tmp/opencode/final-frames-fullscreen/`、`/tmp/opencode/verify-link/`、`/tmp/opencode/verify-ping/`、`/tmp/opencode/rec-clean-case2.log`。
- 建置腳本：`artifacts/cases/_lib/build_case2.py`（全 GUI XTest 操作；AT-SPI 僅唯讀定位），共用 `ptdriver.py`、`verify_clean_case.py`；本票修復路由器 port popup 明確選 `GigabitEthernet 1`、destination port popup 選 `FastEthernet0`、Web GUI 以實際視窗幾何捲動後寫入 max users、play speed 依 slider 動態座標設定，及 Simulation Edit Filters 分頁停用週期背景協定（STP/DTP/CDP/LACP/LLDP/PAgP/VTP、DHCPv6/ICMPv6/NDP）使事件佇列可排空；Case1 回歸 `verify_clean_case.py case1` PASS。`record_window.sh` 已改為 1920x1080 全螢幕錄影；2026-12-20 依學生指示重新完整錄製本案（新檔取代先前 1920x1008 視窗裁切版）。
- 本章結論（對應 Q1 後半）：WPA2-PSK 於四次握手驗證正確預共享金鑰（passphrase）後，雙方衍生並安裝加密金鑰，後續無線資料以 AES 加密傳送。
- 備註：本票在學生自主執行指令下先產出；Ticket 03 設計表的逐項核准與 D-ENT-1 裁決仍待學生最終於最終回報審定，並未宣稱 Ticket 03 已完成。
