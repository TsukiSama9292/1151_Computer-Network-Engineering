# 03: IP 細表與六案例設計表（先審後錄閘門）

**What to build:** 在任何案例章節錄影之前，先產出經學生點頭的設計表：六章各自的裝置清單、接線與埠對應、網段/閘道/DHCP 來源與池、RADIUS 位址與埠、每章的成功/失敗證據目標。錄影票只能照這張表執行，不在鏡頭前猜 IP。

**Blocked by:** 01 號拖拉 Spike、02 號 WLC Spike

**Status:** done（設計表已於 2026-12-20 由學生授權代理逐項核准；D-ENT-1 採選項 A）

- [x] 六章的精確 IP 分配表完成（依 spec 原定網段：Home、Open、Enterprise 管理網/VLAN30/RADIUS），見 `.scratch/clean-rebuild/design-table.md`，`verify_design_table.py` 7/7（含 case2/case3 WPA2-Personal 明示）
- [x] 每章的 DHCP 來源明確（Open 由伺服器、Home 由路由器、Enterprise 實務租約由 Switch VLAN30 pool，WLC pool 亦設定並 enabled；D-ENT-1 已核准選項 A 並同步修訂 spec 字面）
- [x] 每章的 ping 目標與成功/失敗判準寫明（取得 IP+Reply 為成功；無關聯/逾時為失敗）
- [x] Enterprise 每台裝置的埠對應與管理面接法依 WLC spike 結果定案（Switch Fa0/1 trunk、Fa0/3 trunk native VLAN100 allowed 30,100 因 AP local switching、Fa0/5 access VLAN20；PT 9.0.1 runtime 已驗證）
- [x] 設計表經學生逐項點頭後才解鎖錄影票（2026-12-20 學生明確授權代理逐項認可，六案與 D-ENT-1 選項 A 均已勾選）

## Completion report（完成 — 設計表核准、閘門已通過）

- 設計表落盤並以 `verify_design_table.py`（區段有界檢查）7/7 驗證；CR-03 雙軸修復已套用（區段切片、逐案核准清單、池範圍/RADIUS 埠出處、case6 證據措辭對齊 spec）。
- Spike 02 於 PT 9.0.1 runtime 6/6 通過後，已更新本表 Enterprise 埠對應（Fa0/3 trunk）與 DHCP 實務租約來源註記，並改寫 D-ENT-1。
- 2026-12-20 學生表示「03 是可以由你來認可的」，授權代理逐項審定；已勾選六案與 D-ENT-1 選項 A（PT 9.0.1 GUI + Fa0/3 trunk + Switch VLAN30 DHCP），同步修訂 spec 的 Enterprise DHCP 字面；另依學生提示將 case2/case3 明確標示為 WPA2-Personal（PT 設定頁 WPA2-PSK/AES，用戶端 More Info 顯示 WPA2-Personal）並加入 verifier 檢查。
- 解鎖結果：Ticket 07–09（Enterprise 三章）已解除設計表閘門，尚未開始錄影。
