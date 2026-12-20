# 案例獨立交付：.pkt + .sh + 全螢幕錄影

老師題目（spec.md）：以 Packet Tracer 實作 Open Wi-Fi、WPA2-Personal、
WPA2-Enterprise（802.1X + RADIUS）三種模式，回答四題（Open vs Personal 差異、
Personal vs Enterprise 差異、RADIUS 用途、驗證與加密的關係），並以六個案例
實際連線驗證。本目錄把六案例拆成可獨立重現的單位；母檔
`artifacts/wifi-security-1151.pkt`（單檔三區）仍保留。

## X11 + KDE 整個螢幕錄影的方法（1920x1080）

本機是 **X11** session（DISPLAY :0），不是 Wayland，因此不用
wl-recorder/OBS 的 Wayland 路徑，改用 scriptable 的兩步法
（`_lib/record_window.sh`）：

1. `xdpyinfo` 讀取 X root window 尺寸（本機 `1920x1080`）。
2. `ffmpeg -f x11grab -video_size 1920x1080 -i :0+0,0` 擷取整個螢幕。

輸出為 **1920x1080 全螢幕**（含 KDE 面板、桌面與所有視窗，不再裁成
Packet Tracer 視窗矩形）。`_lib/xt.py` 的點擊座標假設 1920x1080
最大化（裝置圖示列、裝置視窗最大化按鈕、Desktop 圖示、PC Wireless
分頁位置皆以此佈局驗證），因此全螢幕錄影可直接對應操作位置。
舊版基準素材（`recordings/case1–6.mp4`、`spike-01/spike-drag.mp4`）為
先前 1920x1008 視窗裁切版，依驗收前保留原則原樣留存；clean 重建案例與
後續 Enterprise 章節一律使用全螢幕 1920x1080。

## 六案例

| 案例 | .pkt | .sh | 客戶端 | 預期結果（實測） |
|---|---|---|---|---|
| 1 Open 成功 | case1-open.pkt | case1.sh | OpenLaptop → OpenAP | 無密碼關聯，OpenAP clients=1，ping OpenServer Successful |
| 2 PSK 正確 | case2-psk-correct.pkt | case2.sh | HomeLaptop | HOME-WIFI-1151 + 正確 PSK，DHCP 192.168.0.x，ping Successful |
| 3 PSK 錯誤 | case3-psk-wrong.pkt | case3.sh | HomeLaptop | 介面 PSK 預置 wrongpass1151：No association、169.254.x.x，無有效 IP |
| 4 Alice | case4-enterprise-alice.pkt | case4.sh | EntLaptopA | alice 經 Guest WPA2-Enterprise（RADIUS 192.168.0.20:1645）DHCP + ping Successful |
| 5 Bob | case5-enterprise-bob.pkt | case5.sh | EntLaptopB | bob 同上，獨立帳號成功 |
| 6 錯誤密碼 | case6-enterprise-wrong.pkt | case6.sh | EntLaptopA | 執行時改錯密碼 → RADIUS Reject 路徑，No association（見下「案例 6 說明」） |

每個 `caseN.sh` 流程：關閉既有 PT → 用該案例 .pkt 啟動 → 等開機收斂
（預設 85 秒）→ 全螢幕錄影（`RECORD=1`）→ GUI 開啟案例筆電的
PC Wireless Link Information（成功案例含 More Information）→
視窗截圖 `recordings/caseN.png` → 停止錄影 → mailbox 唯讀驗證
（`VERIFY=1`，啟動 MCP 模組後讀關聯/IP 與預期比對）→ 關閉 PT。
環境變數：`RECORD=0`、`VERIFY=0`、`BOOT_WAIT=<秒>`、`KEEP_OPEN=1`。

產出：`recordings/caseN.mp4`（1920x1080 全螢幕、約 30–60 秒）、
`recordings/caseN.png`。

## 案例 6 說明（為何 .sh 在執行時改密碼）

PT 9.0.1 的 GUI 欄位提交後會立即以錯誤密碼重試 802.1X，洪泛在
約 45–90 秒內凍結主執行緒（`setPower`、Simulation reset API 同樣
不穩）。因此案例 6 的 .pkt 預置「設定檔密碼錯誤」（mailbox 純欄位
寫入，可存檔），`.sh` 在錄影中以 GUI 把介面密碼改為 wrongpass1151
並立即切到 Desktop 顯示 Link Information；錄影畫面可見密碼欄位與
其後的凍結（PT 工具行為本身即是重試洪泛的證據）。拒絕的正式證據另存：
`screenshots/case6-ent-wrong-reject.png`（早期場次 GUI No association）、
`artifacts/sim-case6-reject.txt`（Simulation 擷取的
`RADIUS SERVER: Receive access request → Send access reject` 决策）。
`.sh` 的 mailbox 驗證在此案例可能逾時（模組在洪泛下無回應），屬預期。

## 其他注意事項

- 案例 1：PT 9.0.1 用戶端 Link Information 會把 AccessPoint-PT 顯示為
  `Default`（AP-PT 廣播怪癖，Mats2208 release notes 亦有記錄）；實際
  關聯以 OpenAP client 數=1 與 PDU Successful 驗證。Coverage Range 已
  由預設 140m 調至 300m。
- DHCP 位址每次開機不同（.100–.104 池），案例成敗以「是否關聯 + 是否
  取得 192.168.0.x」判斷，不以特定 IP 為準。
- 母檔三區拓撲：Home `HOME-WIFI-1151`（WPA2-PSK）、Open
  `OPEN-WIFI-1151`（Disabled）、Enterprise `ENT-WIFI-1151`
  （HomeRouter Guest WPA2-Enterprise → RADIUS 192.168.0.20:1645，
  alice/bob）。WLC 2504 網頁 GUI 無法自動化而降級，見簡報第 9 頁。
