# -*- coding: utf-8 -*-
"""
03_关键词网络.py ｜ 第 3 步：生成 Gephi「人物—关键词二分网」的两张表
------------------------------------------------------------
输入：建图输出/中间结果_台词场景.csv（由 01 生成）
      剧情关键词词频.csv（关键词及其出现句数，取前 TOPK 个当节点）
输出：建图输出/剧情关键词网络_nodes.csv
      建图输出/剧情关键词网络_edges.csv

建图规则：同一场景里既提到某个人物、又出现某个关键词 → 连边，
          权重 = 共现场景数，只保留 ≥2 个场景的边（滤掉一次性噪声）。
两类节点靠「节点类别」列区分，Gephi 里按这列分色即可。
"""

import os

import pandas as pd
import networkx as nx
import jieba.posseg as pseg          # 关键词要逐句分词后再匹配

from 配置 import BASE, OUT, MIN_MENTION, TOPK, KW_MIN_SCENE

# ---------- 1. 读中间结果，还原「涉及人物」列表 ----------
df = pd.read_csv(os.path.join(OUT, "中间结果_台词场景.csv"), encoding="utf-8-sig")
df["涉及人物"] = df["涉及人物"].fillna("").apply(
    lambda s: [x for x in str(s).split("、") if x])

# 人物节点沿用图 1 的入网门槛，保证两张图的人物口径一致
mention = {}
for names in df["涉及人物"]:
    for n in names:
        mention[n] = mention.get(n, 0) + 1
nodes_char = [n for n in mention if mention[n] >= MIN_MENTION]

# ---------- 2. 关键词节点（按出现句数取前 60） ----------
kw_df = pd.read_csv(os.path.join(BASE, "剧情关键词词频.csv"), encoding="utf-8-sig")
kw_cnt = dict(zip(kw_df["关键词"].head(TOPK), kw_df["出现句数"].head(TOPK)))
keywords = list(kw_cnt)
KWSET = set(keywords)

BG = nx.Graph()
for w in keywords:
    BG.add_node(w, 节点类别="关键词", 出现句数=kw_cnt[w])
for n in nodes_char:
    BG.add_node(n, 节点类别="人物", 提及次数=mention[n])

# ---------- 3. 建边：场景内「人物 × 关键词」共现 ----------
edge_w = {}
for sc, g in df.groupby("场景"):
    names = {n for x in g["涉及人物"] for n in x if n in nodes_char}
    if not names:
        continue
    kws = {w for t in g["台词"] for w, _f in pseg.cut(t) if w in KWSET}
    for n in names:
        for w in kws:
            edge_w[(n, w)] = edge_w.get((n, w), 0) + 1

edge_w = {k: v for k, v in edge_w.items() if v >= KW_MIN_SCENE}
for (n, w), c in edge_w.items():
    BG.add_edge(n, w, Weight=c)
print(f"关键词网络：{BG.number_of_nodes()} 节点 / {BG.number_of_edges()} 边")

# ---------- 4. 导出节点表（两类混排，多一列「节点类别」） ----------
rows = []
for n, d in BG.nodes(data=True):
    rows.append({
        "Id": n, "Label": n,
        "节点类别": d["节点类别"], "类型": d["节点类别"],
        "出现句数": d.get("出现句数", 0),
        "提及次数": d.get("提及次数", 0),
        "度": BG.degree(n),          # 二分图里的度 = 连了几个对面类别的节点
    })
pd.DataFrame(rows).to_csv(os.path.join(OUT, "剧情关键词网络_nodes.csv"),
                          index=False, encoding="utf-8-sig")

# ---------- 5. 导出边表 ----------
rows = [{"Source": u, "Target": v, "Weight": d["Weight"], "Type": "Undirected"}
        for u, v, d in BG.edges(data=True)]
pd.DataFrame(rows).sort_values("Weight", ascending=False).to_csv(
    os.path.join(OUT, "剧情关键词网络_edges.csv"), index=False, encoding="utf-8-sig")

print("已输出：剧情关键词网络_nodes.csv / 剧情关键词网络_edges.csv")