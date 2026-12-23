# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
import sys, json, pathlib, re, statistics
from wifi_security.paths import ARTIFACTS, VIDEO_DIR
from wifi_security.video import align_srt as A


def _require(path: pathlib.Path, hint: str) -> None:
    if not path.is_file():
        raise SystemExit(f"找不到檔案：{path}\n{hint}")


_require(VIDEO_DIR / "timestamps.json",
         "請先執行 build_film 產生時間戳，或確認已同步 artifacts 資料層。")
_require(ARTIFACTS / "wifi-security.srt",
         "請先執行 build_film 產生外掛字幕，或確認已同步 artifacts 資料層。")
tl=json.loads((VIDEO_DIR / "timestamps.json").read_text())
txt=(ARTIFACTS / "wifi-security.srt").read_text(encoding="utf-8-sig")
cues=[]
for b in txt.strip().split("\n\n"):
    lines=b.splitlines()
    if len(lines)<2: continue
    m=re.match(r"(\d\d:\d\d:\d\d,\d+)\s-->\s(\d\d:\d\d:\d\d,\d+)",lines[1])
    if not m: continue
    cues.append((A.parse_ts(m.group(1)),A.parse_ts(m.group(2))," ".join(lines[2:])))
def seg_of(t):
    for name in reversed(list(tl.keys())):
        if tl[name]["start"]-0.6<=t<tl[name]["end"]: return name
    return list(tl.keys())[-1]
def local_best(pat, txt):
    n,m=len(pat),len(txt)
    if n==0 or m==0: return None
    D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): D[i][0]=i
    for i in range(1,n+1):
        for j in range(1,m+1):
            cost=0 if pat[i-1]==txt[j-1] else 1
            D[i][j]=min(D[i-1][j-1]+cost, D[i-1][j]+1, D[i][j-1]+1)
    bestj=min(range(m+1), key=lambda j: D[n][j])
    i,j=n,bestj
    while i>0:
        if j>0 and D[i][j]==D[i-1][j-1]+(0 if pat[i-1]==txt[j-1] else 1): i-=1; j-=1
        elif D[i][j]==D[i-1][j]+1: i-=1
        else: j-=1
    return j,bestj,D[n][bestj]
alldiffs=[]
for name,wav in A.SEG_WAV.items():
    sc=[c for c in cues if seg_of(c[0])==name]
    if not sc: continue
    asr,at=A.asr_chars(VIDEO_DIR / "narration" / wav)
    cursor=0; segdiffs=[]
    for st,en,tx in sc:
        pat=A.norm_chars(tx)
        rel_end=en-tl[name]["start"]+3
        window=[(ch,t) for ch,t in zip(asr[cursor:],at[cursor:]) if t<=rel_end]
        r=local_best(pat,[ch for ch,_ in window])
        if r is None: continue
        j,j2,dist=r
        spoken=tl[name]["start"]+window[j][1]
        d=st+0.15-spoken
        segdiffs.append(d); alldiffs.append((abs(d),round(d,2),name,round(st,2),tx[:26]))
        cursor=cursor+j2
    if segdiffs:
        print(f"{name}: n={len(segdiffs)} min={min(segdiffs):+.2f} max={max(segdiffs):+.2f} mean={statistics.mean(segdiffs):+.2f}")
alldiffs.sort(reverse=True)
print("worst sequential diffs:")
for w in alldiffs[:10]: print(w)
ds=[w[1] for w in alldiffs]
print(f"ALL n={len(ds)} mean={statistics.mean(ds):+.2f} maxabs={max(abs(x) for x in ds):.2f} over1s={sum(1 for x in ds if abs(x)>1.0)} over0.6s={sum(1 for x in ds if abs(x)>0.6)}")
