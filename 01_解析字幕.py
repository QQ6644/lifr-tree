# -*- coding: utf-8 -*-
"""
01_解析字幕.py ｜ 第 1 步：SRT → 台词表（含场景、涉及人物）
------------------------------------------------------------
输入：SRT_DIR 下的 28 个字幕文件
输出：建图输出/中间结果_台词场景.csv
      列：集号 | start | end | 台词 | 场景 | 涉及人物

这一步只做三件事：合并断行、切场景、标人名。后面的两张网络都读这张表。
"""

import os
import re
import glob
import pandas as pd

from 配置 import SRT_DIR, OUT, SCENE_GAP, tsec, find_names

os.makedirs(OUT, exist_ok=True)


def parse_srt(path):
    """解析一个字幕文件；间隔 ≤0.2 秒的相邻字幕视为同一句被拆行，合并"""
    raw = open(path, encoding="utf-8-sig", errors="ignore").read().replace("\r\n", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        lines = block.strip().split("\n")
        tline, body = None, None
        for i, l in enumerate(lines):
            if "-->" in l:
                tline, body = l, lines[i + 1:]
                break
        if tline is None:
            continue
        text = " ".join(x.strip() for x in body if x.strip())
        text = re.sub(r"<[^>]+>", "", text).strip()      # 去掉 <i> 等样式标签
        if not text:
            continue
        a, b = [x.strip() for x in tline.split("-->")]
        cues.append({"start": tsec(a), "end": tsec(b), "text": text})

    merged = []
    for c in cues:
        if merged and c["start"] - merged[-1]["end"] <= 0.2:
            merged[-1]["text"] += c["text"]              # 同一句的续行
            merged[-1]["end"] = c["end"]                 # 结束时间跟着延长（关键）
        else:
            merged.append(dict(c))
    return merged


# ---------- 1. 读 28 集，按文件名里的 E 编号排序 ----------
files = sorted(glob.glob(os.path.join(SRT_DIR, "*.srt")),
               key=lambda p: int(re.search(r"S01E(\d+)", os.path.basename(p)).group(1)))

rows = []
for i, f in enumerate(files, start=1):                   # E01 → 第 1 集
    for c in parse_srt(f):
        rows.append({"集号": i, "start": c["start"], "end": c["end"], "台词": c["text"]})
df = pd.DataFrame(rows)
print(f"台词 {len(df):,} 句")

# ---------- 2. 切场景：同集内与上一句间隔 > 8 秒即换场景 ----------
scene_ids = []
for ep, g in df.groupby("集号"):
    prev_end, sid = None, 0
    for idx, r in g.iterrows():
        if prev_end is not None and (r["start"] - prev_end) > SCENE_GAP:
            sid += 1
        scene_ids.append((idx, f"{ep}-{sid}"))
        prev_end = r["end"]
df["场景"] = pd.Series(dict(scene_ids))
print(f"场景 {df['场景'].nunique()} 个")

# ---------- 3. 每句标记涉及人物 ----------
df["涉及人物"] = df["台词"].map(find_names)
df["涉及人物"] = df["涉及人物"].apply(lambda x: "、".join(x))

# ---------- 4. 存中间结果 ----------
path = os.path.join(OUT, "中间结果_台词场景.csv")
df.to_csv(path, index=False, encoding="utf-8-sig")
print("已输出：", path)