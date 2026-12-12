import pandas as pd
import jieba
import networkx as nx
from itertools import combinations
from collections import Counter
import time

DANMAKU_FILE = "danmaku_album_7467061064159901.csv"

print("正在启动低内存模式读取数据...")

chunks = pd.read_csv(DANMAKU_FILE, chunksize=10000)

stop_words = set(
    ['的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一个', '上', '也', '很', '到', '说', '要', '去',
     '你', '会', '着', '这', '那', '啊', '吧', '呀', '什么', '怎么', '没有', '看', '好'])
co_occurrence = Counter()

print("🚀 开始全量分词并构建共现网络（低内存模式）...")
start_time = time.time()
processed_count = 0

for chunk in chunks:
    texts = chunk['content'].dropna().astype(str).tolist()

    for text in texts:
        words = [w for w in jieba.cut(text) if len(w) > 1 and w not in stop_words]
        if len(words) >= 2:
            for w1, w2 in combinations(set(words), 2):
                pair = tuple(sorted([w1, w2]))
                co_occurrence[pair] += 1

    processed_count += len(texts)
    print(f"已处理 {processed_count} 条弹幕...")

print(f"✅ 运算完毕！共耗时 {time.time() - start_time:.1f} 秒。\n")

top_edges = co_occurrence.most_common(300)
edge_data = [{"Source": w1, "Target": w2, "Weight": weight} for (w1, w2), weight in top_edges]
df_edges = pd.DataFrame(edge_data)
df_edges.to_csv("networkx_gephi_edges_10w.csv", index=False, encoding="utf-8-sig")

print("🎉 成功！10万条弹幕的共现网络已构建。")
print("👉 共现最紧密的前 10 对词语如下：")
for (w1, w2), weight in top_edges[:10]:
    print(f"  [{w1}] 与 [{w2}] 共现 {weight} 次")