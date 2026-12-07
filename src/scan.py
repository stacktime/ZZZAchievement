"""绝区零成就扫描：截图/名单 → OCR → 匹配 → 剩余清单。

用法：
  python src/scan.py                     # 处理 shots/ 里已有的截图
  python src/scan.py --auto              # 倒计时后自动截屏+滚动，边截边识别
  python src/scan.py --names 已完成.txt   # 直接给成就名列表，跳过 OCR
  python src/scan.py --merge             # 与上次结果合并（分分类/分轮次扫描必备）

说明：成就页是分类 Tab 的，一次 --auto 只滚一个分类。切下一个分类再跑一次，
加 --merge 即可累积；截图 OCR 结果有缓存，重复跑不会重算。
"""
import argparse
import glob
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matcher as M
import ocr as O
import report as R

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PLAIN = os.path.join(ROOT, "data", "achievements.json")
DB_GZ = DB_PLAIN + ".gz"
DB = DB_PLAIN if os.path.exists(DB_PLAIN) else DB_GZ  # gz 压缩包可直接读，无需解压


def load_cache(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def file_key(p):
    st = os.stat(p)
    raw = f"{os.path.abspath(p)}|{st.st_size}|{int(st.st_mtime)}"
    return hashlib.md5(raw.encode()).hexdigest()


def ocr_with_cache(path, cache, use_cache=True):
    key = file_key(path)
    if use_cache and key in cache:
        return [tuple(x) for x in cache[key]]
    lines = O.read_image(path)
    cache[key] = lines
    return lines


def process_image(path, matcher, hits, misses, threshold, cache, use_cache):
    lines = ocr_with_cache(path, cache, use_cache)
    h, m = matcher.match_lines(lines, threshold)
    new = 0
    for name, rec in h.items():
        if name not in hits:
            new += 1
        if name not in hits or hits[name]["score"] < rec["score"]:
            hits[name] = rec
    misses.extend(m)
    print(f"  {os.path.basename(path)}: OCR {len(lines)} 行 → 命中 {len(h)} 条（新增 {new}）")
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.path.join(ROOT, "shots"))
    ap.add_argument("--out", default=os.path.join(ROOT, "reports"))
    ap.add_argument("--names", help="直接提供成就名单文件（每行一个）")
    ap.add_argument("--auto", action="store_true", help="自动截屏 + 滚动")
    ap.add_argument("--rest", action="store_true", help="名单给的是「未完成」，反推已完成")
    ap.add_argument("--merge", action="store_true", help="合并上次 reports/已完成成就.json")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.86)
    args = ap.parse_args()

    matcher = M.Matcher(DB)
    hits, misses = {}, []
    cache_path = os.path.join(args.out, "ocr_cache.json")
    cache = load_cache(cache_path)

    if args.merge:
        prev = os.path.join(args.out, "已完成成就.json")
        if os.path.exists(prev):
            with open(prev, encoding="utf-8") as f:
                for rec in json.load(f):
                    it = matcher.index.get(M.normalize(rec["name"]))
                    if it:
                        hits[it["name"]] = {"item": it, "score": rec.get("score", 1.0), "kind": "merged"}
            print(f"已合并上次结果 {len(hits)} 条")

    if args.names:
        p = args.names if os.path.isabs(args.names) else os.path.join(os.getcwd(), args.names)
        with open(p, encoding="utf-8-sig") as f:
            lines = [(ln.strip(), 1.0) for ln in f if ln.strip()]
        h, m = matcher.match_lines(lines, args.threshold)
        for name, rec in h.items():
            hits.setdefault(name, rec)
        misses.extend(m)
        if args.rest:
            rest_names = set(hits)
            hits = {
                it["name"]: {"item": it, "score": 1.0, "kind": "rest"}
                for it in matcher.items
                if it["name"] not in rest_names
            }
        print(f"名单 {len(lines)} 行 → 识别 {len(hits)} 条")

    elif args.auto:
        import capture as C

        idle = 0

        def on_page(path):
            nonlocal idle
            new = process_image(path, matcher, hits, misses, args.threshold, cache, not args.no_cache)
            idle = idle + 1 if new == 0 else 0
            return idle < 3

        C.auto_capture(args.shots, on_page=on_page)

    else:
        files = sorted(
            glob.glob(os.path.join(args.shots, "*.png")) + glob.glob(os.path.join(args.shots, "*.jpg"))
        )
        if not files:
            print(f"没有截图。把图片放进 {args.shots}/ ，或加 --auto 自动截屏。")
            sys.exit(1)
        print(f"共 {len(files)} 张截图")
        for p in files:
            process_image(p, matcher, hits, misses, args.threshold, cache, not args.no_cache)

    if not hits:
        print("一条都没匹配上：确认截图是成就列表页，或降低 --threshold（如 0.8）。")
        sys.exit(2)

    os.makedirs(args.out, exist_ok=True)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)

    res = R.build(matcher, hits, misses, args.out)
    with open(os.path.join(args.out, "已完成成就.json"), "w", encoding="utf-8") as f:
        json.dump(
            [{"name": n, "score": round(v["score"], 3), "kind": v["kind"]} for n, v in hits.items()],
            f, ensure_ascii=False, indent=1,
        )

    print("")
    print(
        f"全量 {res['total']}｜已完成 {res['done']}（{res['done'] / res['total'] * 100:.1f}%）｜剩余 {res['rest']}"
    )
    print("分类剩余：" + "  ".join(f"{c}:{n}" for c, n in res["by_cat"]))
    if res["misses"]:
        print(f"有 {res['misses']} 行没匹配上，见报告文末，可人工核对。")
    print("报告 →", res["md"])
    print("清单 →", res["csv"])


if __name__ == "__main__":
    main()