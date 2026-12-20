# 1151 電腦網路工程 — Wi-Fi 安全性

本詞彙表定義「Wi-Fi 安全性如何運作？」期末報告重製工作的共用語言，確保討論中的關鍵詞不被誤解。

## Language

**案例章節 (Case Chapter)**:
六個驗證案例（Open、PSK 正確、PSK 錯誤、Alice、Bob、Enterprise 錯誤密碼）各自獨立成章；每一章是一段從零開始的完整操作，最終剪接成同一支影片。
_Avoid_: 案例片段、case（混指檔案與章節時）

**起始空白畫布 (Blank Starting Canvas)**:
案例章節錄影的起點狀態：Packet Tracer 開啟後尚未放置任何裝置的畫面。交付的 .pkt 不是空白的，它是從這張畫面操作到完的結果。
_Avoid_: 空白 .pkt（交付物並非空白）

**乾淨 .pkt (Clean Packet)**:
由一張 **起始空白畫布** 經完整操作建置、只含該案例所需裝置與連線後存檔的 Packet Tracer 檔案；多個案例各自一份。Packet Tracer 存檔必含的畫面外電源裝置（Power Distribution Device）是軟體內建模板、不屬於使用者放置的裝置，不影響「乾淨」的認定。
_Avoid_: 母檔三區拓撲、複製主檔改密碼的案例檔

**完整操作 (Complete Operation)**:
在鏡頭前完成裝置新增、連接、設定與連線測試的全部步驟，不承接前一章的拓撲、也不省略中間步驟。
_Avoid_: 半套、承接上章、只拍結果

**降級 (Downgrade)**:
(已否決) 以 HomeRouter Guest 無線取代 WLC 2504＋LAP 3702i＋3560＋RADIUS 的 Enterprise 組態。Enterprise 案例必須使用未降級的完整組態。
_Avoid_: 簡化拓撲、替代方案（用於指 Enterprise 組態時）
