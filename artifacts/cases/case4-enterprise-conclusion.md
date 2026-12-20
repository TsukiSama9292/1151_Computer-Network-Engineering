# Case4 結論 — Alice Enterprise 完整案例章節（Ticket 07）

驗證環境：Packet Tracer 9.0.1（AppImage），1920x1080 全螢幕錄影。
建置方式：空白畫布 GUI 全程實作（`_lib/build_case4.py`，XTest 真實輸入），
不使用任何預建拓撲、不降級 HomeRouter。
交付：`clean/case4-enterprise-alice.pkt`、`recordings/clean/case4-enterprise-alice.mp4`。

## Runtime 結果（通過）

- 五台裝置（WLC 2504／LAP 3702i／Catalyst 3560／Server-PT／筆電）於空白畫布
  新增、接線（WLC Gig1–Fa0/1、LAP Gig0–Fa0/3、Server Fa0–Fa0/5，皆 trunk
  native VLAN100／allowed 30,100，Fa0/5 access VLAN20）。
- LAP 已註冊：WLC 解碼 `CAPWAP_AC>APS` 含 AP MAC；錄影含 Monitor 頁面；
  筆電實際經 LAP 關聯。
- alice 以 WPA2-Enterprise（802.1X）關聯 ENT-WIFI-1151：RADIUS
  172.31.1.254:1812 雙向 shared secret `radius1151`，伺服器 AAA 含 alice／bob
  兩組獨立帳號（鏡頭前分別設定，與 shared secret 分開呈現）。
- 筆電取得 **192.168.30.10**（Switch `ip dhcp pool VLAN30`，D-ENT-1 選項 A），
  ping RADIUS 伺服器 **4 Reply、0% loss**（錄影與 ipconfig 畫面可見）。
- 解碼 verifier（`verify_clean_case.py case4`）：**69 PASS / 0 FAIL**
  （含下方離線修復之 3 項），且 Case1–3 回歸全數 PASS。

## GUI 未能持久化之欄位與離線修復（揭露）

錄影當下有兩個欄位未能由 PT 9.0.1 GUI 寫入存檔，事後以離線修復補上，
特此揭露（原始未修復存檔保留於 git 歷史 commit `6544bd7`）：

1. **WLC internal DHCP pool**：已依官方 NetAcad 順序在鏡頭前嘗試
   （management Primary DHCP 先指向 WLC 自身並成功寫入 XML；Scope New
   按鈕點擊無反應、直連 Create 頁 Apply 後清單仍空白——PT 9.0.1 此 GUI
   路徑故障）。修復方式：以 `pt9.py encode` 無損編碼，將 spike 已驗證的
   pool 結構（Vlan1 關聯、Vlan30、192.168.30.0/24、router .30.1、.10–.20）
   注入 XML 兩處後重新編碼。**錄影中可見建立失敗的畫面，檔案中的 pool
   並非鏡頭前建立**；runtime 租約始終由 Switch VLAN30 pool 提供
   （D-ENT-1 A，錄影已證明），此修復僅使重開核對與設計表一致。
2. **LAP Primary Controller**（`PRIMARY_AC`）：欄位在錄影中正確輸入
   192.168.100.2 並顯示，LAP 亦實際註冊（CAPWAP discovery）；新鮮頁面
   渲染時機下 PT 未把值寫入存檔（已渲染頁面隔離重設可持久化，已驗證）。
   修復方式同上：XML 注入 `192.168.100.2` 後重新編碼，使存檔內容與
   鏡頭前輸入一致。
3. 修復後已以 PT 9.0.1 實際重開 `.pkt` 驗證可正常載入（拓撲與設定完好）；
   verifier 全數通過。WLC 在 PT 內無 CLI 可用，故無終端機修復路徑。

## Simulation Access-Accept

章尾已切入 Simulation 並播放（錄影可見事件清單流動），但未擷取到
Access-Accept 畫面。依票面 fallback，**以 LinkInfo＋IP＋ping 為準**；
「拍不到時在畫面註明」之字幕註記留待成片組裝階段（Ticket 11）燒錄，
本章錄影本身未加註。

## Q2／Q3 對應

本章鏡頭前已呈現「每人獨立帳號」（alice／bob 並存於 RADIUS）與
「RADIUS 集中 AAA」（WLC↔Server shared secret 與 ACS client）；正式結論
旁白歸 Ticket 10 配音稿審定與 Ticket 11 成片組裝，本票不另宣稱完成。

## CR-07（雙軸審查）

- Standards：WLC helper 繞過既有 `one()/click_*` 抽象、靜默 fallback、
  缺型別標註、字面 URL 重複等已修正（`WLC_BASE` 常數、標註補齊、
  介面核心欄位改大聲失敗）；verifier helper 歸位。屬判斷題之重複/命名
  殘留見 commit 內程式註解，不影響錄影與存檔結果。
- Spec：pool 與 LAP Primary 兩項限制如上（已離線修復並揭露）；
  Simulation 註記與 Q2/Q3 結論如上遞延。Verifier 超嚴檢查（cable type、
  Fa0/4 非 trunk、ACS 字面欄位、Primary DHCP 值）皆對應設計表字面，
  保留不放寬。
