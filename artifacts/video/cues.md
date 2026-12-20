# MP4 Cue 對照（Revision 2，Q&A 結構）

| 段 | 口播時間（約） | 畫面 | 口播主旨 |
|---|---|---|---|
| S0 | 0:00–0:25 | 片頭資訊靜圖（學校/學期/課程/系所/教師/學生/TTS/AI 工具） | 自我介紹與原始題目 |
| S1 | 0:25–0:58 | 題目介紹靜圖 | 核心概念、操作目標、建議實驗、必答四題 |
| S2 | 0:58–1:19 | 統整資訊頁（Q1–Q4 依序亮起） | 全部待講內容總覽 |
| S3 | 1:19–1:40 | 動畫片段 A | Q1：Open WiFi vs WPA2-Personal |
| S4 | 1:40–1:56 | case1 PDU 截圖 → case2 Link Info | Q1 實測：Open 成功、PSK 正確 |
| S5 | 1:56–2:07 | case2 真實錄影 ping 片段 | 正確密碼 ping：4 Reply、0% loss |
| S6 | 2:07–2:21 | case3 真實錄影 ping 片段 | 錯誤密碼 ping：4 逾時、100% loss |
| S7 | 2:21–2:41 | 動畫片段 B | Q2：Personal 與 Enterprise 差異 |
| S8 | 2:41–3:12 | case4 Link Info → case6 無關聯截圖 | Q3：RADIUS AAA 與 Accept/Reject、alice/bob/錯密碼 |
| S9 | 3:12–3:33 | 動畫片段 A | Q4：驗證→金鑰→加密關係 |
| S10 | 3:33–4:00 | 統整頁完成態（全亮＋勾選） | 逐項回顧四題答案與結語 |

組裝：靜圖定格段 + 真實錄影 ping 片段（case2/case3）以 ffmpeg fade
轉場拼接，段落間 0.6 秒延遲；統整頁亮起以 drawbox 時間軸與配音同步。
CosyVoice3（Fun-CosyVoice3-0.5B，GPU fp32）使用者本人聲音克隆
（inference_zero_shot，範例 = 使用者重錄第三段原始音軌僅轉 24kHz
單聲道 voiceclone2/prompt-part3-original.wav，不剪輯不清除；
instruct2 實聽油腔滑調且音色過高，使用者驗證後否決）。後製僅原版
停頓分級塑形（shape_one）＋兩遍 loudnorm；先前氣聲窗清除＋短語
分段塑形經使用者實聽造成斷斷續續卡頓，已撤回（見 skill 筆記）。
SRT 燒錄＋外掛 .srt 雙產出，字幕 Noto Sans CJK TC，ASR token 對齊；
統整頁亮起依 S2 新配音 cues 動態計算（speak-then-advance）。
總長 239.7 秒，56 cues，1920x1080 H.264/AAC。

讀音與停頓修正（TTS 輸入稿 script-tts.txt，與字幕顯示稿 script.txt 分開）：
金鑰以同音「金要」合成（正確讀音 jīn yào）、位元以「比特」合成、WPA2 寫作 WPA two、
802.1X 與版本號全數字拼出、Access-Accept/Reject 以空格寫連字；停頓分級塑形
（句界保留 0.3–0.42 秒、詞組界約 0.16 秒），兩遍 loudnorm 校正至約 -16 LUFS。
句界音高跳變不做 pitch-shift鉗制（先前實聽有雙聲/混響假影），保留原始合成音檔。
