# -*- coding: utf-8 -*-
"""
CSV 文本清洗 + 表格整理 一体化脚本
用法：把本脚本和你的 csv 放同一文件夹，改下面 3 个配置，直接运行
    python csv_clean.py
"""

import re
import pandas as pd

# ================== 配置区（只改这里） ==================
INPUT_FILE  = "danmaku_album_7467061064159901(1).csv"        # 你的原始csv文件名
OUTPUT_FILE = "final_table.xlsx"  # 输出表格（xlsx 或改成 .csv 也行）

# 需要清洗的文本列，填列名；全部列清洗就写 ["*"]
CLEAN_COLS = ["*"]

# 想重命名的列：{"旧名": "新名"}，不需要就留空 {}
RENAME = {}
# ======================================================


def clean_text(text):
    """单条文本清洗"""
    if not isinstance(text, str):
        return text
    # 1. 去 url
    text = re.sub(r'https?://\S+|www\.\S+', '', text)
    # 2. 去 html 标签
    text = re.sub(r'<[^>]*>', '', text)
    # 3. 全角转半角（数字、字母、标点）
    text = text.translate(str.maketrans(
        "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ"
        "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ，。！？：；（）《》",
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz,.!?:;()<>"))
    # 4. 去不可见字符（零宽空格、\xa0、\u200b 等）
    text = re.sub(r'[\x00-\x1f\x7f\u200b\u200c\u200d\ufeff]', '', text)
    # 5. 空白归一
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def main():
    # ---------- 1. 读入 ----------
    try:
        df = pd.read_csv(INPUT_FILE, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(INPUT_FILE, encoding="gbk")   # 中文Excel另存的csv多半是gbk
    print(f"[读入] {df.shape[0]} 行 × {df.shape[1]} 列")

    # ---------- 2. 文本清洗 ----------
    cols = list(df.columns) if CLEAN_COLS == ["*"] else CLEAN_COLS
    for c in cols:
        if c in df.columns:
            df[c] = df[c].apply(clean_text)
    print(f"[清洗] 已处理列：{cols}")

    # ---------- 3. 表格整理 ----------
    # 整行完全重复的删掉
    before = len(df)
    df = df.drop_duplicates()
    print(f"[去重] 删除完全重复行 {before - len(df)} 行")

    # 全空行删掉
    df = df.dropna(how="all")
    # 只保留至少一个非空单元格的行（防止清洗后变空行）
    df = df[df.apply(lambda r: r.notna().any() and (r.astype(str).str.strip() != "").any(), axis=1)]
    df = df.dropna(subset=["uid", "content"])

    # 关键列有空值就删（想保留空值把下面注释掉）
    # df = df.dropna(subset=["标题"])
    # 或者统一填充：
    # df = df.fillna("无")

    # 去掉列名和单元格首尾空格
    df.columns = [str(c).strip() for c in df.columns]
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].str.strip()

    # 重命名列
    if RENAME:
        df = df.rename(columns=RENAME)

    # 重置行号
    df = df.reset_index(drop=True)
    df.index = df.index + 1

    # ---------- 4. 输出 ----------
    if OUTPUT_FILE.endswith(".csv"):
        df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    else:
        df.to_excel(OUTPUT_FILE, index=False)

    print(f"[完成] 有效数据 {len(df)} 行 × {len(df.columns)} 列")
    print(f"[输出] {OUTPUT_FILE}")
    print(f"[空值统计]\n{df.isnull().sum().to_string()}")


if __name__ == "__main__":
    main()
