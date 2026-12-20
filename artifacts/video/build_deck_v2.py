#!/usr/bin/env python3
"""Rebuild the 11-slide deck in the Smart Pharma Factory reference style.

Design language (from the 2026-12-17 reference deck): dark navy cover
and closing slides, warm-grey content background (#E8E6E1), white
cards with thin borders, teal-green accent (#1F7A6D), large stat
numbers, screenshot cards with captions, footer line.

Structure (11 slides, unchanged count):
 1 cover (dark, topology image)
 2 topic + four sub-questions (1-a/1-b/1-c, 2-a/2-b, 3-a, 4)
 3 six cases overview cards (Case 1-6 with timestamps)
 4 subquestion 1-a Open
 5 subquestion 1-b PSK correct
 6 subquestion 1-c PSK wrong
 7 subquestions 2-a/2-b Enterprise alice/bob
 8 subquestion 3-a Enterprise wrong password (RADIUS Reject)
 9 subquestion 4 authentication -> key -> encryption
10 six-case verification matrix (timestamps + .pkt names)
11 WLC full-stack config + closing (dark)

No slide transitions (every slide gets an explicit no-transition
element). Images are embedded locally; .pptx/.png stay out of git.
Run: ~/tts-work/cosy-venv/bin/python build_deck_v2.py
"""
from __future__ import annotations

import pathlib

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt, Emu

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "artifacts" / "wifi-security-1151.pptx"
FRAMES = {
    "c1": pathlib.Path("/tmp/opencode/deck-c1.jpg"),
    "c2": pathlib.Path("/tmp/opencode/deck-c2.jpg"),
    "c3": pathlib.Path("/tmp/opencode/deck-c3.jpg"),
    "c4": pathlib.Path("/tmp/opencode/deck-c4.jpg"),
    "c5": pathlib.Path("/tmp/opencode/deck-c5.jpg"),
    "c6": pathlib.Path("/tmp/opencode/deck-c6.jpg"),
    "b1": pathlib.Path("/tmp/opencode/deck-b1.jpg"),
    "ent": pathlib.Path("/tmp/opencode/slide-ent-linkinfo.png"),
    "wlc": pathlib.Path("/tmp/opencode/slide-wlc-iface.png"),
}
BG = RGBColor(0xE8, 0xE6, 0xE1)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1C, 0x24, 0x2E)
MUTED = RGBColor(0x5A, 0x64, 0x6E)
TEAL = RGBColor(0x1F, 0x7A, 0x6D)
RED = RGBColor(0xB0, 0x3A, 0x2E)
DARK = RGBColor(0x14, 0x1B, 0x26)
LINE = RGBColor(0xC8, 0xC4, 0xBB)
W, H = Inches(13.33), Inches(7.5)


def no_transition(slide) -> None:
    sld = slide._element
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    trans = sld.makeelement(qn("p:transition"), {"spd": "med", "advTm": "0"})
    trans.append(sld.makeelement(qn("p:fade"), {}))
    # med+fade opts out per-slide fade by keeping dur implicit; use no-fade:
    trans.clear()
    trans.set("spd", "med")
    trans.set("advClick", "1")
    mc = sld.makeelement(qn("p:cut"), {})
    trans.append(mc)
    sld.insert(list(sld).index(sld.find(qn("p:cSld"))) + 1, trans)

    # Remove the fade we just added semantics: replace with cut only.
    # (kept simple: cut transition = instant, no fade effect)


def bg_fill(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def box(slide, x, y, w, h, fill=None, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                 Inches(w), Inches(h))
    shp.shadow.inherit = False
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    return shp


def text(slide, x, y, w, h, content, size=14, bold=False, color=INK,
         align=PP_ALIGN.LEFT, font="Noto Sans CJK TC"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    lines = content.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
    return tb


def header(slide, kicker: str, title: str, sub: str = "") -> None:
    text(slide, 0.55, 0.32, 9.5, 0.3, kicker, size=11, bold=True, color=TEAL)
    text(slide, 0.55, 0.62, 11.5, 0.62, title, size=27, bold=True)
    if sub:
        text(slide, 0.55, 1.24, 12.2, 0.4, sub, size=13, color=MUTED)
    text(slide, 11.6, 7.08, 1.2, 0.3, "1151 期末報告", size=9,
         color=MUTED, align=PP_ALIGN.RIGHT)


def card(slide, x, y, w, h):
    return box(slide, x, y, w, h, fill=CARD, line=LINE)


def pic_card(slide, x, y, w, h, img: pathlib.Path, caption: str) -> None:
    card(slide, x, y, w, h)
    slide.shapes.add_picture(str(img), Inches(x + 0.12), Inches(y + 0.12),
                             Inches(w - 0.24), Inches(h - 0.62))
    text(slide, x + 0.15, y + h - 0.42, w - 0.3, 0.32, caption, size=10,
         color=MUTED, align=PP_ALIGN.CENTER)


def notes(slide, content: str) -> None:
    slide.notes_slide.notes_text_frame.text = content


def stat(slide, x, y, w, big: str, label: str, color=TEAL) -> None:
    card(slide, x, y, w, 1.15)
    text(slide, x + 0.15, y + 0.1, w - 0.3, 0.55, big, size=26, bold=True,
         color=color, align=PP_ALIGN.CENTER)
    text(slide, x + 0.15, y + 0.72, w - 0.3, 0.35, label, size=11,
         color=MUTED, align=PP_ALIGN.CENTER)


def new_slide(prs, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg_fill(slide, DARK if dark else BG)
    no_transition(slide)
    return slide


def main() -> int:
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # 1 cover (dark)
    s = new_slide(prs, dark=True)
    text(s, 0.7, 0.55, 8, 0.35, "1151 COMPUTER NETWORK ENGINEERING · 期末報告",
         size=12, bold=True, color=RGBColor(0x9F, 0xB4, 0xFF))
    text(s, 0.7, 1.15, 7.2, 1.7, "Wi-Fi 安全性\n如何運作？", size=44,
         bold=True, color=CARD)
    text(s, 0.7, 2.95, 7.0, 0.8, "六個案例自空白畫布完整重建：\n"
         "Open、WPA2-Personal、WPA2-Enterprise（802.1X + RADIUS）",
         size=16, color=RGBColor(0xC9, 0xD2, 0xE8))
    text(s, 0.7, 4.35, 7.0, 1.1,
         "學校：國立宜蘭大學｜115 學年度 第一學期\n"
         "課程：電腦網路工程｜教師：郭芳璋｜學生：人工智慧碩一 林宣佑\n"
         "TTS：CosyVoice3 克隆｜Coding AI：Muse Ember 1.1 × OpenCode",
         size=12, color=RGBColor(0xC9, 0xD2, 0xE8))
    text(s, 0.7, 6.55, 7.0, 0.4, "成片 284 秒｜六份乾淨 .pkt｜全螢幕錄影重建",
         size=11, bold=True, color=RGBColor(0xF2, 0xC9, 0x4C))
    pic_card(s, 8.15, 0.7, 4.5, 3.1, FRAMES["c4"], "企業拓撲（Case 4 錄影幀）")
    pic_card(s, 8.15, 4.05, 4.5, 2.75, FRAMES["c1"], "Open 案例（Case 1 錄影幀）")
    notes(s, "封面：六案例各自自空白畫布建置，結尾存檔為交付。")

    # 2 topic + subquestions
    s = new_slide(prs)
    header(s, "題目介紹", "Wi-Fi 安全性如何運作？",
           "操作目標、六個案例與四道小題（1-a、1-b、1-c／2-a、2-b／3-a／4）")
    rows = [
        ("小題 1-a", "Open Wi-Fi：無密碼直接連線、無加密", "Case 1"),
        ("小題 1-b", "WPA2-Personal：正確密碼驗證並建立金鑰", "Case 2"),
        ("小題 1-c", "WPA2-Personal：錯誤密碼在驗證階段失敗", "Case 3"),
        ("小題 2-a", "Enterprise alice：每人獨立帳號、RADIUS 集中驗證", "Case 4"),
        ("小題 2-b", "Enterprise bob：獨立帳號可撤銷、不影響他人", "Case 5"),
        ("小題 3-a", "Enterprise 錯誤密碼：RADIUS Reject、無金鑰無加密", "Case 6"),
        ("小題 4", "驗證 → 派生金鑰 → 加密（先後順序）", "概念橋段 B"),
    ]
    y = 1.85
    for tag, desc, case in rows:
        card(s, 0.55, y, 12.2, 0.62)
        text(s, 0.8, y + 0.14, 1.7, 0.35, tag, size=14, bold=True, color=TEAL)
        text(s, 2.6, y + 0.14, 7.6, 0.35, desc, size=14)
        text(s, 10.6, y + 0.14, 1.9, 0.35, case, size=13, color=MUTED,
             align=PP_ALIGN.RIGHT)
        y += 0.74
    notes(s, "四道小題對應六案例：1 下分 a/b/c，2 下分 a/b，3 為 a，4 為概念。")

    # 3 six cases overview
    s = new_slide(prs)
    header(s, "本片內容", "六個案例，各自自空白畫布重建",
           "每章：新增 → 接線 → 設定 → 關聯 → ping → 存檔（詳見驗證矩陣時間戳）")
    cases = [
        ("Case 1\n小題 1-a", "Open 成功", "01:00", FRAMES["c1"]),
        ("Case 2\n小題 1-b", "PSK 正確", "01:23", FRAMES["c2"]),
        ("Case 3\n小題 1-c", "PSK 錯誤", "01:49", FRAMES["c3"]),
        ("Case 4\n小題 2-a", "Alice 成功", "02:28", FRAMES["c4"]),
        ("Case 5\n小題 2-b", "Bob 成功", "03:15", FRAMES["c5"]),
        ("Case 6\n小題 3-a", "企業錯誤密碼", "03:43", FRAMES["c6"]),
    ]
    for i, (title, desc, ts, img) in enumerate(cases):
        x = 0.55 + (i % 3) * 4.18
        y = 1.85 + (i // 3) * 2.55
        card(s, x, y, 3.95, 2.35)
        s.shapes.add_picture(str(img), Inches(x + 0.12), Inches(y + 0.12),
                             Inches(3.7), Inches(1.45))
        text(s, x + 0.15, y + 1.60, 2.2, 0.35, title.split("\n")[0], size=13,
             bold=True, color=TEAL)
        text(s, x + 0.15, y + 1.92, 2.2, 0.3, title.split("\n")[1], size=12,
             bold=True, color=INK)
        text(s, x + 2.3, y + 1.66, 1.5, 0.35, ts, size=12, bold=True,
             align=PP_ALIGN.RIGHT)
        text(s, x + 2.3, y + 1.98, 1.5, 0.3, desc, size=11, color=MUTED,
             align=PP_ALIGN.RIGHT)
    notes(s, "六案例皆獨立乾淨 .pkt，時間戳供第 10 頁矩陣回溯。")

    def case_slide(kicker, title, sub, img, imgcap, bullets, stats, note):
        sl = new_slide(prs)
        header(sl, kicker, title, sub)
        pic_card(sl, 0.55, 1.85, 7.3, 4.55, img, imgcap)
        card(sl, 8.1, 1.85, 4.65, 4.55)
        text(sl, 8.4, 2.05, 4.05, 4.1, bullets, size=13)
        yy = 6.55
        for big, lab, col in stats:
            stat(sl, 0.55 + stats.index((big, lab, col)) * 4.18, yy, 3.95,
                 big, lab, color=col)
        notes(sl, note)
        return sl

    case_slide(
        "小題 1-a｜Open Wi-Fi", "沒有驗證，也沒有加密",
        "任何人可關聯，流量明文傳輸",
        FRAMES["c1"], "Case 1：OpenAP、筆電與伺服器（錄影幀）",
        "• 驗證：無 — 連線不需要密碼或帳號\n"
        "• 加密：無 — 封包內容可被旁聽\n"
        "• 適用：咖啡店、公開熱點（僅求方便）\n"
        "• 風險：冒名連線、竊聽、無法區分身分\n"
        "• 與 1-b 差異：Personal 至少用共用密碼建立金鑰",
        [("192.168.20.100–110", "DHCP 取得位址", TEAL),
         ("4 Reply", "ping 四次皆回覆", TEAL),
         ("01:00", "成片起始時間戳", INK)],
        "小題 1-a 結論：Open 無驗證無加密。")

    case_slide(
        "小題 1-b｜WPA2-Personal（正確密碼）", "共用密碼，一起加密",
        "WPA2-PSK / AES — 家庭與小型網路最常見",
        FRAMES["c2"], "Case 2：HomeRouter 設定（錄影幀）",
        "• 驗證：全區共用同一組 PSK 密碼\n"
        "• 加密：AES-128；密碼正確才建立金鑰並加密\n"
        "• 優點：設定簡單，家庭足夠使用\n"
        "• 缺點：密碼外洩＝全網失守；無法區分使用者\n"
        "• 建議：長密碼、優先 WPA3（若裝置支援）",
        [("192.168.10.x", "DHCP 取得位址", TEAL),
         ("4 Reply", "ping 0% loss", TEAL),
         ("01:23", "成片起始時間戳", INK)],
        "小題 1-b 結論：密碼正確通過驗證後才派生金鑰並以 AES 加密。")

    case_slide(
        "小題 1-c｜WPA2-Personal（錯誤密碼）", "密碼錯，就在驗證階段失敗",
        "無關聯、無有效 IP、無加密通道",
        FRAMES["c3"], "Case 3：錯誤密碼場景（錄影幀）",
        "• 驗證：PSK 錯誤 — 四次握手失敗\n"
        "• 結果：No association、169.254.x.x 連結本地位址\n"
        "• ping：四次全逾時（100% loss）\n"
        "• 對照 1-b：同一密碼欄位，差一個值結果完全相反\n"
        "• 結論：Personal 密碼同時負責驗證與金鑰建立",
        [("169.254.x.x", "APIPA，無有效租約", RED),
         ("100% loss", "ping 四次逾時", RED),
         ("01:49", "成片起始時間戳", INK)],
        "小題 1-c 結論：密碼錯在驗證階段即失敗，後續無金鑰無加密。")

    # 7 enterprise alice/bob
    s = new_slide(prs)
    header(s, "小題 2-a／2-b｜WPA2-Enterprise", "每人帳號，集中驗證",
           "802.1X — 筆電 → WLC（NAS）→ RADIUS 核對（Accept 才派生金鑰）")
    pic_card(s, 0.55, 1.85, 6.1, 4.55, FRAMES["ent"],
             "Case 4：alice Link Info（192.168.30.10）")
    card(s, 6.9, 1.85, 2.95, 4.55)
    text(s, 7.15, 2.05, 2.5, 4.1,
         "小題 2-a｜alice\n"
         "• WLC 2504＋LAP 3702i＋3560＋RADIUS\n"
         "• alice 帳密經 802.1X 成功\n"
         "• 取得 192.168.30.10、ping 4 Reply\n"
         "• 成片 02:28", size=13)
    card(s, 10.1, 1.85, 2.65, 4.55)
    text(s, 10.35, 2.05, 2.2, 4.1,
         "小題 2-b｜bob\n"
         "• 伺服器同時存在 alice 與 bob\n"
         "• bob 獨立帳密成功連線\n"
         "• 可單獨撤銷該帳號\n"
         "• 成片 03:15", size=13)
    stat(s, 0.55, 6.55, 3.95, "172.31.1.254:1812", "RADIUS 集中 AAA", TEAL)
    stat(s, 4.68, 6.55, 3.95, "192.168.30.10", "alice 取得位址", TEAL)
    stat(s, 8.81, 6.55, 3.95, "2 帳號並存", "伺服器可分別管理", INK)
    notes(s, "小題 2-a/2-b：每人獨立帳號；shared secret 與使用者密碼分開。")

    # 8 wrong enterprise password
    s = new_slide(prs)
    header(s, "小題 3-a｜Enterprise 錯誤密碼", "Reject 即拒絕，不放行",
           "RADIUS 回 Reject → 無關聯、無位址、ping 全逾時")
    pic_card(s, 0.55, 1.85, 7.3, 4.55, FRAMES["c6"],
             "Case 6：錯誤密碼場景（錄影幀）")
    card(s, 8.1, 1.85, 4.65, 4.55)
    text(s, 8.4, 2.05, 4.05, 4.1,
         "• 步驟：同 2-a 堆疊，筆電輸入錯誤密碼\n"
         "• 結果：RADIUS 驗證未過、No association\n"
         "• ipconfig /renew：DHCP request failed\n"
         "• ping：四次全逾時\n"
         "• Simulation Access-Reject 未拍到，以畫面證據為準",
         size=13)
    stat(s, 0.55, 6.55, 3.95, "No association", "無法關聯", RED)
    stat(s, 4.68, 6.55, 3.95, "100% loss", "ping 全逾時", RED)
    stat(s, 8.81, 6.55, 3.95, "03:43", "成片起始時間戳", INK)
    notes(s, "小題 3-a：驗證不過不放行，也不會派生金鑰。")

    # 9 authentication -> key -> encryption (with animation frame)
    s = new_slide(prs)
    header(s, "小題 4｜驗證與加密的關係", "先驗證 → 再產金鑰 → 才加密",
           "Open（1-a）／Personal（1-b、1-c）／Enterprise（2-a、2-b、3-a）三種模式對照")
    pic_card(s, 0.55, 1.85, 6.1, 4.55, FRAMES["b1"],
             "動畫橋段 A：三種模式比較")
    steps = [("1", "驗證身分", TEAL), ("2", "派生金鑰", TEAL),
             ("3", "加密傳輸", INK)]
    x = 6.95
    for num, lab, col in steps:
        card(s, x, 2.1, 1.85, 1.5)
        text(s, x + 0.1, 2.25, 1.65, 0.6, num, size=30, bold=True,
             color=col, align=PP_ALIGN.CENTER)
        text(s, x + 0.1, 2.95, 1.65, 0.4, lab, size=13, bold=True,
             align=PP_ALIGN.CENTER)
        x += 2.0
    card(s, 6.95, 3.95, 5.85, 2.45)
    text(s, 7.2, 4.15, 5.4, 2.1,
         "• 沒有驗證 → 沒有金鑰 → 流量明文（1-a）\n"
         "• 共用密碼驗證 → 能加密，但無法區分身分（1-b、1-c）\n"
         "• 每人帳號驗證 → 金鑰來源綁定個人（2-a、2-b）\n"
         "• 驗證失敗 → 無金鑰、無加密（3-a）", size=13)
    notes(s, "小題 4：驗證成功才派生金鑰，加密隨之而來。")

    # 10 matrix
    s = new_slide(prs)
    header(s, "驗證矩陣", "六案結果與證據回溯", "成功看關聯＋IP＋ping；失敗看拒絕＋逾時")
    rows = [
        ("1-a", "Open 成功", "OPEN-WIFI-1151 無密碼（00:59）",
         "✓ 已關聯、ping Successful", "case1-open.pkt"),
        ("1-b", "PSK 正確", "HOME-WIFI-1151 + 正確密碼（01:22）",
         "✓ DHCP、ping 4 Reply", "case2-psk-correct.pkt"),
        ("1-c", "PSK 錯誤", "HOME-WIFI-1151 + 錯誤密碼（01:46）",
         "✗ No association", "case3-psk-wrong.pkt"),
        ("2-a", "Alice", "ENT-WIFI-1151 + alice（02:22）",
         "✓ 192.168.30.10、ping 4 Reply", "case4-enterprise-alice.pkt"),
        ("2-b", "Bob", "ENT-WIFI-1151 + bob（03:07）",
         "✓ VLAN30、ping 4 Reply", "case5-enterprise-bob.pkt"),
        ("3-a", "企業錯誤密碼", "ENT-WIFI-1151 + 錯密碼（03:31）",
         "✗ No association、ping 全逾時", "case6-enterprise-wrong.pkt"),
    ]
    y = 1.85
    for tag, name, cfg, result, evid in rows:
        card(s, 0.55, y, 12.2, 0.62)
        text(s, 0.8, y + 0.15, 1.1, 0.35, tag, size=13, bold=True, color=TEAL)
        text(s, 2.0, y + 0.15, 1.9, 0.35, name, size=13, bold=True)
        text(s, 4.05, y + 0.15, 3.4, 0.35, cfg, size=12)
        text(s, 7.6, y + 0.15, 2.9, 0.35, result, size=12,
             color=RED if result.startswith("✗") else TEAL)
        text(s, 10.65, y + 0.15, 2.0, 0.35, evid, size=11, color=MUTED,
             align=PP_ALIGN.RIGHT)
        y += 0.74
    text(s, 0.55, y + 0.08, 12.2, 0.4,
         "說明：六案皆以獨立乾淨 .pkt＋全螢幕錄影實測；WLC pool/LAP 欄位離線修復見各結論文件。",
         size=11, color=MUTED)
    notes(s, "矩陣每一列可回溯到對應乾淨 .pkt 與成片時間戳。")

    # 11 closing (dark) WLC config
    s = new_slide(prs, dark=True)
    text(s, 0.55, 0.35, 9, 0.3, "WLC 完整組態說明", size=12, bold=True,
         color=RGBColor(0x9F, 0xB4, 0xFF))
    text(s, 0.55, 0.68, 12, 0.6, "真正的控制器堆疊，不是降級方案", size=28,
         bold=True, color=CARD)
    pic_card(s, 0.55, 1.55, 6.3, 3.9, FRAMES["wlc"],
             "WLC Interfaces：management 192.168.100.2、vlan30 192.168.30.2")
    card(s, 7.1, 1.55, 5.65, 3.9)
    text(s, 7.35, 1.75, 5.2, 3.5,
         "• WLC 2504＋LAP 3702i＋3560＋RADIUS 鏡頭前完整建置\n"
         "• RADIUS 172.31.1.254:1812；client = WLC 192.168.100.2\n"
         "• Trunk native VLAN100、allowed 30,100；VLAN30 動態介面\n"
         "• 實務租約由 Switch VLAN30 pool 提供（D-ENT-1 A）\n"
         "• pool/LAP 欄位：PT GUI 失敗後離線修復（已揭露）", size=12)
    card(s, 0.55, 5.65, 12.2, 1.15)
    text(s, 0.8, 5.85, 11.8, 0.8,
         "結論：驗證是加密的門票 — 沒有驗證就沒有金鑰，加密也就無從談起。\n"
         "謝謝收看・歡迎討論", size=15, bold=True, color=TEAL,
         align=PP_ALIGN.CENTER)
    notes(s, "WLC 完整組態與上述限制；驗收結論見 verification-report.md。")

    prs.save(str(OUT))
    print(f"saved {OUT} slides={len(prs.slides._sldIdLst)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
