#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Build two NEW concept diagrams (no legacy screenshots).

- diagram-8021x.png: 802.1X flow Supplicant -> NAS/WLC -> RADIUS with
  Access-Accept / Access-Reject branches.
- diagram-modes.png: Open / WPA2-Personal / WPA2-Enterprise comparison
  plus Authentication -> Key Derivation -> Encryption flow.

Style matches deck v3 (warm grey bg, white cards, teal accent).
Output PNGs are local-only (gitignored *.png); run with system python3
(Pillow available). Usage: python3 build_diagrams.py
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFont

from wifi_security.paths import VIDEO_DIR

OUT_DIR = VIDEO_DIR / "diagrams"
W, H = 1920, 1080
BG = (232, 230, 225)
CARD = (255, 255, 255)
INK = (28, 36, 46)
MUTED = (90, 100, 110)
TEAL = (31, 122, 109)
RED = (176, 58, 46)
GREEN = (47, 143, 107)
LINE = (200, 196, 187)

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
]


def font(size: int, bold: bool = False):
    for c in FONT_CANDIDATES:
        if pathlib.Path(c).exists():
            try:
                return ImageFont.truetype(c, size, index=1 if bold else 0)
            except Exception:
                return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def rr(draw, box, fill=CARD, outline=LINE, width=2, radius=18):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline,
                           width=width)


def text(draw, xy, s, fnt, fill=INK, anchor="la"):
    draw.text(xy, s, font=fnt, fill=fill, anchor=anchor)


def wrap(draw, lines, x, y, fnt, fill=INK, gap=10, lh=None):
    lh = lh or int(fnt.size * 1.45)
    for line in lines:
        text(draw, (x, y), line, fnt, fill=fill)
        y += lh + gap
    return y


def diagram_8021x() -> pathlib.Path:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    text(d, (72, 44), "802.1X 驗證流程", font(54, True))
    text(d, (74, 116), "SUPPLICANT → NAS → RADIUS", font(28, True), TEAL)
    cols = [
        ("筆電", "Supplicant · 請求者", [
            "送出帳號密碼的",
            "EAP Response",
            "等待 AP/WLC 的結果",
            "Accept 後與 AP 做",
            "4-Way Handshake 產生金鑰",
        ]),
        ("AP / WLC", "Authenticator (NAS) · 驗證者", [
            "先擋住：未驗證前不放行上網",
            "把 EAP 封包轉送給 RADIUS",
            "依 Accept / Reject",
            "決定放行或拒絕",
        ]),
        ("RADIUS", "AAA Server · 集中伺服器", [
            "核對帳號密碼",
            "（Authentication）",
            "依策略授權（Authorization）",
            "記錄誰在何時連線（Accounting）",
            "與 NAS 以 Shared Secret 互信",
        ]),
    ]
    x = 72
    for title, role, lines in cols:
        rr(d, (x, 190, x + 558, 700))
        text(d, (x + 279, 225), title, font(40, True), anchor="ma")
        text(d, (x + 279, 278), role, font(24), MUTED, anchor="ma")
        wrap(d, lines, x + 36, 340, font(27))
        x += 586
        if x < 1700:
            text(d, (x - 24, 420), "→", font(48, True), TEAL, anchor="ma")
    # branches
    rr(d, (72, 735, 938, 920), fill=(238, 248, 243), outline=GREEN)
    text(d, (100, 760), "✓ Access-Accept", font(34, True), GREEN)
    wrap(d, ["帳密正確：AP 放行並派生金鑰，",
             "之後流量以 AES-128 加密。"], 100, 815, font(27))
    rr(d, (982, 735, 1848, 920), fill=(250, 238, 236), outline=RED)
    text(d, (1010, 760), "✗ Access-Reject", font(34, True), RED)
    wrap(d, ["帳密錯誤或 secret 不符：AP 拒絕關聯，",
             "無法上網、也沒有金鑰。"], 1010, 815, font(27))
    text(d, (72, 955),
         "所以 RADIUS 的用途是集中管理身分、授權與稽核；AP/WLC 只負責轉送與執行結果。",
         font(28, True), TEAL)
    out = OUT_DIR / "diagram-8021x.png"
    im.save(out)
    return out


def diagram_modes() -> pathlib.Path:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    text(d, (72, 44), "三種 Wi-Fi 安全模式", font(54, True))
    text(d, (74, 116), "OPEN · PERSONAL · ENTERPRISE", font(28, True), TEAL)
    cards = [
        ("Open Wi-Fi", "開放網路", RED, [
            "驗證：無 — 任何人可關聯",
            "加密：無 — 流量明文傳輸",
            "適用：咖啡店、公開熱點",
            "風險：旁聽、冒名、無身分區分",
        ]),
        ("WPA2-Personal", "WPA2-PSK · 家庭常用", (180, 120, 30), [
            "驗證：共用密碼 — 全網同一 PSK",
            "加密：AES-128 — 密碼對了才建立金鑰",
            "適用：家庭、少量裝置",
            "風險：密碼外洩＝全網失守",
        ]),
        ("WPA2-Enterprise", "802.1X + RADIUS", GREEN, [
            "驗證：每人獨立帳號 — 由 RADIUS 核對",
            "加密：AES-128 — Accept 後派生金鑰",
            "適用：學校、企業",
            "可稽核、可撤銷單一帳號",
        ]),
    ]
    x = 72
    for title, en, accent, lines in cards:
        rr(d, (x, 190, x + 558, 620), outline=accent, width=3)
        text(d, (x + 36, 220), title, font(38, True))
        text(d, (x + 36, 272), en, font(24), MUTED)
        wrap(d, lines, x + 36, 330, font(26))
        x += 586
    # flow
    steps = [("身分驗證", "Authentication：你是誰？"),
             ("金鑰派生", "Key Derivation：產生本次金鑰"),
             ("流量加密", "Encryption：之後才加密傳輸")]
    x = 72
    for title, sub in steps:
        rr(d, (x, 665, x + 558, 820), fill=(22, 34, 74), outline=(79, 124, 255))
        text(d, (x + 279, 695), title, font(34, True), (255, 255, 255), anchor="ma")
        text(d, (x + 279, 745), sub, font(24), (159, 180, 255), anchor="ma")
        x += 586
        if x < 1700:
            text(d, (x - 24, 720), "→", font(48, True), TEAL, anchor="ma")
    text(d, (72, 875),
         "關鍵：驗證成功是加密的前提；沒有驗證（Open）就沒有金鑰，也就沒有加密保護。",
         font(30, True), TEAL)
    out = OUT_DIR / "diagram-modes.png"
    im.save(out)
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(diagram_8021x())
    print(diagram_modes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
