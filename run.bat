@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv" (
  echo [1/3] 创建 Python 虚拟环境...
  py -3 -m venv .venv 2>nul || python -m venv .venv
)

echo [2/3] 安装依赖（首次较慢，会下载 OCR 模型）...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt

echo [3/3] 开始扫描。请把游戏切到「成就」列表页，不要移动鼠标。
".venv\Scripts\python.exe" src\scan.py --auto %*

echo.
echo 报告在 reports\成就对照结果.md
pause