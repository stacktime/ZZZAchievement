"""文本归一化与成就匹配：OCR 出来的行 → 852 条成就库中的某一条。

设计原则：宁可「漏」也不要「错」。
- 漏掉的会进报告文末的「未匹配行」，主人一眼能看到并人工核对；
- 错配会静默把没做的成就标成已做，报告就骗人了，所以从严。
"""
import gzip
import json
import re
import unicodedata
from difflib import SequenceMatcher

# 归一化时剔掉的符号：括号、引号、标点、间隔号、省略号、空字符
_STRIP_RE = re.compile(
    r"[\s\u3000「」『』“”\"'‘’《》〈〉()（）\[\]【】·・、,，.。:：;；!！?？—\-_~～/\\|…‥]"
)
# 行首编号：仅在后面紧跟分隔符或另一个数字时视为编号
_LEAD_NUM = re.compile(r"^\d{1,3}(?=[.、)）]|(?=\d))")
# UI 状态词（OCR 常把「已领取」一起读进来）
_UI_TAIL = re.compile(r"(已领取|已达成|已完成|已解锁|领取奖励|达成|未完成|未领取)+$")
_UI_HEAD = re.compile(r"^(已领取|已达成|已完成|已解锁|领取奖励|达成|未完成|未领取)+")
_ROMAN = {"Ⅰ": "i", "Ⅱ": "ii", "Ⅲ": "iii", "Ⅳ": "iv", "Ⅴ": "v",
          "ⅵ": "vi", "ⅶ": "vii", "ⅷ": "viii"}


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s))
    s = "".join(_ROMAN.get(ch, ch) for ch in s)
    return _STRIP_RE.sub("", s).lower()


def clean_line(s: str) -> str:
    n = normalize(s)
    n = _UI_HEAD.sub("", n)
    n = _UI_TAIL.sub("", n)
    return n


class Matcher:
    def __init__(self, db_path: str):
        if db_path.endswith(".gz"):
            with gzip.open(db_path, "rt", encoding="utf-8") as f:
                db = json.load(f)
        else:
            with open(db_path, encoding="utf-8") as f:
                db = json.load(f)
        self.items = db["items"]
        self.index = {}
        self.collisions = []
        for it in self.items:
            k = normalize(it["name"])
            if k in self.index:
                self.collisions.append(k)
            self.index.setdefault(k, it)

    def match_line(self, text: str, threshold: float = 0.86):
        """返回 (item, score, kind) 或 None。"""
        raw = normalize(text)
        n = clean_line(text)
        if not n:
            return None

        # ① 精确：去 UI 状态词后 / 原始串 / 再去行首编号
        for cand, sc in ((n, 1.0), (raw, 0.99)):
            it = self.index.get(cand)
            if it:
                return it, sc, "exact"
        # 行首编号可能和成就名首字粘在一起（"7. 40米激光大剑" → "740米激光大剑"），
        # 逐位剥离 1~3 个前导字符再精确比对
        for k in (1, 2, 3):
            if len(n) > k and n[0].isdigit() and n[k - 1].isdigit():
                it = self.index.get(n[k:])
                if it:
                    return it, 0.97, "exact_num"

        # ② 带少量杂字（≤2 字符）的包含 / 截断；③ 长度相近的整体相似
        best, best_score, best_kind = None, 0.0, ""
        for key, item in self.index.items():
            if len(key) < 4:
                continue
            if abs(len(key) - len(n)) > 2:
                continue
            if key in n or n in key:
                r = SequenceMatcher(None, key, n).ratio()
                if r >= 0.95 and r > best_score:
                    best, best_score, best_kind = item, r, "contains" if key in n else "truncated"
            elif len(key) >= 5:
                r = SequenceMatcher(None, key, n).ratio()
                if r >= 0.92 and r > best_score:
                    best, best_score, best_kind = item, r, "fuzzy"

        if best is not None:
            return best, best_score, best_kind
        return None

    def match_lines(self, lines, threshold: float = 0.86):
        """lines: [(text, conf), ...] 按 y 排序。单行不行就与下一行拼接再试。"""
        hits, misses = {}, []
        texts = [x[0] if isinstance(x, (tuple, list)) else str(x) for x in lines]
        for i, text in enumerate(texts):
            r = self.match_line(text, threshold)
            if not r and i + 1 < len(texts):
                r = self.match_line(text + texts[i + 1], threshold)
            if r:
                it, sc, kind = r
                if it["name"] not in hits or hits[it["name"]]["score"] < sc:
                    hits[it["name"]] = {"item": it, "score": sc, "kind": kind}
            else:
                misses.append(text)
        return hits, misses

    def ambiguous_base(self, text: str):
        """OCR 丢了 Ⅰ/Ⅱ/Ⅲ 时，返回同一基名的所有候选，供报告提示人工确认。"""
        n = clean_line(text)
        if not n or len(n) < 3:
            return []
        return [
            it for k, it in self.index.items()
            if k.startswith(n) and k != n and len(k) - len(n) <= 4
        ]