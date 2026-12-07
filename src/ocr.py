"""RapidOCR（PaddleOCR ONNX 版）封装：图片 → 按行聚合的文本。"""
import cv2
import numpy as np

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _engine = RapidOCR()
    return _engine


def _preprocess(img: np.ndarray, scale: float = 2.0) -> np.ndarray:
    """游戏 UI 字号偏小，放大 2 倍再 OCR 命中率明显更高。"""
    h, w = img.shape[:2]
    if min(h, w) < 1400:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return cv2.cvtColor(clahe.apply(gray), cv2.COLOR_GRAY2BGR)


def read_image(path: str, min_conf: float = 0.5):
    """返回 [(text, conf), ...]，按从上到下、从左到右排序。"""
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)
    return read_ndarray(img, min_conf)


def read_ndarray(img: np.ndarray, min_conf: float = 0.5):
    proc = _preprocess(img)
    result = get_engine()(proc)
    if isinstance(result, tuple):
        result = result[0]
    if not result:
        return []

    rows = []
    for box, text, score in result:
        if score is None or float(score) < min_conf:
            continue
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        rows.append((float(min(ys)), float(min(xs)), str(text)))
    rows.sort(key=lambda r: (round(r[0] / 14), r[1]))

    # 同一水平带的文本块合并成一行，避免名字被拆成两半
    lines, cur_y, cur = [], None, []
    for y, x, text in rows:
        if cur_y is None or abs(y - cur_y) <= 14:
            cur.append(text)
            cur_y = y if cur_y is None else cur_y
        else:
            lines.append((" ".join(cur), 1.0))
            cur, cur_y = [text], y
    if cur:
        lines.append((" ".join(cur), 1.0))
    return lines