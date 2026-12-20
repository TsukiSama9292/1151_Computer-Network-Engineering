# 02: WLC Spike — 完整 Enterprise 堆疊驗證（不降級）

**What to build:** 實際驗證未降級的 Enterprise 組態在 Packet Tracer 是否可行：WLC 2504 可設定、LAP 3702i 成功註冊、建立 WPA2-Enterprise/802.1X 的 ENT SSID、RADIUS 接受 alice、筆電經 WLC DHCP 取得 VLAN30 位址並 ping 成功。五項準則的驗證結果決定後續案例章節的設計地基。

**Blocked by:** None (can start immediately)

**Status:** done（PT 9.0.1 runtime 全數通過；見 `spike-02-conclusion.md`）

- [x] WLC 2504 管理介面可經 GUI 設定並存活（PT 9.0.1 登入 Controller > Interfaces 顯示 management 192.168.100.2 與 vlan30 30 192.168.30.2；見 `spike-02/pt9-wlc-gui-interfaces.png`）
- [x] LAP 3702i 成功註冊到 WLC（解碼 WLC APS 含 MAC、LAP `PRIMARY_AC=192.168.100.2`；GUI 設定見 `spike-02/pt9-lap-primary-controller.png`）
- [x] ENT SSID 以 WPA2-Enterprise/802.1X 建立，AAA 指向 RADIUS 伺服器且 shared secret 互信成立（解碼 WLAN_CONFIG AUTHEN_TYPE=5、ENCRYPT_TYPE=4、RADIUS 172.31.1.254:1812、secret radius1151；Server0 RADIUS 服務 ENABLED=1、alice/bob 與 ACS client 齊全）
- [x] alice 經 RADIUS 驗證成功，取得 VLAN30 位址並 ping 成功（LinkInfo 關聯成功、More Info 顯示 SSID/ENT/WPA2-Enterprise/IP 192.168.30.10/gw 192.168.30.1；ipconfig 與 ping 172.31.1.254 四次 Reply 0% loss；見 `spike-02/pt9-linkinfo-*.png`、`pt9-ipconfig-ping.png`、`pt9-ping-reply.png`）
- [x] 升級階梯：本輪 PT 9.0.1 直接通過全部 runtime 準則，故不觸發學生親操作 GUI／聯合重議；全程未降級為 HomeRouter guest SSID
- [x] Spike 結論（通過細節、根因與邊界）有文字紀錄；spike 錄影/素材不進成片

## Completion report（完成 — 交付存檔 GUI 存檔 + 解碼 12/12 + runtime 6/6）

- 交付存檔 `artifacts/cases/spike-02/spike-wlc-pt9-topo.pkt`（PT 9.0.1 GUI Save As 產出）；`verify_wlc_spike.py` PASS 12/12。
- Runtime 證據（PT 9.0.1 實跑）：`pt9-linkinfo-connected.png`、`pt9-linkinfo-moreinfo.png`（ENT-WIFI-1151 / WPA2-Enterprise / 192.168.30.10）、`pt9-ipconfig-ping.png`、`pt9-ping-reply.png`（ping 172.31.1.254 四次 Reply、0% loss、TTL=127）；`pt9-wlc-gui-interfaces.png`、`pt9-lap-primary-controller.png`、`pt9-topology.png`。
- 實證根因：RADIUS 服務需 ENABLED=1；`WLAN_SWITCH_MODE=0/AUTHEN_MODE=0` 為 AP local switching + 802.1Q VLAN tag，LAP 的 Switch 埠須為 trunk native VLAN100 allowed 30,100（access VLAN100 會丟 tagged VLAN30 訊框而拿不到 IP）；實際 VLAN30 租約由 Switch `ip dhcp pool VLAN30` 發出（WLC internal pool Vlan30 存在且 enabled 但 leases 空），此差異列入設計表 D-ENT-1 待學生裁決。
- 誠實邊界：spike 存檔的 WLAN mode 與 Switch trunk/DHCP pool 是除錯期間以解碼手術造出的 E2 變體，再經 PT 9 GUI 開啟、GUI 設定 LAP Primary Controller、GUI Save As 存檔；證明 runtime 可行，但不代表章節錄影可省略 GUI 操作。07–09 仍須 Ticket 03 設計表核准後才能在鏡頭前重建。
- 舊 8.2.2 失敗場次素材（`spike-wlc822-topo.pkt`、`linkinfo-*.png`、`wizard-confirm.png`）原樣保留，不覆蓋不刪除。
- 細節見 `artifacts/cases/spike-02-conclusion.md`。
