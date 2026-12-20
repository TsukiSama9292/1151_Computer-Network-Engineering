#!/usr/bin/env python3
"""Ticket 12: sync the 11-slide deck to the clean-rebuild deliverables.

Keeps the 11-page structure. Updates:
- slide 3: six clean .pkt files (no single mother topology)
- slide 6: real WLC/LAP Enterprise evidence (linkinfo screenshot)
- slide 7: RADIUS port 1812 (canonical), client 192.168.100.2
- slide 9: six-case matrix with clean-chapter timestamps + .pkt names
- slide 11: full WLC 2504 stack description (no downgrade claim)
- topology image (slide 1/4/10) replaced with clean topology crop
Run with cosy-venv python (has python-pptx): ~/tts-work/cosy-venv/bin/python
"""
from __future__ import annotations

import pathlib

from pptx import Presentation
from pptx.util import Inches

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PPTX = ROOT / "artifacts" / "wifi-security-1151.pptx"
TOPO = pathlib.Path("/tmp/opencode/slide-topology.png")
ENT_IMG = pathlib.Path("/tmp/opencode/slide-ent-linkinfo.png")
WLC_IMG = pathlib.Path("/tmp/opencode/slide-wlc-iface.png")

REPLACEMENTS: dict[str, list[tuple[str, str]]] = {
    "母檔：單一 .pkt 三區拓撲（HOME / OPEN / ENT）＋ 每案例獨立 .pkt/.sh/錄影":
        "六份乾淨 .pkt：每案例自空白畫布獨立建置（case1-open / case2-psk-correct / case3-psk-wrong / case4-enterprise-alice / case5-enterprise-bob / case6-enterprise-wrong）＋ 各章全螢幕錄影",
    "案例 4：Alice 經 Guest WPA2-Enterprise 連線（Link Info）。":
        "案例 4–6：WLC 2504＋LAP 3702i＋3560＋RADIUS 完整堆疊（Link Info 顯示 ENT-WIFI-1151、WPA2-Enterprise、192.168.30.10）。",
    "本 lab RADIUS：192.168.0.20、Port 1645（NAS 預設埠，lab demo 值）。":
        "本 lab RADIUS：172.31.1.254、Port 1812，ACS client = WLC 192.168.100.2，shared secret 與使用者密碼分開設定。",
    "案例 2：正確密碼 DHCP 取得 IP 並 ping 通伺服器。":
        "案例 2：正確密碼 DHCP 192.168.10.100–110，ping 成功四次 Reply（成片 01:22–01:46）。",
    "案例 1：OpenLaptop 已關聯 OpenAP，ping OpenServer 為 Successful（第 4 列）。":
        "案例 1：OpenLaptop 關聯 OPEN-WIFI-1151，DHCP 192.168.20.100–110，ping Successful（成片 00:59–01:22）。",
}


def replace_text(slide, old: str, new: str) -> bool:
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        for para in shape.text_frame.paragraphs:
            for run in para.runs:
                if old in run.text:
                    run.text = run.text.replace(old, new)
                    return True
    return False


def replace_picture(slide, image_path: pathlib.Path) -> bool:
    pics = [s for s in slide.shapes if s.shape_type == 13]
    if not pics:
        return False
    pic = pics[0]
    left, top, width, height = pic.left, pic.top, pic.width, pic.height
    sp = pic._element
    sp.getparent().remove(sp)
    slide.shapes.add_picture(str(image_path), left, top, width, height)
    return True


def set_cell(slide, old: str, new: str) -> bool:
    """Slide 9's matrix is individual text boxes, not a table: match
    whole-shape text and replace preserving the first run's style."""
    for shape in slide.shapes:
        if not shape.has_text_frame or old not in shape.text:
            continue
        paras = shape.text_frame.paragraphs
        if paras and paras[0].runs:
            paras[0].runs[0].text = shape.text.replace(old, new)
            for run in paras[0].runs[1:]:
                run.text = ""
            for para in paras[1:]:
                for run in para.runs:
                    run.text = ""
        else:
            shape.text = shape.text.replace(old, new)
        return True
    return False


def main() -> int:
    prs = Presentation(str(PPTX))
    assert len(prs.slides._sldIdLst) == 11, len(prs.slides._sldIdLst)
    slides = list(prs.slides)
    for old, new in REPLACEMENTS.items():
        hit = any(replace_text(s, old, new) or set_cell(s, old, new)
                  for s in slides)
        print(f"{'OK ' if hit else 'MISS'} {old[:40]}")
    slide9 = slides[8]
    matrix = {
        "OPEN-WIFI-1151 無密碼": "OPEN-WIFI-1151 無密碼（00:59）",
        "HOME-WIFI-1151 + 正確密碼": "HOME-WIFI-1151 + 正確密碼（01:22）",
        "DHCP 192.168.0.103，ping Successful": "DHCP 192.168.10.100–110，ping 4 Reply（01:22）",
        "case2 截圖": "case2-psk-correct.pkt",
        "HOME-WIFI-1151 + 錯誤密碼": "HOME-WIFI-1151 + 錯誤密碼（01:46）",
        "ENT-WIFI-1151 + alice": "ENT-WIFI-1151 + alice（02:22）",
        "DHCP 192.168.0.100，ping Successful": "DHCP 192.168.30.10，ping 4 Reply（02:22）",
        "case4 截圖＋錄影": "case4-enterprise-alice.pkt",
        "ENT-WIFI-1151 + bob": "ENT-WIFI-1151 + bob（03:07）",
        "DHCP 192.168.0.101，ping Successful": "DHCP 192.168.30.x，ping 4 Reply（03:07）",
        "case5 截圖＋錄影": "case5-enterprise-bob.pkt",
        "ENT-WIFI-1151 + 錯密碼": "ENT-WIFI-1151 + 錯密碼（03:31）",
        "✗ No association（RADIUS Access-Reject）": "✗ No association，ping 全逾時（03:31；Access-Reject 幀未拍，見結論）",
        "case6 截圖＋Sim Reject": "case6-enterprise-wrong.pkt",
        "case1 截圖": "case1-open.pkt",
        "case3 截圖": "case3-psk-wrong.pkt",
        "說明：六案皆已在 PT 9.0.1 實測完成（含原始碼/介面設定修正，見第 9 頁）；案例 6 錯誤密碼證據為拒絕當下截圖。":
            "說明：六案皆以獨立乾淨 .pkt＋全螢幕錄影在 PT 9.0.1 實測（成片時間戳如上）；WLC pool/LAP 欄位離線修復見各結論文件。",
    }
    for old, new in matrix.items():
        print(("OK " if set_cell(slide9, old, new) else "MISS ") + old[:40])
    s11 = slides[10]
    slide11 = {
        "工具限制與降級說明": "WLC 完整組態說明",
        "Packet Tracer 9.0.1（未降級）": "Packet Tracer 9.0.1（完整 Enterprise，未降級）",
        "WLC 2504 網頁 GUI 無法自動化 → 降級為 HomeRouter Guest WPA2-Enterprise + Server-PT RADIUS（概念不變）":
            "WLC 2504＋LAP 3702i＋Catalyst 3560＋Server-PT RADIUS 完整建置（鏡頭前 GUI，LAP 註冊、VLAN30 動態介面）",
        "RADIUS Port 須與 NAS 預設 1645 一致（1812 會被拒並回 ICMP Port Unreachable）":
            "RADIUS Port 1812；ACS client = WLC 192.168.100.2，shared secret 與使用者密碼分開（1645 為舊降級寫法，已不採用）",
        "Guest Profile 須在 GUI 勾選啟用並 Save；OpenAP Coverage 140m→300m 才連得上":
            "WLC 介面 port 1 trunk（native VLAN100、allowed 30,100）、WLAN FlexConnect Local Switching；Fa0/3 trunk 承載 VLAN30 tag",
        "用戶端 Link Info 將 AP-PT 顯示為 Default（以 AP client 數＋PDU Successful 驗證）":
            "實務 VLAN30 租約由 Switch ip dhcp pool VLAN30 提供（D-ENT-1 A）；WLC internal pool 另以離線修復補入存檔（見結論）",
        "錯誤密碼重試洪泛會使 PT 凍結，案例 6 證據於凍結前截取；密碼皆 lab demo":
            "錯誤密碼重試可能凍結 GUI：案例 6 先拍 Realtime 證據並存檔再嘗試 Simulation；密碼皆 lab demo",
        "EntRadius AAA：Port 1645、client homegw（192.168.0.1）、alice/bob 帳號。":
            "EntServer AAA：172.31.1.254:1812、client WLC-1151（192.168.100.2）、alice/bob 帳號並存。",
    }
    for old, new in slide11.items():
        print(("OK " if replace_text(s11, old, new) else "MISS ") + old[:40])
    for idx in (0, 3, 9):
        print(f"slide{idx+1} topo:", replace_picture(slides[idx], TOPO))
    print("slide6 ent:", replace_picture(slides[5], ENT_IMG))
    print("slide11 wlc:", replace_picture(slides[10], WLC_IMG))
    prs.save(str(PPTX))
    print(f"saved {PPTX} slides={len(prs.slides._sldIdLst)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
