# -*- coding: utf-8 -*-
"""
02_人物网络.py ｜ 第 2 步：生成 Gephi「人物关系图」的两张表
------------------------------------------------------------
输入：建图输出/中间结果_台词场景.csv（由 01 生成）
      人物情感汇总.csv（上游情感标注结果，用于节点属性「平均情感」）
输出：建图输出/人物网络_nodes.csv
      建图输出/人物网络_edges.csv

建图规则：同一场景内同时被提到的两个人 → 连边，权重 = 共同出现的场景数。
"""

import os
import itertools
from collections import Counter

import pandas as pd
import networkx as nx

from 配置 import BASE, OUT, MIN_MENTION

# ---------- 1. 读中间结果 ----------
df = pd.read_csv(os.path.join(OUT, "中间结果_台词场景.csv"), encoding="utf-8-sig")
df["涉及人物"] = df["涉及人物"].fillna("").apply(
    lambda s: [x for x in str(s).split("、") if x])

# ---------- 2. 人物提及次数，卡门槛入网 ----------
mention = Counter(n for names in df["涉及人物"] for n in names)
nodes_char = [n for n in mention if mention[n] >= MIN_MENTION]
print(f"被提及 {len(mention)} 人，入网 {len(nodes_char)} 人")

# ---------- 3. 建节点：提及次数 + 平均情感 ----------
sent = pd.read_csv(os.path.join(BASE, "人物情感汇总.csv"), encoding="utf-8-sig")
sent_map = dict(zip(sent["人物"], sent["平均情感"]))

G = nx.Graph()
for n in nodes_char:
    G.add_node(n, 提及次数=mention[n], 平均情感=float(sent_map.get(n, 0.5)))

# ---------- 4. 建边：同场景共现，两两组合避免重复 ----------
pair_w = {}
for sc, g in df.groupby("场景"):
    names = set()
    for x in g["涉及人物"]:
        names.update(x)
    for a, b in itertools.combinations(sorted(names), 2):
        pair_w[(a, b)] = pair_w.get((a, b), 0) + 1

for (a, b), w in pair_w.items():
    if a in nodes_char and b in nodes_char:
        G.add_edge(a, b, Weight=w)

# ---------- 5. 算 5 个指标（对应 Gephi「统计」面板） ----------
deg = dict(G.degree())                                    # 度
wdeg = dict(G.degree(weight="Weight"))                    # 加权度
btw = nx.betweenness_centrality(G, normalized=True)       # 介数中心性
try:
    eig = nx.eigenvector_centrality_numpy(G, weight="Weight")
except Exception:
    eig = nx.eigenvector_centrality(G, max_iter=1000, weight="Weight")
comms = list(nx.community.greedy_modularity_communities(G, weight="Weight"))
mod = nx.community.modularity(G, comms, weight="Weight")
comm_of = {n: i for i, c in enumerate(comms) for n in c}
print(f"人物网络：{G.number_of_nodes()} 节点 / {G.number_of_edges()} 边 | 模块度 {mod:.3f} | {len(comms)} 个社群")

# ---------- 6. 导出节点表（Gephi 认 Id / Label） ----------
rows = []
for n in G.nodes():
    rows.append({
        "Id": n, "Label": n, "类型": "人物",
        "提及次数": G.nodes[n]["提及次数"],
        "平均情感": G.nodes[n]["平均情感"],
        "度": deg[n],
        "加权度": wdeg.get(n, 0),
        "介数中心性": round(btw.get(n, 0), 4),
        "特征向量中心性": round(eig.get(n, 0), 4),
        "所属模块": comm_of.get(n, -1),
    })
pd.DataFrame(rows).sort_values("加权度", ascending=False).to_csv(
    os.path.join(OUT, "人物网络_nodes.csv"), index=False, encoding="utf-8-sig")

# ---------- 7. 导出边表（Gephi 认 Source / Target / Weight / Type） ----------
rows = [{"Source": a, "Target": b, "Weight": d["Weight"], "Type": "Undirected"}
        for a, b, d in G.edges(data=True)]
pd.DataFrame(rows).sort_values("Weight", ascending=False).to_csv(
    os.path.join(OUT, "人物网络_edges.csv"), index=False, encoding="utf-8-sig")

print("已输出：人物网络_nodes.csv / 人物网络_edges.csv")