# TODO 追蹤 — clean-rebuild（feat/clean-rebuild）

執行紀律（依 mattpocock-skills-implement + tdd）：每票依序執行
`TDD 紅（seam 驗證失敗）→ 綠（實作至通過）→ code-review + 修復 → git commit → auto push`。
Seams 已於 grilling 共識確認（spec Testing Decisions），不再重問；
主要 seam 為「錄影/操作畫面 + 存檔 .pkt 解碼」雙證據，bridge 唯讀查詢為次要證據。
每票 CR 以 fixed-point = 上一票 commit 進行雙軸 review（Standards / Spec），修復後另行 commit。
Auto push：本 repo 無 remote（見備註），每票 commit 後嘗試 push 並如實記錄結果。

## Tickets 01–13 與 Code Review

狀態圖例：`[ ]` 未開始 / `[~]` 進行中 / `[x]` 完成

- [x] 01 拖拉 Spike — 空白畫布 GUI 新增、改名、拉線
  - [x] TDD 紅→綠（`_lib/spike_drag.py` harness + 存檔解碼 PASS）
  - [x] CR-01 code-review + 修復（見 ticket 01 commit `fb3dd3b`）
  - [x] git commit（`fb3dd3b`）
  - [~] auto push（無 remote，見備註）
- [x] 02 WLC Spike — 完整 Enterprise 堆疊驗證（不降級）【PT 9.0.1 runtime 6/6 PASS；GUI 存檔解碼 12/12 PASS，見 spike-02-conclusion.md】
  - [x] TDD 紅（WLC spike 驗證腳本對現存檔失敗，4/12）
  - [x] TDD 綠（GUI 存檔 `spike-02/spike-wlc-pt9-topo.pkt` 解碼 12/12；runtime alice 關聯 ENT-WIFI-1151/WPA2-Enterprise + IP 192.168.30.10 + ping 172.31.1.254 四次 Reply 0% loss）
  - [x] CR-02 code-review + 修復（雙軸 subagent，修復含勾選語義/verifier exit contract/WLAN·DHCP 檢查強化）
  - [x] 重做驗證（根因：Server0 RADIUS 服務 ENABLED=1、`WLAN_SWITCH_MODE=0` AP local switching 需 Fa0/3 trunk native 100 allowed 30,100、Switch `ip dhcp pool VLAN30` 實務發租約、GUI 設定 LAP Primary Controller；舊 8.2.2 失敗素材原樣保留）
  - [x] git commit（`89531b8` 完成證據與文件；先前部分證據 `d13cd25`）
  - [~] auto push（無 remote，push 嘗試失敗如實記錄）
- [x] 03 IP 細表與六案例設計表（先審後錄閘門）【2026-12-20 學生授權代理逐項核准；D-ENT-1 採選項 A；設計表 7/7 PASS；07–09 已解鎖尚未開錄】
  - [x] TDD 紅（設計表不存在時 verifier exit 1；補 WPA2-Personal 檢查後 5/7 紅）
  - [x] TDD 綠（表格內容 7/7；六案與 D-ENT-1 選項 A 已勾選核准；case2/case3 明示 WPA2-Personal；spec Enterprise DHCP 字面同步修訂）
  - [x] CR-03 code-review + 修復（雙軸；區段有界檢查等已修）
  - [x] git commit（`23fd0b8`、`b29f7e1` 與本輪核准/WPA2-Personal 修訂 commit）
  - [~] auto push（無 remote；`git push` exit 128「沒有設定推送目的地」，如實記錄）
- [x] 04 Case1 Open 完整案例章節
  - [x] TDD 紅（建置前無乾淨 case1-open .pkt/錄影證據）
  - [x] TDD 綠（空白→操作→關聯/DHCP→ping 四次 Reply→鏡頭前存檔，解碼 PASS 0 failed）
  - [x] CR-04 code-review + 修復（GUI 建置/錄影清理與錄影/解碼證據檢視）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 05 Case2 PSK 正確完整案例章節
  - [x] TDD 紅（建置前無乾淨 case2-psk-correct .pkt/錄影證據）
  - [x] TDD 綠（空白→操作→關聯/DHCP→ipconfig renew→Link Info/More Info 顯示 IP→ping 四次 Reply→鏡頭前存檔，解碼 PASS 0 failed）
  - [x] CR-05 code-review + 修復（port popup/Web GUI 捲動/play speed/Simulation 濾鏡修正，Case1 回歸 PASS）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 06 Case3 PSK 錯誤完整案例章節
  - [x] TDD 紅（建置前無乾淨 case3-psk-wrong .pkt/錄影證據）
  - [x] TDD 綠（No association + ipconfig 169.254 APIPA + ping 四次逾時 100% loss + 鏡頭前存檔，解碼 PASS 0 failed）
  - [x] CR-06 code-review + 修復（移除 No association 狀態不存在的 More Info、補拍 ipconfig APIPA、launch viewable 競態與 verifier 縮排/APIPA 檢查修正）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 07 Case4 Alice Enterprise 完整案例章節
  - [x] TDD 紅（無乾淨 case4 .pkt exit 1；exploratory 對照 5 FAIL 證明 verifier 具鑑別力）
  - [x] TDD 綠（runtime 全通：LAP 註冊 + alice 關聯 + 192.168.30.10 + ping 4/4；verifier 69 PASS/0 FAIL——WLC internal pool 與 LAP PRIMARY_AC 經揭露之離線 injection 修復並以 PT 重開驗證，見 `artifacts/cases/case4-enterprise-conclusion.md`）
  - [x] CR-07 code-review + 修復（雙軸 subagent；低風險修正套用，pool/LAP/Simulation 限制如實記錄）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 08 Case5 Bob 完整案例章節
  - [x] TDD 紅（無乾淨 case5 .pkt exit 1）
  - [x] TDD 綠（bob 關聯 + VLAN30 IP + ping 4 Reply；verifier 69 PASS/0 FAIL，含揭露之離線 injection 修復，見 case5 結論）
  - [x] CR-08 code-review + 修復（與 09 合併雙軸審查，低風險修正套用）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 09 Case6 Enterprise 錯誤密碼完整案例章節
  - [x] TDD 紅（無乾淨 case6 .pkt exit 1）
  - [x] TDD 綠（Reject 路徑 + No association + ping 逾時；Simulation 未拍到 Access-Reject，先存檔再嘗試以避凍結）
  - [x] CR-09 code-review + 修復（與 08 合併雙軸審查）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 10 配音稿審定與克隆聲合成
  - [x] TDD 紅（稿未審定前不合成）
  - [x] TDD 綠（學生審定 + md5 核對 b70eeaca… + CosyVoice3 zero-shot FP32 合成 11 段 + shape_one + 兩遍 loudnorm）
  - [x] CR-10 code-review + 修復（配方沿用定版 cues；合成腳本入庫可重現，md5/段落長度已核對）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 11 成片組裝 — 六章、動畫橋段與四題統整
  - [x] TDD 紅（無重組版成片可驗）
  - [x] TDD 綠（1080p 284.3s + 燒錄字幕/SRT 同源 + timestamps.json + 規格檢查通過；窗口蒙太奇取代失效的 mpdecimate 全片變速）
  - [x] CR-11 code-review + 修復（字幕過大遮擋修正 FontSize 15/Alignment 2；證據段抽幀複核可讀）
  - [x] git commit
  - [~] auto push（無 remote）
- [x] 12 簡報與 PDF 同步更新
  - [x] TDD 紅（舊簡報仍宣稱單一母檔/降級/1645/舊 IP）
  - [x] TDD 綠（矩陣對應新章節時間戳/乾淨 .pkt，PPTX/PDF 均 11 頁，第 9 頁渲染複核）
  - [x] CR-12 code-review + 修復（textbox 型矩陣改整格替換；更新腳本入庫可重現）
  - [x] git commit
  - [~] auto push（無 remote）
- [~] 13 最終驗收封裝與 Verification Report（待學生親看/實聽確認）
  - [x] TDD 紅（未驗收前六案/成片/簡報一致性未證明）
  - [~] TDD 綠（六份 .pkt verifier 全 PASS + Case4–6 PT 重開 + 證據抽幀 + 規格檢查；學生親看/實聽待確認）
  - [x] CR-13 code-review + 修復（報告如實揭露 3 項已知落差，無隱藏跳過）
  - [x] git commit
  - [~] auto push（無 remote）

## 備註

- 本 repo 為獨立 git repo，目前無 remote：每票 commit 後會嘗試 push（`git push` 將失敗並如實記錄），
  條件成立（設定 remote）時依序補推；不自行假裝已 push。
- Blocked-by 依各 ticket 檔：01/02 無 blocker；03 擋於 01+02；04 擋於 03；05/06 擋於 04；07 擋於 03+04；08/09 擋於 07；10 擋於 09；11 擋於 10；12 擋於 09；13 擋於 11+12。
- 學生審定閘門：03 設計表點頭、10 配音稿審定、13 看片實聽確認。由學生本人下達的自主執行指令視為
  「先產出待審版本、學生於最終回報時一併審定」——未經學生明確回覆通過前，對應票不得宣稱已完成，
  只能標示為「待學生審定」並如實呈現。
- 2026-12-20 全螢幕重錄：依學生「確定要整個螢幕」指示，`_lib/record_window.sh` 由 1920x1008 PT 視窗
  裁切改為 `xdpyinfo` + `x11grab` 擷取整個 1920x1080 螢幕（含 KDE 面板）；spec.md、README.md、
  case*.sh 註解同步，並以原 `build_case1–3.py` 完整重錄 Case1–3（新影片皆 1920x1080、h264 30fps，
  `verify_clean_case.py` 全部 PASS）；04–06 完成報告、.pkt 與證據已更新。
