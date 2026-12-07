"""自动截屏 + 滚动（Windows 优先；macOS/Linux 也可用，滚动依赖 pyautogui）。"""
import os
import time

CONFIG_DEFAULT = {
    "monitor": 1,          # mss 显示器编号，1 = 主屏
    "scroll_clicks": -4,   # 负值向下滚，正值向上
    "wait_after_scroll": 0.9,
    "max_pages": 40,
}


def grab_to(mss_handle, path: str, monitor: int = 1):
    mon = mss_handle.monitors[monitor]
    shot = mss_handle.grab(mon)
    from mss.tools import to_png

    to_png(shot.rgb, shot.size, output=path)


def countdown(sec: int = 3):
    for i in range(sec, 0, -1):
        print(f"  {i} 秒后开始，请把游戏切到「成就」列表页 …", flush=True)
        time.sleep(1)


def auto_capture(shots_dir: str, cfg=None, on_page=None):
    """边截边回调；on_page(path) 返回 True 表示还要继续。"""
    import mss
    import pyautogui

    cfg = {**CONFIG_DEFAULT, **(cfg or {})}
    os.makedirs(shots_dir, exist_ok=True)
    countdown()

    saved = []
    with mss.mss() as s:
        for page in range(1, cfg["max_pages"] + 1):
            path = os.path.join(shots_dir, f"page_{page:03d}.png")
            grab_to(s, path, cfg["monitor"])
            saved.append(path)
            print(f"  截屏 {page}/{cfg['max_pages']} → {os.path.basename(path)}", flush=True)
            if on_page is not None and on_page(path) is False:
                print("  连续多页无新增，判定已到底，提前结束。", flush=True)
                break
            pyautogui.scroll(cfg["scroll_clicks"])
            time.sleep(cfg["wait_after_scroll"])
    return saved