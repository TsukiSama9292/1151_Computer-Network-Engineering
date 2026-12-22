# 0001: MIT 主專案 + GPL pt9 子模組

## Status

Accepted — 2026-12-22（grill-with-docs 共識）

## Context

本倉庫是我的 Wi-Fi 安全性報告工具鏈（案例章節建置、驗證、影片/簡報/文件建置）。
其中 Packet Tracer `.pkt` 解碼器 `pt9.py` 不是我的程式碼：它是上游
`aacanadaa/packet-tracer-pkt-format` 的 GPL-3.0-or-later 作品（© aacanadaa，2026）。
先前它以 vendor 副本（`pt9.py` + GPL `LICENSE` 兩支檔案）直接躺在倉庫樹裡，
與我的程式碼混雜：根目錄沒有授權聲明、我的 24 支腳本沒有任何授權標頭，
任何人掃描此倉庫都無法分清哪些是 MIT、哪些是 GPL。

目標是達到完整、乾淨的授權狀態：專案本身以 MIT 授權發佈。

## Decision

1. **主專案 MIT**：根目錄新增 MIT `LICENSE`（Copyright © 2026 TsukiSama9292），
   涵蓋所有 tracked 的自有內容（程式碼、文件、追蹤中的資料檔）。
   自有 `.py`/`.sh` 逐檔補 `SPDX-License-Identifier: MIT` 標頭。
2. **pt9 改為 git 子模組**：刪除 vendor 副本，在 `third_party/` 目錄以子模組引用
   上游倉庫，釘選固定 commit（不浮動 main）。GPL 全文與標頭留在子模組內不動。
3. **呼叫方式不變**：驗證/修復腳本以 subprocess 呼叫 `python3 pt9.py decode|encode`，
   從不 `import pt9`——GPL 程式作為獨立程式被執行，主專案程式碼與其是聚合關係。
4. **邊界聲明**：根目錄 `NOTICE` 一行一項列明第三方邊界（pt9 GPL 子模組、
   AI_Animation 致謝、Smart-Pharma 範本、CosyVoice 外部相依）。
5. **更新政策**：子模組釘選僅手動、按需升級；升級後必須重跑案例驗證通過才提交。

## Alternatives Considered

- **維持 vendor 副本**：GPL 檔案直接放在 MIT 樹中，授權偵測混亂、
  邊界不乾淨、且無法追蹤上游版本。
- **嘗試將 pt9 改以 MIT 授權**：無權代上游改授權，不可行。
- **放棄使用 pt9**：驗證/修復管線依賴其 decode/encode，沒有替代品。

## Consequences

- 優點：主倉庫授權單一乾淨（GitHub 顯示 MIT）；pt9 的 GPL 與著作權完整保留在子模組；
  釘選版本可重現；路徑由中央 `paths` 模組統一管理，升級只動釘選與路徑常數。
- 代價：fresh clone 需 `--recurse-submodules`；子模組帶入完整上游樹（src/tests 等），
  不再是精簡兩檔；子模組目錄在 `git status` 中以指標形式呈現。
- 注意：此區分是工程慣例（獨立程式聚合），不是法律意見。若日後將含子模組的完整包
  作為單一產品散佈，pt9 部分的 GPL 義務仍存在，但主專案 MIT 程式碼主體不受影響。
