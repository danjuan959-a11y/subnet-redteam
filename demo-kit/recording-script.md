# Demo 录制脚本（≤3 分钟，目标 2:30）— Subnet Red-Team Toolkit

素材：本目录 `commands.sh`（逐条实跑验证）、`screenshots/`（健康分+HTML报告、终端画面）、
`report.html`（预生成，录制时现场重跑覆盖）。兜底：`../examples/live-scan-netuid1.json`。
诚实口径三句必须说出口：① sample 是合成植入异常 ② sparse 收敛是 medium 不是指控
③ 健康分权重透明可审计。数字口径：合谋 13.9%、抄权重 5.1%、健康分 CLI 显示 67.2/100，
HTML 看板四舍五入显示 67/100 grade C——旁白说「67.2」时指终端，说看板时说「67」。

## 分镜 + 旁白要点

### 0:00–0:20 Hook
- 画面：标题卡「Your subnet is being gamed. Find out how much.」+ 仓库 URL
- 旁白：每个子网设计者都问「我的激励机制扛得住攻击吗」，多数人上主网后才知道，
  排放已经漏给抄权重、女巫农场、合谋环。这个工具本地几秒给出答案。

### 0:20–1:10 攻击模拟
- 画面：终端跑 `simulate --kappa-sweep`（commands.sh 第 1 条），停在攻击表
- 旁白：四个攻击代理打 Yuma 风格共识模型。4 验证者合谋环拿走 13.9% 全部排放；
  抄权重零计算成本拿 5.1%；kappa 从 0.3 扫到 0.7，合谋只从 14.2% 降到 13.8%——
  这是设计问题，不是调参问题。
- 画面：跑 `simulate --fail-above 0.10`，特写 exit 3
- 旁白：一行 CI 门禁，攻击超 10% 就拦下上线构建。

### 1:10–1:50 扫描 + 健康分 + HTML
- 画面：跑 `scan --sample`，指 HIGH 抄权重 / MEDIUM 懒验证者 / 集中度 / LOW 女巫簇
- 旁白：同一套四种模式在 metagraph 上检测。说清：sample 是合成植入异常；
  稀疏行收敛只报 medium，可能是诚实收敛，不是指控。
  live 版 `scan --netuid 1` 走免费公开 RPC，RPC 不可用自动降级 Taoswap
  免费公开 API，输出里 source 字段如实标注（网络慢就切兜底 JSON 并说明是存档）。
- 画面：跑 `report --sample --html report.html` 并打开浏览器（或用 screenshots/html-report.png 预览）
- 旁白：健康分 67/100 grade C，五组件权重公开（集中度30/抄权重25/懒15/女巫15/参与15），
  每个组件输入都随 JSON 出，可审计可重加权；单文件 HTML、无 JS、无外部资源，可附在上线评审里。

### 1:50–2:15 开发者体验
- 画面：`pip install .` 一闪 + 跑测试 `python3 tests/test_redteam.py`（11 tests 全过）
- 旁白：零必需依赖、无 API key、无钱包；库 API 一行断言就能当 CI 门禁。

### 2:15–2:30 收尾
- 画面：片尾卡 仓库 URL + Track 2: Developer Tools & Infrastructure
- 旁白：Subnet Red-Team Toolkit——在攻击者之前，先红队你自己的机制。开源 MIT。

## 录制检查（详见 ../docs/recording-prep.md）
- [ ] 1080p、大字号、深色终端、清屏、关通知；浏览器预开 report.html 125%
- [ ] 字幕必备（评审可能静音）；分段录可重来
- [ ] 全程不出现密钥/钱包/个人信息；不绑钱包演示
- [ ] 剪到 ≤2:30，数字与口播一致（13.9 / 5.1 / 67.2→看板67）
- [ ] 上传 unlisted YouTube 或 Loom（免费），链接填提交表单（1/15 前交，截止 1/19 23:59 GMT+8）
