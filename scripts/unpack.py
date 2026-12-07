"""把 data/*.gz 解压成明文（想直接看清单/CSV 时用，扫描本身不需要）。

用法： python scripts/unpack.py
"""
import gzip
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def unpack(name: str):
    src = os.path.join(DATA, name + ".gz")
    dst = os.path.join(DATA, name)
    if not os.path.exists(src):
        print(f"跳过（没有 {name}.gz）")
        return
    if os.path.exists(dst):
        print(f"已存在 {dst}，跳过")
        return
    with gzip.open(src, "rb") as f, open(dst, "wb") as out:
        out.write(f.read())
    print(f"解压 → {dst}")


if __name__ == "__main__":
    unpack("achievements.json")
    unpack("全成就清单.csv")
    print("完成。注意：明文文件不会被 git 跟踪，删掉也不影响扫描。")