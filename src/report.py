"""生成剩余成就报告：markdown + csv。"""
import csv
import os
from collections import Counter, defaultdict
from datetime import datetime


def build(matcher, hits, misses, out_dir, label="已完成"):
    items = matcher.items
    done_names = set(hits.keys())
    done = [it for it in items if it["name"] in done_names]
    rest = [it for it in items if it["name"] not in done_names]

    by_cat = defaultdict(list)
    for it in rest:
        by_cat[it["category"]].append(it)
    cat_order = sorted(by_cat.items(), key=lambda kv: -len(kv[1]))

    by_ver = defaultdict(lambda: [0, 0])  # [已完成, 全量]
    for it in items:
        by_ver[it["version"]][1] += 1
        if it["name"] in done_names:
            by_ver[it["version"]][0] += 1

    md = []
    md.append("# 绝区零 · 成就对照结果")
    md.append("")
    md.append(f"生成时间：{datetime.now():%Y-%m-%d %H:%M}")
    md.append("")
    md.append(f"- 全量成就：**{len(items)}** 条（v1.0 – v3.4）")
    md.append(f"- 识别{label}：**{len(done)}** 条（{len(done) / len(items) * 100:.1f}%）")
    md.append(f"- 剩余未完成：**{len(rest)}** 条")
    if misses:
        md.append(f"- OCR 未能匹配的行：{len(misses)} 条（见文末，可人工核对）")
    md.append("")

    md.append("## 剩余 · 按分类")
    md.append("")
    for cat, lst in cat_order:
        md.append(f"### {cat}（剩 {len(lst)}）")
        for it in sorted(lst, key=lambda x: x["version"]):
            md.append(f"- [ ] {it['name']} · {it['version']} · {it['desc']}")
        md.append("")

    md.append("## 剩余 · 按版本")
    md.append("")
    md.append("| 版本 | 全量 | 已完成 | 剩余 |")
    md.append("|---|---|---|---|")
    for ver in sorted(by_ver, key=_ver_key):
        d, t = by_ver[ver]
        md.append(f"| {ver} | {t} | {d} | {t - d} |")
    md.append("")

    quick = [c for c, lst in cat_order if len(lst) <= 5]
    if quick:
        md.append("## 速补推荐（缺口最小的分类）")
        md.append("")
        for cat in quick:
            names = "、".join(it["name"] for it in by_cat[cat])
            md.append(f"- **{cat}**：{names}")
        md.append("")

    if misses:
        md.append("## OCR 未匹配行（可能是漏识别或未收录成就）")
        md.append("")
        for m in misses[:200]:
            md.append(f"- {m}")
        md.append("")

    os.makedirs(out_dir, exist_ok=True)
    md_path = os.path.join(out_dir, "成就对照结果.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    csv_path = os.path.join(out_dir, "未完成成就.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["成就名", "版本", "分类", "描述"])
        for it in sorted(rest, key=lambda x: (_ver_key(x["version"]), x["category"], x["name"])):
            w.writerow([it["name"], it["version"], it["category"], it["desc"]])

    return {
        "md": md_path,
        "csv": csv_path,
        "done": len(done),
        "rest": len(rest),
        "total": len(items),
        "by_cat": [(c, len(l)) for c, l in cat_order],
        "misses": len(misses),
    }


def _ver_key(v):
    try:
        return tuple(int(x) for x in v.lstrip("v").split("."))
    except ValueError:
        return (99,)