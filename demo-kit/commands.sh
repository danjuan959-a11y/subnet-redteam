#!/usr/bin/env bash
# Demo 演示命令清单 — 每条已于 2026-12-27 本地实跑验证输出正常。
# 在仓库根目录逐条复制运行（录制时用红队入口需先 pip install .，
# 未安装时用下面 PYTHONPATH 形式，输出完全一致）。
set -u
cd "$(dirname "$0")/.." || exit 1

# 1) 攻击模拟 + kappa 扫参（预期：合谋 13.9%、抄权重 5.1%、kappa 0.3→0.7 合谋 14.2%→13.8%）
PYTHONPATH=src python3 -m subnet_redteam.cli simulate --kappa-sweep

# 2) CI 门禁（预期：打印 FAIL 行，退出码 3）
PYTHONPATH=src python3 -m subnet_redteam.cli simulate --fail-above 0.10; echo "exit=$?"

# 3) 合成样本扫描（预期：health 67.2/100 grade C，HIGH/MEDIUM/MEDIUM/LOW 四条 findings）
PYTHONPATH=src python3 -m subnet_redteam.cli scan --sample

# 4) 生成单文件 HTML 看板并打开（预期：Wrote demo-kit/report.html，health 67.2/100 grade C）
PYTHONPATH=src python3 -m subnet_redteam.cli report --sample --html demo-kit/report.html
# xdg-open demo-kit/report.html   # 录制时手动打开浏览器

# 5) 测试套件（预期：11 PASS + All tests passed，退出码 0）
PYTHONPATH=src python3 tests/test_redteam.py

# 6) 可选：Markdown 报告（预期：Wrote /tmp/attack.md，四攻击表格）
PYTHONPATH=src python3 -m subnet_redteam.cli simulate --markdown --out /tmp/attack.md

# 7) 可选 live（需网络；录制当天预跑确认，不可用就用 examples/live-scan-netuid1.json 兜底并口播说明存档）
# PYTHONPATH=src python3 -m subnet_redteam.cli scan --netuid 1
# PYTHONPATH=src python3 -m subnet_redteam.cli scan --netuid 1 --source taoswap
