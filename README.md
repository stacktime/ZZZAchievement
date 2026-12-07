![selftest](https://github.com/stacktime/ZZZAchievement/actions/workflows/selftest.yml/badge.svg)
# 绝区零 · 成就扫描器（ZZZ Achievement Scanner）

本地跑的小工具：**把游戏切到成就页 → 自动截屏 + 滚动 → OCR 识别 → 和全量成就库模糊匹配 → 输出「还差哪些」**。

- 成就库：852 条（v1.0 – v3.4，2026-12-03 版），字段含成就名 / 版本 / 分类 / 描述；以 `.gz` 压缩包提供，代码直接读取，无需手工解压
- 全部在本机完成，不登录、不上传、不碰账号 cookie
- 输出：`reports/成就对照结果.md`（按分类 + 按版本）、`reports/未完成成就.csv`、`reports/已完成成就.json`

---

## 一、安装（Windows，一次性）

1. 装 Python 3.10–3.12（安装时勾 **Add Python to PATH**）
2. 双击 `run.bat`，它会自动建虚拟环境、装依赖、开始扫描
   首次会下载 OCR 模型（约 100–200MB），慢一点正常

手动等价命令：

```bat
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tests\selftest.py    :: 自检，应打印「自检通过」
```

> 没有 Python 也能用「名单模式」之外的备用流程：自己截图丢进 `shots/`，再找台有 Python 的机器跑 `src/scan.py`。

## 二、三种用法

### 1) 自动扫描（推荐）

```bat
run.bat
:: 或
.venv\Scripts\python src\scan.py --auto
```

流程：3 秒倒计时 → 每 0.9 秒截一张 + 向下滚一格 → 连续 3 页没有新成就就判定到底 → 自动出报告。

**要求**：游戏窗口在前台、成就列表在屏幕上、鼠标停在列表区域内（滚动事件按鼠标位置生效）。全屏/无边框窗口识别率最高。

### 2) 手动截图（最稳）

成就页按分类截图（`Win + Shift + S` 或 `PrtSc`），全部丢进 `shots/`，然后：

```bat
.venv\Scripts\python src\scan.py
```

适合：分辨率特殊、自动滚动不听话、或只想扫某一个分类。

### 3) 名单模式（不用 OCR）

把成就名一行一个存成 `已完成.txt`：

```bat
.venv\Scripts\python src\scan.py --names 已完成.txt
:: 如果给的是「未完成」清单，反推已完成：
.venv\Scripts\python src\scan.py --names 未完成.txt --rest
```

---

## 三、多分类 / 多轮扫描（重要）

成就页是**分类 Tab** 的，一次 `--auto` 只会滚完当前分类。正确姿势：

1. 切到「全部」或第一个分类，跑 `run.bat`
2. 切下一个分类，再跑 `run.bat --merge`
3. 重复到扫完

`--merge` 会读取上次的 `reports/已完成成就.json` 累积结果；截图 OCR 结果也带缓存（`reports/ocr_cache.json`），重复跑不会重算旧图。想从头开始就删掉 `reports/`。

## 四、参数

| 参数 | 作用 |
|---|---|
| `--auto` | 自动截屏 + 滚动 |
| `--shots DIR` | 截图目录（默认 `shots/`） |
| `--out DIR` | 输出目录（默认 `reports/`） |
| `--names FILE` | 直接给名单，跳过 OCR |
| `--rest` | 名单是「未完成」，反推已完成 |
| `--merge` | 合并上次结果 |
| `--threshold 0.8` | 匹配放宽（漏识别多时用，误匹配多时调到 0.9） |
| `--no-cache` | 忽略 OCR 缓存 |

滚动参数在 `config.json`：`scroll_clicks`（负=向下）、`wait_after_scroll`、`max_pages`、`monitor`（多屏时选显示器编号）。

## 五、识别不准怎么办

1. **先看报告文末「OCR 未匹配行」**：如果那里出现大量成就名的近似串，说明 OCR 拆字/漏字，把 `--threshold` 降到 0.8 再跑
2. 游戏内把 UI 缩放调大、窗口分辨率调高（≥1080p），OCR 命中率会明显上升
3. 用「手动截图」模式，单张图覆盖行数少一点、字更清楚
4. 实在不行用「名单模式」兜底

## 六、数据来源与边界

- 成就库来自社区维护的 `ZZZ_全成就_完整清单`（852 条，v3.4），原始数据经 [zzz-achievement-tracker-android](https://github.com/Aitidi/zzz-achievement-tracker-android) 的 `data/versions/*.json` 汇总
- 游戏内实际显示数量可能与 852 有 ±个位数差异（隐藏成就、活动限定、版本灰度），匹配不上时会出现在「未匹配行」里，不会静默丢
- 没有官方成就导出接口；UIAF 那套只覆盖原神/星铁，绝区零没有等价工具，所以这里走 OCR。若以后官方或社区出了成就 API，`src/scan.py` 只需替换数据来源，报告层可复用

## 七、目录

```
zzz-ach-scan/
├─ run.bat                 一键：装依赖 + 自动扫描
├─ config.json             滚动/OCR/匹配参数
├─ requirements.txt
├─ data/achievements.json.gz  852 条全量库（gzip）
├─ data/全成就清单.csv.gz     同数据 CSV（gzip）
├─ scripts/unpack.py       需要明文时解压用
├─ src/
│  ├─ scan.py              主入口（三种模式）
│  ├─ ocr.py               RapidOCR 封装 + 行聚合 + 放大增强
│  ├─ matcher.py           归一化 + 精确/包含/模糊匹配
│  ├─ report.py            markdown + csv 报告
│  └─ capture.py           mss 截屏 + pyautogui 滚动
├─ shots/                  截图放这里
├─ reports/                输出
└─ tests/selftest.py       不依赖 OCR 的自检
```


## 九、实测数据（本鱼在容器里用 CPython + 852 条真库跑过，非拍脑袋）

| 场景 | 结果 |
|---|---|
| 干净名单（852 条全给） | 852/852 命中，0 漏 |
| 带噪名单（行号 + 「已领取」后缀，200 条） | 200/200 命中，0 漏 |
| UI 噪声行（点击任意处/返回/未完成…10 条） | 0 误报 |
| 罗马数字三连（Ⅰ/Ⅱ/Ⅲ，共 53 条） | 精确匹配；OCR 丢号时**不猜**，列入未匹配 |
| 含数字的成就名（40米激光大剑） | 正常命中，带行号也命中 |
| 名字尾字被截断 | 仅 ~18% 能救回，其余进未匹配行（宁可漏，不可错） |
| 报告生成 | markdown 版本表/分类清单、CSV、JSON 均正常 |

跑自检的命令：`python tests/selftest.py` → 应输出「样例识别 120/120，剩余 732，未匹配行 3」「自检通过」。

## 十、为什么宁可漏也不猜

成就名里有大量只差一个字的组合（`以为太难Ⅰ / Ⅱ / Ⅲ`、`触电的感觉Ⅰ/Ⅱ/Ⅲ` 共 53 条）。
如果 OCR 把末尾的 Ⅰ 吃掉了，猜成 Ⅲ 就会把「没做的」标成「已做」，报告直接失真。
所以本工具的处理是：**匹配不到就进「未匹配行」，让主人一眼看到并人工确认**，绝不静默猜一个。

## 十一、已知限制

- 自动滚动依赖鼠标位置，游戏若屏蔽滚轮需改用手动截图
- OCR 对深色背景小字有概率漏字，已用 2 倍放大 + CLAHE 增强缓解
- 成就名跨行显示时，matcher 会尝试与下一行拼接再匹配；仍失败则进「未匹配行」
- 本工具只读屏幕，不读写游戏内存/文件，不违反游戏协议层面的自动化限制（无输入注入到游戏、无封包）
