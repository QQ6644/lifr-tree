# -*- coding: utf-8 -*-
import os
import json
import time
import pandas as pd
from openai import OpenAI
from tqdm import tqdm
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False
import matplotlib.pyplot as plt

# ========== 0. 配置 ==========
API_KEY = "sk-d10b10c45a354cdb9b2b670f201f35da"   # 👈 换成你自己的Key
BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-chat"
BATCH_SIZE = 20
INPUT_FILE = "08_干净候选池_Top5000.csv"
CHECKPOINT = "api_clean5000_checkpoint.jsonl"
OUTPUT_CSV = "10_干净5000条_API结果.csv"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ========== 1. 读取5000条 ==========
print("读取候选池...", flush=True)
df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")
df = df[df["content"].notna()].copy()
df["content"] = df["content"].astype(str).str.strip()
df = df[df["content"] != ""].reset_index(drop=True)
print("待分析条数：", len(df), flush=True)

# ========== 2. 断点续传 ==========
done = {}
if os.path.exists(CHECKPOINT):
    with open(CHECKPOINT, "r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
                done[obj["idx"]] = obj["label"]
            except:
                pass
print("已处理断点：", len(done), flush=True)

# ========== 3. Prompt ==========
SYSTEM_PROMPT = """你是影视社会学分析专家。逐条判断弹幕体现的《生命树》观众“人性挣扎”类型。

必须单选，严格按以下定义：
1. "理想与现实的拉扯"：同时包含【信仰/守护/英雄】和【没钱/没装备/条件苦/无奈】两层意思。例：“缺氧不缺信仰，但没钱寸步难行”。
2. "正义与无力的交织"：同时包含【痛恨盗猎者/坏人】和【心疼巡山队/泪目/无力】两层意思。例：“盗猎者可恶，但巡山队太让人心疼了”。
3. "纯粹信仰赞歌"：只有致敬/英雄/守护/信仰/伟大，没有任何泪目、心疼、穷苦、无奈。
4. "纯粹生存困境"：只有没钱/没装备/子弹少/条件苦/寸步难行，没有任何信仰升华或泪目心疼。
5. "心疼无力"：只有泪目/破防/心酸/哭死/太痛苦/心疼，没有信仰升华也没有生存困境展开。
6. "无关"：刷演员、打卡、玩梗、哲理句、吐槽写报告、纯情绪喊话。

注意：
- “泪目了”“哭死”单独出现 → 心疼无力，不是信仰赞歌。
- “写报告”“打申请” → 无关，不是生存困境。
- 复合标签必须同时满足两层意思才给，否则归入单一标签。
- 死亡哲理句、纯感叹 → 无关。

只返回JSON：{"results":[{"index":0,"label":"标签"},...]}"""

def classify_batch(texts):
    user_content = "\n".join([f"{i}. {t}" for i, t in enumerate(texts)])
    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content}
            ],
            temperature=0.1,
            response_format={"type": "json_object"}
        )
        raw = resp.choices[0].message.content
        parsed = json.loads(raw)
        items = parsed.get("results", [])
        labels = [None] * len(texts)
        for it in items:
            idx = it.get("index")
            if isinstance(idx, int) and 0 <= idx < len(texts):
                labels[idx] = it.get("label", "无关")
        return [l if l else "无关" for l in labels]
    except Exception as e:
        print("批次失败：", e, flush=True)
        return ["无关"] * len(texts)

todo = [i for i in range(len(df)) if i not in done]
print("待处理：", len(todo), flush=True)

for start in tqdm(range(0, len(todo), BATCH_SIZE), desc="API分类5000条"):
    batch_idx = todo[start:start+BATCH_SIZE]
    batch_texts = df.loc[batch_idx, "content"].tolist()
    labels = classify_batch(batch_texts)
    with open(CHECKPOINT, "a", encoding="utf-8") as f:
        for idx, lab in zip(batch_idx, labels):
            f.write(json.dumps({"idx": idx, "label": lab}, ensure_ascii=False) + "\n")
            done[idx] = lab
    time.sleep(0.5)

# ========== 4. 回填 + 导出 ==========
df["挣扎类型"] = [done.get(i, "未分析") for i in range(len(df))]
df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
print("\n✅ 已导出：", OUTPUT_CSV, flush=True)

# ========== 5. 统计与图表 ==========
valid = df[df["挣扎类型"] != "未分析"].copy()
counts = valid["挣扎类型"].value_counts()
print("\n挣扎类型分布：")
print(counts, flush=True)

# 图1：挣扎类型分布
plt.figure(figsize=(10, 6))
plt.barh(counts.index[::-1], counts.values[::-1], color="#DD8452")
plt.title("《生命树》弹幕人性挣扎类型分布（Top5000）", fontsize=15)
plt.xlabel("条数", fontsize=12)
plt.yticks(fontsize=12)
plt.tight_layout()
plt.savefig("图1_挣扎类型分布.png", dpi=200)
plt.close()

# 图2：点赞区间 × 挣扎类型 交叉堆叠图
bins = [-1, 100, 1000, 10000, 1000000]
labels = ["低赞(<=100)", "中赞(101-1000)", "高赞(1001-10000)", "爆赞(10000+)"]
valid["赞区间"] = pd.cut(valid["likeCount"], bins=bins, labels=labels)
cross = pd.crosstab(valid["挣扎类型"], valid["赞区间"])

cross.to_excel("弹幕_挣扎类型与点赞交叉表.xlsx")
cross.plot(kind="barh", stacked=True, figsize=(12, 7), colormap="tab20c")
plt.title("挣扎类型 × 点赞区间 交叉分布", fontsize=15)
plt.xlabel("条数")
plt.tight_layout()
plt.savefig("图2_挣扎与点赞交叉.png", dpi=200)
plt.close()

# 图3：高赞挣扎弹幕 Top20
top20 = valid[valid["挣扎类型"].isin(["理想与现实的拉扯", "正义与无力的交织", "心疼无力", "纯粹生存困境"])].nlargest(20, "likeCount")
plt.figure(figsize=(12, 8))
plt.barh(top20["content"].iloc[::-1], top20["likeCount"].iloc[::-1], color="#55A868")
plt.title("高赞挣扎弹幕 Top20", fontsize=15)
plt.xlabel("点赞数")
plt.tight_layout()
plt.savefig("图3_高赞挣扎Top20.png", dpi=200)
plt.close()

print("✅ 图表已导出：图1_挣扎类型分布.png / 图2_挣扎与点赞交叉.png / 图3_高赞挣扎Top20.png", flush=True)
print("✅ 交叉表已导出：弹幕_挣扎类型与点赞交叉表.xlsx", flush=True)