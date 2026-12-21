#!/usr/bin/env python3
"""Build the new 11-slide Wi-Fi deck from the Smart Pharma reference template.

Template: /home/user/Desktop/Smart-Pharma-Factory_指針儀表PoC_三階段簡報_2026-12-17.pptx
Its masters/layouts/theme are kept; every slide's shapes are rebuilt
in the same coordinates so the design language matches the reference:
dark COVER + DARK closing, warm-grey CONTENT background, white cards,
teal accent, big stat numbers, screenshot cards with captions.

Content rules (student-confirmed):
- The teacher's original four questions are quoted verbatim; they are
  never renamed. Case 1-6 are our own cases, labelled only as cases.
- No 1-a/1-b/1-c sub-labels anywhere.
- Slides may show Packet Tracer operation frames, but never a frame
  of the finished film playing slides (no picture-in-picture of deck).
- Every slide gets an explicit cut transition (no fade).

Run: ~/tts-work/cosy-venv/bin/python build_deck_v3.py
"""
from __future__ import annotations

import copy
import pathlib

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATE = pathlib.Path(
    "/tmp/opencode/template600.pptx")
OUT = ROOT / "artifacts" / "wifi-security-1151.pptx"

TEAL = RGBColor(0x1F, 0x7A, 0x6D)
INK = RGBColor(0x1C, 0x24, 0x2E)
MUTED = RGBColor(0x5A, 0x64, 0x6E)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xC8, 0xC4, 0xBB)
RED = RGBColor(0xB0, 0x3A, 0x2E)
DARKTXT = RGBColor(0xFF, 0xFF, 0xFF)
DARKMUT = RGBColor(0xC9, 0xD2, 0xE8)

FRAMES = {
    "c1": pathlib.Path("/tmp/opencode/deck-c1.jpg"),
    "c2": pathlib.Path("/tmp/opencode/deck-c2.jpg"),
    "c3": pathlib.Path("/tmp/opencode/deck-c3.jpg"),
    "c4": pathlib.Path("/tmp/opencode/deck-c4.jpg"),
    "c5": pathlib.Path("/tmp/opencode/deck-c5.jpg"),
    "c6": pathlib.Path("/tmp/opencode/deck-c6.jpg"),
    "b1": pathlib.Path("/tmp/opencode/deck-b1.jpg"),
    "b2": pathlib.Path("/tmp/opencode/deck-c6.jpg"),
    "ent": pathlib.Path("/tmp/opencode/slide-ent-linkinfo.png"),
    "wlc": pathlib.Path("/tmp/opencode/slide-wlc-iface.png"),
}
# Teacher's original questions (verbatim, authoritative).
Q1 = "Open Wi-Fi 與 WPA2-Personal 有什麼不同？"
Q2 = "WPA2-Personal 與 WPA2-Enterprise 有何差異？"
Q3 = "RADIUS Server 的用途是什麼？"
Q4 = "Wi-Fi 身份驗證與流量加密有什麼關係？"


def no_transition(slide) -> None:
    sld = slide._element
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    trans = sld.makeelement(qn("p:transition"), {"spd": "med", "advClick": "1"})
    trans.append(sld.makeelement(qn("p:cut"), {}))
    cSld = sld.find(qn("p:cSld"))
    idx = list(sld).index(cSld)
    sld.insert(idx + 1, trans)


def clear_shapes(slide) -> None:
    for shp in list(slide.shapes):
        if shp.shape_type == 14 and shp.is_placeholder and \
                str(shp.placeholder_format.type) == "SLIDE_NUMBER (13)":
            continue
        sp = shp._element
        sp.getparent().remove(sp)


def rect(slide, x, y, w, h, fill=CARD, line=LINE, rounded=False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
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
    for i, line in enumerate(content.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
        r._r.get_or_add_rPr().set("ea", font) if False else None
    return tb


def title_ph(slide, content, size=28, color=INK):
    for ph in slide.placeholders:
        if ph.has_text_frame and "Slide Number" not in ph.name:
            ph.text = ""
            p = ph.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = content
            r.font.size = Pt(size)
            r.font.bold = True
            r.font.color.rgb = color
            r.font.name = "Noto Sans CJK TC"
            return ph
    return text(slide, 0.62, 0.4, 12.1, 0.62, content, size=size, bold=True,
                color=color)


def subhead(slide, content, color=MUTED):
    return text(slide, 0.62, 1.02, 12.1, 0.35, content, size=13, color=color)


def pic_card(slide, x, y, w, h, img: pathlib.Path, caption: str):
    rect(slide, x, y, w, h)
    slide.shapes.add_picture(str(img), Inches(x + 0.07), Inches(y + 0.07),
                             Inches(w - 0.14), Inches(h - 0.55))
    text(slide, x + 0.1, y + h - 0.42, w - 0.2, 0.3, caption, size=10,
         color=MUTED, align=PP_ALIGN.CENTER)


def stat_card(slide, x, y, w, big, label, color=TEAL):
    rect(slide, x, y, w, 1.15)
    text(slide, x + 0.15, y + 0.08, w - 0.3, 0.55, big, size=24, bold=True,
         color=color, align=PP_ALIGN.CENTER)
    text(slide, x + 0.15, y + 0.72, w - 0.3, 0.32, label, size=11,
         color=MUTED, align=PP_ALIGN.CENTER)


def notes(slide, content: str) -> None:
    slide.notes_slide.notes_text_frame.text = content


def new_slide(prs, layout_name: str):
    layout = next(l for l in prs.slide_layouts if l.name == layout_name)
    slide = prs.slides.add_slide(layout)
    no_transition(slide)
    return slide


def main() -> int:
    prs = Presentation(str(TEMPLATE))
    # drop all template slides, keep masters/layouts/theme
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        rId = sldId.get(qn("r:id"))
        rel = prs.part.rels[rId]
        prs.part.drop_rel(rId)
        sldIdLst.remove(sldId)
    # remove now-orphaned slide parts is handled by pptx on save only
    # partially; explicitly keep the package valid by saving via prs.

    # 1 cover
    s = new_slide(prs, "DARK")
    text(s, 0.82, 1.5, 7.0, 0.3, "1151 COMPUTER NETWORK ENGINEERING · 期末報告",
         size=12, bold=True, color=RGBColor(0x9F, 0xB4, 0xFF))
    text(s, 0.8, 1.98, 7.2, 1.75, "Wi-Fi 安全性\n如何運作？", size=40, bold=True,
         color=DARKTXT)
    text(s, 0.85, 4.02, 6.4, 0.4, "六個案例自空白畫布完整重建", size=16,
         color=DARKMUT)
    text(s, 0.85, 6.55, 6.6, 0.3,
         "國立宜蘭大學｜人工智慧碩一 林宣佑｜教師：郭芳璋老師", size=11,
         color=DARKMUT)
    pic_card(s, 8.3, 0.7, 4.4, 3.0, FRAMES["c4"], "Case 4：企業拓撲（錄影幀）")
    pic_card(s, 8.3, 3.95, 4.4, 2.8, FRAMES["c1"], "Case 1：Open 拓撲（錄影幀）")
    notes(s, "封面圖片皆為操作錄影幀，不是成片播放畫面。")

    # 2 topic + original questions verbatim
    s = new_slide(prs, "CONTENT")
    title_ph(s, "題目介紹")
    subhead(s, "老師原始題目與操作目標；Case 1～6 是我們自製的案例，用來回答下列問題。")
    qs = [(Q1, "Case 1、2、3"), (Q2, "Case 4、5"), (Q3, "Case 4、5、6"),
          (Q4, "概念橋段＋全部案例")]
    y = 1.6
    for q, case in qs:
        rect(s, 0.62, y, 12.1, 0.78)
        text(s, 0.9, y + 0.2, 8.8, 0.4, q, size=17, bold=True, color=TEAL)
        text(s, 10.3, y + 0.2, 2.1, 0.4, case, size=13, color=MUTED,
             align=PP_ALIGN.RIGHT)
        y += 0.95
    rect(s, 0.62, 5.35, 12.1, 1.25)
    text(s, 0.9, 5.55, 11.6, 0.9,
         "操作目標：理解無線網路的身分驗證與加密機制，以及家庭 Wi-Fi 與企業 Wi-Fi 的安全性差異。\n"
         "核心概念：Open Wi-Fi、WPA2-Personal、WPA2-Enterprise、802.1X、RADIUS。",
         size=13)
    notes(s, "四題為老師原始題目，照原文呈現，不改編號、不改寫。")

    # 3 six cases
    s = new_slide(prs, "CONTENT")
    title_ph(s, "六個案例，各自自空白畫布重建")
    subhead(s, "每章：新增 → 接線 → 設定 → 關聯 → ping → 存檔（詳見第 10 頁矩陣時間戳）")
    cases = [
        ("Case 1", "Open 成功", "01:03", FRAMES["c1"]),
        ("Case 2", "PSK 正確", "01:31", FRAMES["c2"]),
        ("Case 3", "PSK 錯誤", "02:00", FRAMES["c3"]),
        ("Case 4", "Alice 成功", "02:42", FRAMES["c4"]),
        ("Case 5", "Bob 成功", "03:39", FRAMES["c5"]),
        ("Case 6", "企業錯誤密碼", "04:03", FRAMES["c6"]),
    ]
    for i, (title, desc, ts, img) in enumerate(cases):
        x = 0.62 + (i % 3) * 4.15
        yy = 1.55 + (i // 3) * 2.62
        rect(s, x, yy, 3.9, 2.42)
        s.shapes.add_picture(str(img), Inches(x + 0.07), Inches(yy + 0.07),
                             Inches(3.76), Inches(1.5))
        text(s, x + 0.15, yy + 1.62, 2.0, 0.32, title, size=13, bold=True,
             color=TEAL)
        text(s, x + 2.5, yy + 1.62, 1.25, 0.32, ts, size=12, bold=True,
             align=PP_ALIGN.RIGHT)
        text(s, x + 0.15, yy + 1.96, 3.6, 0.3, desc, size=11, color=MUTED)
    notes(s, "六案例皆獨立乾淨 .pkt，時間戳供矩陣回溯。")

    def case_slide(title, sub, img, cap, bullets, stats, note):
        sl = new_slide(prs, "CONTENT")
        title_ph(sl, title)
        subhead(sl, sub)
        pic_card(sl, 0.55, 1.45, 6.24, 4.71, img, cap)
        rect(sl, 7.0, 1.45, 5.7, 4.71)
        text(sl, 7.3, 1.7, 5.15, 4.3, bullets, size=13)
        for i, (big, lab, col) in enumerate(stats):
            stat_card(sl, 0.62 + i * 4.15, 6.3, 3.82, big, lab, color=col)
        notes(sl, note)
        return sl

    case_slide(
        "Case 1｜Open Wi-Fi", "沒有驗證，也沒有加密",
        FRAMES["c1"], "Case 1：OpenAP、筆電與伺服器（錄影幀）",
        "• 驗證：無 — 連線不需要密碼或帳號\n"
        "• 加密：無 — 封包內容可被旁聽\n"
        "• 適用：咖啡店、公開熱點（僅求方便）\n"
        "• 風險：冒名連線、竊聽、無法區分身分\n"
        "• 對應題目：Open Wi-Fi 與 WPA2-Personal 有什麼不同？",
        [("192.168.20.x", "DHCP 取得位址", TEAL),
         ("4 Reply", "ping 四次皆回覆", TEAL),
         ("01:00", "成片起始時間戳", INK)],
        "Case 1 結論：Open 無驗證無加密。")

    case_slide(
        "Case 2｜WPA2-Personal（正確密碼）", "共用密碼，一起加密",
        FRAMES["c2"], "Case 2：HomeRouter 設定（錄影幀）",
        "• 驗證：全區共用同一組 PSK 密碼\n"
        "• 加密：AES-128；密碼正確才建立金鑰並加密\n"
        "• 優點：設定簡單，家庭足夠使用\n"
        "• 缺點：密碼外洩＝全網失守；無法區分使用者\n"
        "• 對應題目：Open 與 Personal 的差異（後半）",
        [("192.168.10.x", "DHCP 取得位址", TEAL),
         ("4 Reply", "ping 0% loss", TEAL),
         ("01:25", "成片起始時間戳", INK)],
        "Case 2 結論：正確密碼通過驗證後派生金鑰並以 AES 加密。")

    case_slide(
        "Case 3｜WPA2-Personal（錯誤密碼）", "密碼錯，就在驗證階段失敗",
        FRAMES["c3"], "Case 3：錯誤密碼場景（錄影幀）",
        "• 驗證：PSK 錯誤 — 四次握手失敗\n"
        "• 結果：No association、169.254.x.x 連結本地位址\n"
        "• ping：四次全逾時（100% loss）\n"
        "• 對照 Case 2：同一欄位，差一個值結果完全相反\n"
        "• 結論：Personal 密碼同時負責驗證與金鑰建立",
        [("169.254.x.x", "APIPA，無有效租約", RED),
         ("100% loss", "ping 四次逾時", RED),
         ("01:50", "成片起始時間戳", INK)],
        "Case 3 結論：密碼錯在驗證階段即失敗，後續無金鑰無加密。")

    # 7 enterprise alice/bob (two cards + linkinfo)
    s = new_slide(prs, "CONTENT")
    title_ph(s, "Case 4–5｜WPA2-Enterprise：每人帳號，集中驗證")
    subhead(s, "802.1X — 筆電 → WLC（NAS）→ RADIUS 核對（Accept 才派生金鑰）")
    pic_card(s, 0.55, 1.45, 6.24, 4.71, FRAMES["ent"],
             "Case 4：alice Link Info（192.168.30.10）")
    rect(s, 7.0, 1.45, 2.85, 4.71)
    text(s, 7.25, 1.65, 2.4, 4.3,
         "Case 4｜alice\n"
         "• WLC 2504＋LAP 3702i＋3560＋RADIUS\n"
         "• alice 經 802.1X 成功\n"
         "• 192.168.30.10、ping 4 Reply\n"
         "• 成片 02:27", size=13)
    rect(s, 10.05, 1.45, 2.68, 4.71)
    text(s, 10.3, 1.65, 2.2, 4.3,
         "Case 5｜bob\n"
         "• 伺服器同時存在 alice 與 bob\n"
         "• bob 獨立帳密成功連線\n"
         "• 可單獨撤銷該帳號\n"
         "• 成片 03:11", size=13)
    stat_card(s, 0.62, 6.3, 3.82, "172.31.1.254:1812", "RADIUS 集中 AAA", TEAL)
    stat_card(s, 4.76, 6.3, 3.82, "192.168.30.10", "alice 取得位址", TEAL)
    stat_card(s, 8.9, 6.3, 3.82, "2 帳號並存", "伺服器可分別管理", INK)
    notes(s, "Case 4-5：獨立帳號；shared secret 與使用者密碼分開。")

    s = new_slide(prs, "CONTENT")
    title_ph(s, "Case 6｜Enterprise 錯誤密碼：Reject 即拒絕")
    subhead(s, "RADIUS 回 Reject → 無關聯、無位址、ping 全逾時")
    pic_card(s, 0.55, 1.45, 6.24, 4.71, FRAMES["c6"],
             "Case 6：錯誤密碼場景（錄影幀）")
    rect(s, 7.0, 1.45, 5.7, 4.71)
    text(s, 7.3, 1.7, 5.15, 4.3,
         "• 同 Case 4 堆疊，筆電輸入錯誤密碼\n"
         "• 結果：RADIUS 驗證未過、No association\n"
         "• ipconfig /renew：DHCP request failed\n"
         "• ping：四次全逾時\n"
         "• Simulation Access-Reject 未拍到，以畫面證據為準", size=13)
    stat_card(s, 0.62, 6.3, 3.82, "No association", "無法關聯", RED)
    stat_card(s, 4.76, 6.3, 3.82, "100% loss", "ping 全逾時", RED)
    stat_card(s, 8.9, 6.3, 3.82, "03:35", "成片起始時間戳", INK)
    notes(s, "Case 6：驗證不過不放行，也不會派生金鑰。")

    # 9 auth->key->enc with animation frame B (not film playback of slides)
    s = new_slide(prs, "CONTENT")
    title_ph(s, "身分驗證與流量加密的關係")
    subhead(s, "先驗證 → 再產金鑰 → 才加密（題目四）")
    pic_card(s, 0.55, 1.45, 6.24, 4.71, FRAMES["b1"],
             "動畫橋段 A：三種模式比較（原始動畫幀）")
    steps = [("1", "驗證身分"), ("2", "派生金鑰"), ("3", "加密傳輸")]
    x = 7.05
    for num, lab in steps:
        rect(s, x, 1.6, 1.8, 1.45)
        text(s, x + 0.1, 1.75, 1.6, 0.6, num, size=30, bold=True, color=TEAL,
             align=PP_ALIGN.CENTER)
        text(s, x + 0.1, 2.45, 1.6, 0.35, lab, size=13, bold=True,
             align=PP_ALIGN.CENTER)
        x += 1.95
    rect(s, 7.05, 3.3, 5.68, 2.85)
    text(s, 7.3, 3.5, 5.2, 2.5,
         "• 沒有驗證 → 沒有金鑰 → 流量明文（Case 1）\n"
         "• 共用密碼驗證 → 能加密，但無法區分身分（Case 2、3）\n"
         "• 每人帳號驗證 → 金鑰來源綁定個人（Case 4、5）\n"
         "• 驗證失敗 → 無金鑰、無加密（Case 6）", size=13)
    notes(s, "題目四：驗證成功才派生金鑰，加密隨之而來。")

    # 10 matrix
    s = new_slide(prs, "CONTENT")
    title_ph(s, "六案驗證矩陣")
    subhead(s, "成功看關聯＋IP＋ping；失敗看拒絕＋逾時（時間戳為成片起始）")
    rows = [
        ("Case 1", "Open 成功", "OPEN-WIFI-1151 無密碼（01:00）",
         "✓ 已關聯、ping Successful", "case1-open.pkt"),
        ("Case 2", "PSK 正確", "HOME-WIFI-1151 + 正確密碼（01:23）",
         "✓ DHCP、ping 4 Reply", "case2-psk-correct.pkt"),
        ("Case 3", "PSK 錯誤", "HOME-WIFI-1151 + 錯誤密碼（01:49）",
         "✗ No association", "case3-psk-wrong.pkt"),
        ("Case 4", "Alice", "ENT-WIFI-1151 + alice（02:28）",
         "✓ 192.168.30.10、ping 4 Reply", "case4-enterprise-alice.pkt"),
        ("Case 5", "Bob", "ENT-WIFI-1151 + bob（03:15）",
         "✓ VLAN30、ping 4 Reply", "case5-enterprise-bob.pkt"),
        ("Case 6", "企業錯誤密碼", "ENT-WIFI-1151 + 錯密碼（03:43）",
         "✗ No association、ping 全逾時", "case6-enterprise-wrong.pkt"),
    ]
    y = 1.55
    for case, name, cfg, result, evid in rows:
        rect(s, 0.62, y, 12.1, 0.62)
        text(s, 0.85, y + 0.15, 1.2, 0.35, case, size=13, bold=True, color=TEAL)
        text(s, 2.1, y + 0.15, 1.9, 0.35, name, size=13, bold=True)
        text(s, 4.15, y + 0.15, 3.4, 0.35, cfg, size=12)
        text(s, 7.7, y + 0.15, 2.9, 0.35, result, size=12,
             color=RED if result.startswith("✗") else TEAL)
        text(s, 10.75, y + 0.15, 1.85, 0.35, evid, size=11, color=MUTED,
             align=PP_ALIGN.RIGHT)
        y += 0.74
    text(s, 0.62, y + 0.1, 12.1, 0.4,
         "說明：六案皆以獨立乾淨 .pkt＋全螢幕錄影實測；WLC pool/LAP 欄位離線修復見各結論文件。",
         size=11, color=MUTED)
    notes(s, "矩陣每一列可回溯到對應乾淨 .pkt 與成片時間戳。")

    # 11 closing dark WLC config
    s = new_slide(prs, "DARK")
    title_ph(s, "真正的控制器堆疊，不是降級方案", color=DARKTXT)
    text(s, 0.78, 1.06, 11.8, 0.35, "WLC 完整組態說明（Packet Tracer 9.0.1）",
         size=13, color=DARKMUT)
    pic_card(s, 0.62, 1.55, 6.1, 3.9, FRAMES["wlc"],
             "WLC Interfaces：management 192.168.100.2、vlan30 192.168.30.2")
    rect(s, 6.95, 1.55, 5.75, 3.9)
    text(s, 7.2, 1.75, 5.3, 3.5,
         "• WLC 2504＋LAP 3702i＋3560＋RADIUS 鏡頭前完整建置\n"
         "• RADIUS 172.31.1.254:1812；client = WLC 192.168.100.2\n"
         "• Trunk native VLAN100、allowed 30,100；VLAN30 動態介面\n"
         "• 實務租約由 Switch VLAN30 pool 提供（D-ENT-1 A）\n"
         "• pool/LAP 欄位：PT GUI 失敗後離線修復（已揭露）", size=12)
    rect(s, 0.62, 5.65, 12.1, 1.15)
    text(s, 0.85, 5.82, 11.7, 0.85,
         "結論：驗證是加密的門票 — 沒有驗證就沒有金鑰，加密也就無從談起。\n"
         "謝謝收看・歡迎討論", size=15, bold=True, color=TEAL,
         align=PP_ALIGN.CENTER)
    notes(s, "WLC 完整組態與上述限制；驗收結論見 verification-report.md。")

    prs.save(str(OUT))
    print(f"saved {OUT} slides={len(prs.slides._sldIdLst)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
