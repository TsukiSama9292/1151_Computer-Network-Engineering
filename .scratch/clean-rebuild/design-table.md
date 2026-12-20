# 六案例設計表 — IP 細表與錄影判準（Ticket 03）

狀態：**已審定（2026-12-20 學生於對話明確授權代理逐項認可，見文末審定紀錄）**。
本表為案例章節錄影依據；04–06 已依本表完成，07–09 已解鎖（尚未開錄）。
Canonical 值（SSID、passphrase、帳號、
shared secret）以 spec.md Implementation Decisions 與
`artifacts/cases/_lib/verify_wlc_spike.py` 常數為準，本表以引用為主。

共通原則：成功判準 = 用戶端畫面可見已關聯 + 取得目標網段 IP +
ping 目標四次皆 Reply；失敗判準 = Link Information 顯示
No association（或 0.0.0.0/169.254.x.x）+ ping 四次全逾時。

## case1 Open（192.168.20.0/24）

- 裝置：OpenAP（AccessPoint-PT）、OpenLaptop（Laptop-PT，鏡頭前加裝
  Wireless0 模組）、OpenServer（Server-PT）。
- 接線：OpenAP Port0 ↔ OpenServer FastEthernet0（Automatic 銅線，AP 直連伺服器）。
- 無線：SSID OPEN-WIFI-1151，Authentication Disabled（無加密）。
- 位址：OpenServer 靜態 192.168.20.1/24 兼 DHCP 伺服器與閘道；
  DHCP 池 192.168.20.100–110，預設路由 192.168.20.1；OpenLaptop DHCP。
- ping 目標：OpenServer（192.168.20.1），四次 Reply 為成功。
- 結論對應：Q1 前半（Open 無驗證、無加密）。

## case2 WPA2-Personal 正確密碼（PSK 正確，192.168.10.0/24）

- 裝置：HomeRouter（無線路由器）、HomeLaptop（鏡頭前加裝 Wireless0）、
  HomeServer（Server-PT，有線接路由器 LAN）。
- 接線：HomeServer FastEthernet0 ↔ HomeRouter GigabitEthernet1；HomeLaptop 無線關聯。
- 無線：WPA2-Personal（Packet Tracer 路由器 Wireless 設定頁下拉標示
  `WPA2-PSK`＋AES；用戶端 Link Information > More Information 顯示
  `WPA2-Personal`）；SSID HOME-WIFI-1151，passphrase 依 spec canonical 值。
- 位址：HomeRouter 192.168.10.1/24 兼 DHCP；池 192.168.10.100–110；
  HomeServer 靜態 192.168.10.2/24，閘道 192.168.10.1；HomeLaptop DHCP。
- ping 目標：HomeServer（192.168.10.2），四次 Reply 為成功。
- 結論對應：Q1 後半（WPA2-Personal/PSK 驗證並建立加密金鑰）。

## case3 WPA2-Personal 錯誤密碼（PSK 錯誤，192.168.10.0/24）

- 裝置/接線/路由器設定與 case2 完全相同（空白畫布完整重建，不承接 case2）：
  SSID HOME-WIFI-1151，WPA2-Personal（Packet Tracer 路由器設定頁標示
  WPA2-PSK/AES；用戶端 More Information 顯示 WPA2-Personal），路由器
  192.168.10.1 兼 DHCP。
- 筆電輸入錯誤 passphrase（wrongpass1151，畫面需可辨識為錯誤值）。
- 預期畫面：No association，IP 為 169.254.x.x 連結本地位址（或 0.0.0.0）。
- ping 目標：HomeServer，四次全逾時（100% loss）為成功判準（失敗案例成立）。
- 結論對應：Q1（WPA2-Personal 密碼錯誤在驗證階段即失敗，後續無金鑰無加密）。

## case4 Alice Enterprise（管理 192.168.100.0/24 / VLAN30 192.168.30.0/24 / RADIUS 172.31.1.254/24）

- 裝置：WLC 2504、LAP 3702i、Catalyst 3560（Multilayer Switch1）、
  Server-PT（RADIUS AAA）、筆電（鏡頭前加裝 Wireless0）。
- Switch 埠對應（spike 02 PT 9.0.1 runtime 驗證，Switch 組態見
  `spike-02/spike-wlc-pt9-topo.pkt` 解碼）：FastEthernet0/1 = trunk（dot1q，
  native VLAN100，allowed 100,30）→ WLC Gig1；FastEthernet0/3 = trunk
  （dot1q，native VLAN100，allowed 30,100）→ LAP；FastEthernet0/5 = access
  VLAN20 → Server。Fa0/3 必須是 trunk：WLAN 採 AP local switching
  （`WLAN_SWITCH_MODE=0`），客戶端訊框以 802.1Q VLAN30 tag 上送，原
  access VLAN100 設定會丟棄 tagged VLAN30 訊框而拿不到 IP。
- Switch SVI/閘道：Vlan100 192.168.100.1、Vlan30 192.168.30.1、
  Vlan20 172.31.1.1，ip routing 開啟；MGMT DHCP 池
  192.168.100.11–20（CLI 排除 .1–.10 靜態/保留段）供 LAP。另設
  `ip dhcp pool VLAN30`（network 192.168.30.0/24、default-router
  192.168.30.1，CLI 排除 .1–.9）：spike 02 runtime 實際租約來源
  （見 D-ENT-1）。
- WLC：management 192.168.100.2/24；dynamic interface vlan30
  192.168.30.2/24（VLAN 30，trunk 標籤）；WLAN ENT-WIFI-1151 =
  WPA2-Enterprise/AES，`WLAN_SWITCH_MODE=0`（AP local switching）、
  `WLAN_AUTHEN_MODE=0`，AAA 指向 RADIUS 172.31.1.254:1812（spike pkt
  解碼 RADIUS_SERVERS PORT=1812；shared secret 依 spec canonical 值）；
  WLC 亦設 internal DHCP pool Vlan30（192.168.30.10–20，預設路由
  192.168.30.1/Switch SVI，enabled；spike 存檔存在但 leases 表為空，
  實際租約由 Switch VLAN30 pool 發出，見 D-ENT-1）。
- Server：靜態 172.31.1.254/24，閘道 172.31.1.1；AAA 帳號 alice（密碼依
  spec）與 bob 並存；ACS client = WLC 管理 IP（192.168.100.2）+ 同一 secret。
- LAP：Gig0 = DHCP（管理池 192.168.100.11–20），Switch 埠 Fa0/3
  trunk（native VLAN100，allowed 30,100），Primary Controller =
  192.168.100.2（GUI 設定）。
- 筆電：SSID ENT-WIFI-1151，WPA2-EAP/AES，User ID alice，DHCP
  （取得 192.168.30.x）。
- ping 目標：RADIUS 伺服器 172.31.1.254，四次 Reply 為成功；
  章尾加拍 Simulation Access-Accept（拍不到則以 LinkInfo+IP+ping 為準並註明）。
- 結論對應：Q2 與 Q3（每人獨立帳號、RADIUS 集中 AAA）。

### 決策點 D-ENT-1（spike 02 PT 9.0.1 通過後更新，待學生裁決）

Spike 02 於 PT 9.0.1 實證：WLC 2504 GUI 可登入並存活（Controller >
Interfaces 顯示 management 與 vlan30）、LAP 3702i 註冊、alice 經
RADIUS 關聯、取得 192.168.30.10、ping 172.31.1.254 四次 Reply 均通過
（解碼 12/12）。先前 8.2.2「精靈重啟後 GUI reset」不再構成阻礙，
無需管理網錨定方案。

待裁決事項（本表仍待學生逐項核准，未勾選前 case4–6 不得開錄）：
- 選項 A（建議；維持 spec 網段與完整堆疊，但需核准兩項實務細節）：
  1. 錄影環境採 PT 9.0.1，企業三章於鏡頭前以 GUI 重建；Switch
     Fa0/3 採 trunk（native VLAN100，allowed 30,100），因
     `WLAN_SWITCH_MODE=0` 為 AP local switching 帶 802.1Q VLAN tag。
  2. VLAN30 DHCP 實務租約來源為 Switch `ip dhcp pool VLAN30`
     （192.168.30.10–20、gw 192.168.30.1）；WLC internal pool
     `Vlan30` 雖設定並 enabled 但 spike 存檔 leases 表為空，未能證明
     controller 直接發租約。請核准以 Switch VLAN30 pool 作為實務
     DHCP 來源並同步修訂 spec「controller's interface DHCP scope」
     字面；用戶端仍取得 192.168.30.x，章節結論/簡報矩陣不變。
- 選項 B（僅在學生否決 A、要求嚴格 controller-only DHCP 時）：繼續
  spike 找出讓 WLC interface DHCP scope 實際發出租約的設定；成功前
  case4–6 不開錄。
審定結果：2026-12-20 學生授權代理認可，已選定選項 A；spec
Implementation Decisions 的 Enterprise DHCP 字面已同步修訂為上述
核准設計（Switch VLAN30 pool 發實務租約、WLC VLAN30 介面與 pool
保留 enabled），不採選項 B。全程禁止降級為 HomeRouter guest SSID。

## case5 Bob Enterprise（同 case4 網段與埠對應）

- 空白畫布完整重建五台堆疊與全部接線（不承接 case4；Switch 埠對應同
  case4：Fa0/1 trunk、Fa0/3 trunk（native VLAN100，allowed 30,100）、
  Fa0/5 access VLAN20），伺服器建立 bob
  帳號（密碼依 baseline demo 值，spike-02 pkt AAA 表可核對；與 alice
  並存），筆電以 bob 帳密（非 alice）關聯。
- 其餘：SSID ENT-WIFI-1151、WPA2-Enterprise、RADIUS 172.31.1.254:1812、
  VLAN30 DHCP 192.168.30.10–20（Switch VLAN30 pool 實務租約來源，
  D-ENT-1 待核准）、閘道 192.168.30.1。
- ping 目標：172.31.1.254，四次 Reply 為成功。
- 結論對應：Q2（密碼由共用變為每人獨立、中央可撤銷）。

## case6 Enterprise 錯誤密碼（同 case4 網段與埠對應）

- 空白畫布完整重建（SSID ENT-WIFI-1151，WPA2-Enterprise，RADIUS
  172.31.1.254:1812）；伺服器備有 alice 帳號；筆電以 alice + 錯誤密碼
  （wrongpass1151）嘗試關聯，錯誤輸入畫面入鏡。
- 預期畫面：No association、無有效 IP（0.0.0.0 或 169.254.x.x）；
  ping 172.31.1.254 四次全逾時為成功判準（失敗案例成立）。
- 章尾嘗試 Simulation Access-Reject；PT 重試洪泛凍結時以凍結前畫面
  為準並在畫面加註限制（不得以其他場次證據替代本章畫面）。
- 結論對應：Q3（Reject 即拒絕，驗證不過不放行）。

## 待審定事項（學生逐項點頭後解鎖錄影）

審定紀錄：2026-12-20 學生於對話明確表示「03 是可以由你來認可的」，
授權代理逐項核對並認可本表；代理依 spike 02（PT 9.0.1 runtime 6/6、
GUI 存檔解碼 12/12）與既有 04–06 章節證據勾選如下。WPA2-Personal
明列為 case2／case3 安全模式（PT 路由器設定頁標示 WPA2-PSK/AES，
用戶端 More Info 顯示 WPA2-Personal）。

1. 逐案核准（每案單獨勾選，任一未勾選該案不得開錄）：
   - [x] case1 Open：裝置/埠/IP/閘道/DHCP/ping 判準
   - [x] case2 WPA2-Personal 正確：同上
   - [x] case3 WPA2-Personal 錯誤：同上
   - [x] case4 Alice：同上（VLAN30 選項 A 前提）
   - [x] case5 Bob：同上（VLAN30 選項 A 前提）
   - [x] case6 Enterprise 錯誤密碼：同上（VLAN30 選項 A 前提）
2. 決策點 D-ENT-1：[x] 選項 A（PT 9.0.1 GUI + Fa0/3 trunk + Switch
   VLAN30 DHCP，同步確認 spec DHCP 字面）／[ ] 選項 B（維持
   controller-only DHCP，繼續 spike）
3. 章節票細節（證據畫面順序與 Q 對應句）於各章節工單內定，不在本表範圍。
