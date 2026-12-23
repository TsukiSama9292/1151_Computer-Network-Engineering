#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Build the Word report (.docx) from the verified deliverables.

Mirrors the deck + film: topic, six cases mapped to sub-questions
Case 1/Case 2/Case 3, Case 4/Case 5, Case 6, 4, addressing table, verification matrix
with film timestamps, WLC stack description, and disclosed limits.
Run via uv: uv run --group deck python -m wifi_security.video.build_docx
"""
from __future__ import annotations

import pathlib

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from wifi_security.paths import ARTIFACTS

OUT = ARTIFACTS / "wifi-security.docx"


def set_font(run, size=11, bold=False, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Noto Sans CJK TC"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Noto Sans CJK TC")
    if color:
        run.font.color.rgb = color


def para(doc, text, size=11, bold=False, align=None, color=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    set_font(r, size=size, bold=bold, color=color)
    return p


def heading(doc, text, level=1):
    h = doc.add_heading(level=level)
    h.clear()
    r = h.add_run(text)
    set_font(r, size=18 if level == 1 else 14, bold=True,
             color=RGBColor(0x1F, 0x7A, 0x6D))
    return h


def bullets(doc, items: list[str]):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.clear()
        r = p.add_run(item)
        set_font(r, size=11)


def table(doc, headers: list[str], rows: list[list[str]]):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        set_font(r, size=10, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(val)
            set_font(r, size=10)
    return t


def main() -> int:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Noto Sans CJK TC"
    style.font.size = Pt(11)
    for sec in doc.sections:
        sec.top_margin = sec.bottom_margin = Pt(54)
        sec.left_margin = sec.right_margin = Pt(63)

    para(doc, "1151 電腦網路工程期末報告", size=20, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "Wi-Fi 安全性如何運作？", size=16, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "國立宜蘭大學｜115 學年度 第一學期｜人工智慧碩一 林宣佑｜"
              "教師：郭芳璋老師", align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "語音：CosyVoice3 克隆合成｜程式：Muse Ember 1.1 × OpenCode"
              "（X11 GUI 操作）｜成片：wifi-security-115Case 3leanrebuilt.mp4（301.2 秒）",
         align=WD_ALIGN_PARAGRAPH.CENTER)

    heading(doc, "摘要", 1)
    para(doc, "本報告以 Packet Tracer 9.0.1 自空白畫布完整重建六個案例，"
              "每案在鏡頭前完成新增裝置、接線、設定、連接、ping 與存檔，"
              "交付六份乾淨 .pkt 與一支 1080p 成片。四道小題的對應如下："
              "Case 1 Open、Case 2 PSK 正確、Case 3 PSK 錯誤；Case 4 alice、Case 5 bob、"
              "Case 6 企業錯誤密碼；4 驗證與加密的先後關係。")

    heading(doc, "一、Open Wi-Fi（小題 Case 1）與 WPA2-Personal（小題 Case 2、Case 3）", 1)
    bullets(doc, [
        "Case 1：OpenAP＋筆電＋伺服器自空白畫布建置，不設密碼與加密；"
        "筆電直接連接、DHCP 取得 192.168.20.100–110、ping 伺服器 4 Reply。",
        "Case 2：HomeRouter 建立 HOME-WIFI-1151（WPA2-PSK/AES），"
        "筆電以正確密碼連接、取得 192.168.10.100–110、ping 4 Reply。",
        "Case 3：同設定改錯密碼後無法連接、僅得 169.254.x.x、ping 全逾時。",
        "結論（Case 1/Case 2/Case 3）：Open 無驗證無加密；Personal 驗證通過才派生金鑰並加密，密碼錯在驗證階段即失敗。",
    ])
    para(doc, "補充：OWE（Opportunistic Wireless Encryption，機會性無線加密，又稱 Enhanced Open）。"
              "IETF RFC 8110 於 2017 年 3 月發布規範，Wi-Fi Alliance 於 2018 年 6 月推出 "
              "Wi-Fi CERTIFIED Enhanced Open 認證，與 WPA3 同年推出但不依賴 WPA3。它在 802.11 "
              "連接建立時額外做 ECDH（橢圓曲線 Diffie-Hellman）金鑰交換，再走 4-way handshake "
              "派生每台裝置獨有的配對金鑰加密流量：使用者完全不需要輸入密碼，體驗與傳統 Open "
              "一樣，但流量不再明文——可防範被動竊聽與低階封包注入（例如偽造 deauth "
              "下線攻擊）。傳統 Open（見 Case 1）完全沒有驗證也沒有加密，流量明文可被直接"
              "攔截；OWE 則是「有加密、無驗證」：因為金鑰交換沒有身分認證，攻擊者仍可用"
              "假冒的 AP（evil twin）做中間人，AB 雙方在不知情下與冒充者建立金鑰，因此 "
              "OWE 不能取代 WPA2/WPA3 的驗證，端對端仍應使用 HTTPS/TLS。本報告 Case 1 實測的是"
              "PT 9.0.1 的傳統 Open，未實作 OWE。")

    heading(doc, "二、WPA2-Enterprise（小題 Case 4、Case 5、Case 6）", 1)
    bullets(doc, [
        "堆疊：WLC 2504＋LAP 3702i＋Catalyst 3560＋Server-PT（RADIUS AAA）＋筆電；"
        "Switch Fa0/1、Fa0/3 為 trunk（native VLAN100、allowed 30,100），Fa0/5 access VLAN20。",
        "Case 4：alice 經 802.1X 連接 ENT-WIFI-1151（WPA2-Enterprise），取得 192.168.30.10，ping 4 Reply。",
        "Case 5：bob 獨立帳密同樣成功；伺服器同時存在 alice 與 bob，可單獨撤銷。",
        "Case 6：錯誤密碼經 RADIUS 拒絕，No association、無有效 IP、ping 全逾時。",
        "結論（Case 4/Case 5/Case 6）：每人獨立帳號、RADIUS 集中 AAA；Accept 才放行並派生金鑰，Reject 直接拒絕。",
    ])

    heading(doc, "三、驗證與加密的關係（小題 4）", 1)
    para(doc, "順序是先驗證身分，成功後才派生本次連線的金鑰，金鑰有了才有加密。"
              "沒有驗證就沒有金鑰，也就沒有加密保護（Case 1）；共用密碼能加密但無法"
              "區分身分（Case 2、Case 3）；每人帳號使金鑰來源綁定個人（Case 4、Case 5）；"
              "驗證失敗則無金鑰、無加密（Case 6）。")

    heading(doc, "四、位址與設定總表", 1)
    table(doc, ["網路", "位址段", "DHCP 來源", "案例"], [
        ["Home", "192.168.10.0/24", "HomeRouter 池 .100–110", "Case 2、Case 3"],
        ["Open", "192.168.20.0/24", "OpenServer 池 .100–110", "Case 1"],
        ["管理網", "192.168.100.0/24", "Switch MGMT 池 .11–20", "Case 4、Case 5、Case 6"],
        ["VLAN30", "192.168.30.0/24", "Switch VLAN30 池 .10–20", "Case 4、Case 5、Case 6"],
        ["RADIUS", "172.31.1.0/24", "靜態 172.31.1.254", "Case 4、Case 5、Case 6"],
    ])
    para(doc, "關鍵值：WLC 管理 192.168.100.2、vlan30 192.168.30.2；"
              "RADIUS 172.31.1.254:1812，shared secret 與使用者密碼分開；"
              "帳號 alice、bob 為 lab demo。", size=10)

    heading(doc, "五、六案驗證矩陣", 1)
    table(doc, ["小題", "案例", "成片時間戳", "結果", "乾淨檔案"], [
        ["Case 1", "Open 成功", "01:04", "✓ 連接、ping Successful", "case1-open.pkt"],
        ["Case 2", "PSK 正確", "01:29", "✓ DHCP、ping 4 Reply", "case2-psk-correct.pkt"],
        ["Case 3", "PSK 錯誤", "01:55", "✗ No association", "case3-psk-wrong.pkt"],
        ["Case 4", "Alice", "02:35", "✓ 192.168.30.10、ping 4 Reply", "case4-enterprise-alice.pkt"],
        ["Case 5", "Bob", "03:22", "✓ VLAN30、ping 4 Reply", "case5-enterprise-bob.pkt"],
        ["Case 6", "企業錯誤密碼", "03:47", "✗ No association、ping 全逾時", "case6-enterprise-wrong.pkt"],
    ])

    heading(doc, "六、限制與揭露", 1)
    bullets(doc, [
        "WLC internal DHCP pool 與 LAP Primary Controller 兩欄位：PT 9.0.1 GUI 在新鮮頁面無法寫入，已離線修復存檔並於各結論文件揭露；錄影未更動，runtime 租約來自 Switch VLAN30 池（D-ENT-1 A）。",
        "Simulation 的 Access-Accept／Access-Reject 幀未拍到事件列；以 LinkInfo＋IP＋ping 為準，結論句已在口播說明。",
        "成片採窗口選段（設定段加速保留、證據段低速），點擊維持即時速度，等待死空氣已去除。",
        "ffmpeg 呼叫已設上限（8 GiB 位址空間、最多 4 線程、逐段合成），避免 OOM。投影片每頁轉場為 cut（無淡出效果）。",
    ])

    heading(doc, "七、結論", 1)
    para(doc, "驗證是加密的門票：Open（Case 1）無門，Personal（Case 2、Case 3）以共用密碼守門，"
              "Enterprise（Case 4、Case 5、Case 6）以每人帳號經 RADIUS 集中驗證。先驗證、再派生金鑰、"
              "才加密 — 這是家庭 Wi-Fi 與企業 Wi-Fi 的根本差異。謝謝收看。")

    doc.save(str(OUT))
    print(f"saved {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
