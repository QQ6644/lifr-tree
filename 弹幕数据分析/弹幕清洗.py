# -*- coding: utf-8 -*-
import pandas as pd

CSV_FILE = "danmaku_album_7467061064159901.csv"
TOP_N = 5000

print("读取原始数据...", flush=True)
df = pd.read_csv(CSV_FILE, encoding="utf-8-sig")
df.columns = [c.strip() for c in df.columns]

# 1. 基础清理
df = df[df["content"].notna()].copy()
df["content"] = df["content"].astype(str).str.strip()
df = df[df["content"] != ""]
df = df[df["content"].str.lower() != "nan"]
df["likeCount"] = pd.to_numeric(df["likeCount"], errors="coerce").fillna(0).astype(int)
print("【1】基础清理后总条数：", len(df), flush=True)

# 2. 去重保留最高赞
df_dedup = df.sort_values("likeCount", ascending=False).drop_duplicates(subset=["content"]).copy()
print("【2】按最高赞去重后：", len(df_dedup), flush=True)

# 3. 去掉演员打卡、角色号、纯刷屏
BLACKLIST = [
    "大家好", "我是", "饰演", "来啦", "来了", "报到", "打卡", "来看",
    "小白菊", "杨紫", "胡歌", "金巴", "林培生", "扎措", "桑巴", "片头", "片尾",
    "会员", "爱奇艺", "开播", "大吉", "破万", "冲", "点赞", "追剧",
    "第二遍", "再来一遍", "千呼万唤", "拿捏", "提前"
]
mask_black = df_dedup["content"].apply(lambda x: any(w in x for w in BLACKLIST))
df_clean = df_dedup[~mask_black].copy()
print("【3】去演员打卡后：", len(df_clean), flush=True)

# 4. 强冲突白名单（聚焦人性挣扎）
STRONG_CONFLICT = [
    "没钱", "穷", "经费", "工资", "子弹", "装备", "寸步难行", "缺钱", "物资", "汽油",
    "缺氧", "海拔", "牺牲", "风沙", "无人区", "条件苦", "太苦", "太难", "不容易",
    "信仰", "守护", "致敬", "英雄", "敬畏", "伟大", "索南达杰", "坚守", "赤诚",
    "泪目", "破防", "心酸", "心疼", "无奈", "无力", "刀了", "呜呜", "哭死",
    "盗猎", "可恶", "气死", "凶残", "悍匪", "内鬼", "真气人"
]
mask_conflict = df_clean["content"].apply(lambda x: any(w in x for w in STRONG_CONFLICT))
df_conflict = df_clean[mask_conflict].copy()
print("【4】强冲突筛选后：", len(df_conflict), flush=True)

# 5. 点赞 >= 10
df_conflict = df_conflict[df_conflict["likeCount"] >= 10].copy()
print("【5】点赞>=10后：", len(df_conflict), flush=True)

# 6. 按点赞排序，取最终 Top
df_final = df_conflict.sort_values("likeCount", ascending=False).head(TOP_N).reset_index(drop=True)
print("【6】最终Top候选池条数：", len(df_final), flush=True)

# 导出
df_final.to_csv("08_干净候选池_Top5000.csv", index=False, encoding="utf-8-sig")
print("\n✅ 已导出：08_干净候选池_Top5000.csv", flush=True)

# 预览前30条
print("\n前30条预览：")
for i, row in df_final.head(30).iterrows():
    print(f"{i+1}. 赞{row['likeCount']} | {row['content']}", flush=True)