# 04: Case1 Open 完整案例章節

**What to build:** 第一條完整的 tracer bullet：Open 案例從起始空白畫布開始，完整操作（新增 OpenAP、OpenLaptop、OpenServer；AP 直連伺服器；伺服器開 DHCP；AP 設 OPEN-WIFI-1151/None；筆電無密碼關聯並取得 IP）到 ping 成功為止，結尾在鏡頭前存成該案例的乾淨 .pkt。此票同時證明整條「空白→操作→錄影→存檔」管線可運作。

**Blocked by:** 03 號 IP 細表與六案例設計表（設計表內容沿用；學生逐項審定閘門仍待最終回報時確認）

**Status:** completed

- [x] 錄影從 File→New 空白畫布開始（若畫布自帶裝置，當場刪除入鏡），全程無鏡頭外預建
- [x] 三台裝置新增、銅線連接、改名與設定皆在鏡頭前完成
- [x] 筆電畫面可見已關聯 OPEN-WIFI-1151、取得 Open 網段 IP
- [x] ping OpenServer 四次皆有 Reply，成功結果在畫面停留可讀
- [x] 結尾在鏡頭前 Save As，產出的乾淨 .pkt 只含本案例三台裝置與其連線，重新開啟可核對設定
- [x] 本章結論一句對應必答 Q1（Open 無驗證無加密）

## Completion report

- 證據（主要 seam 雙證據）：
  - 乾淨存檔 `artifacts/cases/clean/case1-open.pkt`（54,420 bytes）：`verify_clean_case.py case1` → PASS（0 failed）。可見裝置僅 `OpenAP`/`OpenLaptop`/`OpenServer`；銅線 `OpenAP Port 0 ↔ OpenServer FastEthernet0`；OpenAP SSID `OPEN-WIFI-1151` auth/enc Disabled；OpenServer 靜態 `192.168.20.1/24` gw `.1` + DHCP pool `.100–.110` max 11；OpenLaptop WPC300N、DHCP 取得 `192.168.20.100`。
  - 一鏡到底錄影 `artifacts/cases/recordings/clean/case1-open.mp4`（9,319,469 bytes；1920x1080 h264 30fps 13,573 frames 452.4s，全螢幕 x11grab）：開場空白畫布→Simulation 模式→三台裝置拖入/改名/拉線/設定（Open AP、Server 靜態+DHCP、Laptop 模組+關聯）→關聯/DHCP 播放（drained at 195.864 s）→`ipconfig /renew` 播放（drained at 409.27 s）顯示 192.168.20.100→PC Wireless Link Information「successfully connected to the access point」→More Information 顯示 SSID/IP/gateway→ping 192.168.20.1 模擬播放（drained at 562.592 s）並顯示四個 Reply（0% loss）→鏡頭前 File→Save As 存檔。
  - 抽幀與 log：`/tmp/opencode/final-frames-fullscreen/`、`/tmp/opencode/verify-link/`、`/tmp/opencode/verify-ping/`、`/tmp/opencode/rec-clean-case1.log`。
- 建置腳本：`artifacts/cases/_lib/build_case1.py`（全 GUI XTest 操作；AT-SPI 僅唯讀定位），共用 `ptdriver.py`、`verify_clean_case.py`；`record_window.sh` 修正為以 `xdpyinfo` 量測整屏並 `x11grab` 擷取 1920x1080 全螢幕（含 KDE 面板），並保留子程序 stdout/stderr 不阻塞。
- 錄影手法：Simulation 模式全程開啟（ICMP envelope 可見）；`ipconfig /renew` 後再播放事件，使模擬無線 NIC 實際套用 DHCP 位址；播放速度約 79–80。2026-12-20 依學生指示改以整個螢幕 1920x1080 重新完整錄製本案（新檔取代先前 1920x1008 視窗裁切版）。
- 備註：本票在學生自主執行指令下先產出；Ticket 03 設計表的逐項核准與 D-ENT-1 裁決仍待學生最終於最終回報審定，並未宣稱 Ticket 03 已完成。
