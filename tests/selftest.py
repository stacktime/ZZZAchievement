"""自检：不依赖 OCR，验证匹配 + 报告逻辑是否正常。

用法： python tests/selftest.py
预期：输出「自检通过」，并在 tests/ 生成一份对照报告。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import matcher as M
import report as R

DB = os.path.join(ROOT, "data", "achievements.json")
if not os.path.exists(DB):
    DB += ".gz"
m = M.Matcher(DB)
assert len(m.items) == 852, f"成就库应为 852 条，实际 {len(m.items)}"

# 取 120 条真名，模拟 OCR 结果：加了行号、空格、空格分隔的「已领取」后缀
sample = m.items[:120]
lines = []
for i, it in enumerate(sample, 1):
    noisy = f"{i}.  {it['name']}  已领取" if i % 3 else it["name"]
    lines.append((noisy, 1.0))
# 掺入干扰行
lines += [("外部记录", 1.0), ("全息影像 已领取", 1.0), ("XX", 1.0)]

hits, misses = m.match_lines(lines, 0.86)
assert len(hits) >= 118, f"应匹配约 120 条，实际 {len(hits)}"
assert not any(it["name"] in hits for it in m.items[120:121]), "不应误命中未在样本中的成就"

res = R.build(m, hits, misses, os.path.join(ROOT, "tests"), label="已完成")
assert res["done"] == len(hits) and res["rest"] == 852 - len(hits)
print(f"样例识别 {len(hits)}/120，剩余 {res['rest']}，未匹配行 {res['misses']}")
print("自检通过")