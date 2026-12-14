# -*- coding: utf-8 -*-
"""
00_一键运行.py ｜ 按顺序跑完三步
------------------------------------------------------------
等价于依次执行：
    python 01_解析字幕.py
    python 02_人物网络.py
    python 03_关键词网络.py

产物全部落在 上一级目录/建图输出/ 下。
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ["01_解析字幕.py", "02_人物网络.py", "03_关键词网络.py"]

for step in STEPS:
    print(f"\n========== {step} ==========")
    r = subprocess.run([sys.executable, os.path.join(HERE, step)], cwd=HERE)
    if r.returncode != 0:
        print(f"{step} 执行失败，已中止")
        sys.exit(1)

print("\n全部完成，产物在：", os.path.join(os.path.dirname(HERE), "建图输出"))