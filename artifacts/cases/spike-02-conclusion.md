# Spike 02 結論 — WLC 完整 Enterprise 堆疊驗證（Packet Tracer 9.0.1，通過）

驗證環境：Packet Tracer 9.0.1（AppImage，主操作實例）。
主要 seam：GUI 存檔解碼（`_lib/verify_wlc_spike.py`，12/12 PASS）＋畫面證據。
交付存檔：`spike-02/spike-wlc-pt9-topo.pkt`（以 PT 9 GUI Save As 產出，
標題列路徑可在畫面證據截圖確認）。舊 8.2.2 失敗場次素材
（`spike-wlc822-topo.pkt`、`linkinfo-*.png`、`wizard-confirm.png`）
依規定原樣保留，不覆蓋、不刪除。

## 逐項準則結果（6/6 通過）

| # | 準則 | 結果 | 證據 |
|---|---|---|---|
| 1 | WLC 2504 管理介面可經 GUI 設定並存活 | **通過** | PT 9.0.1 以 Server0 瀏覽器登入 `https://192.168.100.2`（admin/Admin1151）進入 Controller > Interfaces，見 `spike-02/pt9-wlc-gui-interfaces.png`：`management 192.168.100.2`、`vlan30 30 192.168.30.2` 均存活顯示。較早 wizard GUI 證據 `spike-02/wizard-confirm.png` 保留。 |
| 2 | LAP 3702i 成功註冊到 WLC | **通過** | 解碼 WLC `CAPWAP_AC>APS` 含 AP MAC `000C.85D8.C801`；LAP `CAPWAP>PRIMARY_AC=192.168.100.2`（PT 9 GUI LAP > Config > WLC > Primary Controller 設定，見 `spike-02/pt9-lap-primary-controller.png`）；LAP 經管理網 DHCP 上線。 |
| 3 | ENT SSID WPA2-Enterprise/802.1X，AAA 指向 RADIUS 且 shared secret 互信 | **通過** | 解碼 WLC `WLAN_CONFIG`：SSID/NAME=`ENT-WIFI-1151`、`AUTHEN_TYPE=5`（WPA2-EAP）、`ENCRYPT_TYPE=4`（AES）、`VLAN=30`、`INTERFACE_NAME=vlan30`、`RADIUS_IP=172.31.1.254`、`RADIUS_PORT=1812`、`RADIUS_SECRET=radius1151`；Server0（172.31.1.254）AAA 有 alice/alicepass1151、bob/bobpass1151，ACS client HOST_IP=192.168.100.2 且 KEY=`radius1151`；RADIUS 服務 `ENABLED=1`。 |
| 4 | alice 經 RADIUS 成功，取得 VLAN30 位址並 ping 成功 | **通過** | `spike-02/pt9-linkinfo-connected.png`：You have successfully connected to the access point／Infrastructure Mode／WPC300N active；`spike-02/pt9-linkinfo-moreinfo.png`：SSID `ENT-WIFI-1151`、Security `WPA2-Enterprise`、IP `192.168.30.10`、mask `255.255.255.0`、gateway `192.168.30.1`、MAC `000C.85D8.C802`；`spike-02/pt9-ipconfig-ping.png`：ipconfig 顯示 192.168.30.10/24/gw .1，且 ping 172.31.1.254 四次 Reply 0% loss TTL=127；`spike-02/pt9-ping-reply.png`：再次 ping 172.31.1.254 四次 Reply 0% loss TTL=127。 |
| 5 | 失敗時依序執行升級階梯 | **通過（通過故不觸發後續升級）** | 本輪在 PT 9.0.1 完成全部 runtime 準則，無需動用學生親操作 GUI 或聯合重議；全程未降級為 HomeRouter guest SSID。 |
| 6 | Spike 結論有文字紀錄、不進成片 | **通過** | 本文件與 `spike-02/` 素材；未放入 `artifacts/cases/recordings/`，不進成片。 |

解碼檔案檢查：`python3 artifacts/cases/_lib/verify_wlc_spike.py
artifacts/cases/spike-02/spike-wlc-pt9-topo.pkt` → **PASS 12/12**
（5 台裝置／3 條接線、WLC mgmt + VLAN30 介面 + DHCP pool、ENT
WPA2-EAP/AES WLAN、RADIUS 伺服器與 secret、LAP APS + PRIMARY_AC、
Server0 位址與 alice/ACS client、Laptop0 profile ENT-WIFI-1151/alice/DHCP）。

## 根因與關鍵設定（本輪實證）

1. **Server0 RADIUS 服務未啟用**：`ENABLED=1` 是關聯成功必要條件；
   未啟用時 LAP/SSID 看似存在但 alice 無法完成 802.1X。
2. **`WLAN_SWITCH_MODE=0` / `WLAN_AUTHEN_MODE=0` 是 AP local
   switching + 802.1Q VLAN tag**：LAP 的 switchport 必須是 trunk
   （native VLAN100、allowed 30,100）。原設計表寫 access VLAN100，
   會把 AP 上送的 tagged VLAN30 客戶端訊框丟棄，導致 alice 停在
   0.0.0.0/APIPA。改成 `FastEthernet0/3` trunk（dot1q、native 100、
   allowed 30,100）後，客戶端取得 192.168.30.10 並可 ping。
   對照：`WLAN_SWITCH_MODE=1` / `AUTHEN_MODE=1`（central switching）
   客戶端會以 untagged 落在管理 VLAN100，取得 192.168.100.12（錯誤網段）。
3. **VLAN30 DHCP 實際租約來源**：最終存檔中 Switch 有
   `ip dhcp excluded-address 192.168.30.1 192.168.30.9` 與
   `ip dhcp pool VLAN30`（network 192.168.30.0/24、default-router
   192.168.30.1）；WLC 端亦保留 enabled 的 `Vlan30` internal pool
   （192.168.30.10–20、gateway 192.168.30.1），但 WLC pool 的
   `DHCP_POOL_LEASES` 在存檔時為空，故 runtime 租約是由 Switch
   VLAN30 pool 發出。此點與 spec「wireless-client addressing is
   provided by the controller's interface DHCP scope」文字有差異，
   已列入設計表 D-ENT-1 待學生裁決，未自行宣稱 spec 已改。
4. **LAP Primary Controller 需在 GUI 明確設定**：PT GUI 存檔會把
   未設定的 `PRIMARY_AC` 寫成 `0.0.0.0`；以 GUI
   LAP > Config > WLC > Primary Controller 設為 192.168.100.2 後，
   GUI 存檔解碼為 192.168.100.2，符合驗證器與設計表。
5. **WLC dynamic interface 不回 ICMP**：官方 PT 範例亦同（ping WLC
   VLAN30 介面 0/5）；資料路徑驗證以 ping RADIUS 伺服器
   172.31.1.254 為準，符合 spec 與設計表。

## Spike 產物的邊界（誠實揭露）

- `spike-wlc-pt9-topo.pkt` 是可行性 spike 存檔：其 WLAN switching/auth
  mode 與 Switch trunk/DHCP pool 是在 spike 除錯期間以存檔解碼手術
  造出的 E2 變體，再由 PT 9 GUI 開啟、以 GUI 設定 LAP Primary
  Controller、最後以 GUI Save As 存入 `spike-02/`。它證明 PT 9.0.1
  runtime 支援此組態，**不是**章節錄影交付，也不代表可在鏡頭前省略
  GUI 設定步驟。
- 正式章節 07–09 仍須依 Ticket 03 設計表在鏡頭前由 GUI 操作；設計表
  與 D-ENT-1（含上述 switch DHCP 租約來源與 PT 9.0.1 環境）仍待學生
  逐項核准，閘門未通過前不得開錄。

## 對後續票的影響

- Ticket 02 六項準則全部通過；Ticket 03 設計表已按本輪實證更新
  Enterprise 埠對應（Fa0/3 trunk）與 DHCP 租約來源註記，但學生核准
  與 D-ENT-1 裁決仍為未通過。
- Ticket 07–09（Enterprise 三章）解鎖條件仍為 Ticket 03 設計表核准；
  技術路徑已由本 spike 證明可行（PT 9.0.1 + WLC 2504 + LAP 3702i +
  Catalyst 3560 + Server-PT RADIUS + Laptop WPA2-EAP）。
- 04–06（Open/PSK）不依賴 WLC，已依先前已完成票產出；不在本文件範圍。
