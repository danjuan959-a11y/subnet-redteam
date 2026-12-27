# Demo 录制准备清单（1 月初录，脚本见 demo-script.md，目标 2:30）

## 素材已备（2026-12-26 核验）
- [x] 脚本更新版：含健康分 67.2/C + HTML 报告段（demo-script.md）
- [x] 11 测试实测全过（python3 tests/test_redteam.py）
- [x] report 命令实测生成 HTML（PYTHONPATH=src python3 -m subnet_redteam.cli
      report --sample --html report.html，6.4KB 单文件）
- [x] 兜底素材：examples/live-scan-netuid1.json（live 扫描录不顺时顶替）、
      examples/sample-report.html、sample-scan.json、attack-report.md
- [x] 公开仓已建：github.com/danjuan959-a11y/subnet-redteam（22 文件）

## 录制前一天
- [ ] 干净 clone 实测脚本每条命令逐字可跑（pip install . 后 redteam 入口）
- [ ] live scan 预跑一次确认 RPC/Taoswap 当日可用；不可用就用兜底 JSON，
      口播如实说明是存档数据
- [ ] 终端：1080p、大字号、深色主题、清屏、关通知、隐藏无关窗口
- [ ] 浏览器预开 report.html 与仓库页两个标签，缩放 125%
- [ ] 标题卡/片尾卡图备好（仓库 URL + Track 2）

## 录制当天
- [ ] 按脚本四段录（Hook/攻击模拟/扫描+健康分/DX/收尾），分段录可重来
- [ ] 口播或烧录字幕二选一，字幕必备（评审可能静音）
- [ ] 诚实口径：sample 是合成植入异常、sparse 收敛是 medium 不是指控、
      健康分权重透明可审计——三句都要说出口
- [ ] 全程不出现密钥/钱包/个人信息；不绑钱包演示

## 录后
- [ ] 剪到 ≤2:30，检查命令输出可读、数字与口播一致（13.9%/5.1%/67.2）
- [ ] 上传 unlisted YouTube 或 Loom（免费），链接填 HackQuest 提交表单
- [ ] 提交表单 1/15 前交（截止 1/19 23:59 GMT+8），demo 链接+仓链接+ pitch
