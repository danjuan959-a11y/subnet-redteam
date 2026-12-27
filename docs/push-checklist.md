# 待推送清单 — subnet-redteam（核对日 2026-12-27）

公开仓：https://github.com/danjuan959-a11y/subnet-redteam
公开仓 main：`8e5c348892005b5a6aee0297d46ab8a7edef65e4`（5 个 "Add files via upload" 提交，22 文件）
本地 main：`5e2c9b4` Demo kit + recording prep, pitch evidence refresh（其后仅本清单一个提交）
本地无 git remote、gh 未登录——推送需浏览器登录 GitHub 网页上传/编辑，或先配 remote+凭据后 `git push`。

## 逐文件核对结论（blob SHA 比对，GitHub 连接器只读 + 本地 git ls-tree）

公开仓 22 文件与本地提交 `16d0d54`（Add health score, HTML dashboard, Taoswap backup source）
的同名文件 blob SHA **全部一致**——健康分、HTML 报告、Taoswap 源、README、代码、测试、
examples 都已在公开仓，不用重推。两边 SHA 历史不同是因为公开仓是网页上传建的，
内容层面本地只领先下面这些文件。

## 待推送文件（共 10 个，逐个上传/覆盖即可）

| # | 路径 | 状态 | 说明 |
|---|---|---|---|
| 1 | `.gitignore` | 公开仓缺失 | 本地自 `f849f8f` 起就有，网页上传时漏了 |
| 2 | `docs/demo-script.md` | 覆盖更新 | 新增健康分 67.2/C + HTML 段、11 测试命令（`5e2c9b4`） |
| 3 | `docs/pitch.md` | 覆盖更新 | 修旧数字 7→11 tests，补健康分/HTML/Taoswap 证据（`5e2c9b4`） |
| 4 | `docs/recording-prep.md` | 新增 | 录制准备清单（`5e2c9b4`） |
| 5 | `docs/push-checklist.md` | 新增 | 本清单 |
| 6 | `demo-kit/recording-script.md` | 新增 | ≤3 分钟分镜+旁白要点 |
| 7 | `demo-kit/commands.sh` | 新增 | 演示命令清单，逐条实跑验证 |
| 8 | `demo-kit/report.html` | 新增 | 预生成 HTML 看板（health 67.2/100 grade C） |
| 9 | `demo-kit/screenshots/html-report.png` | 新增 | HTML 报告截图（健康分 67/100 grade C） |
| 10 | `demo-kit/screenshots/terminal-attacks-health.png` | 新增 | 终端攻击表+健康分画面 |

## 本地提交历史（供推送时对照）

- `5e2c9b4` Demo kit + recording prep, pitch evidence refresh
- `16d0d54` Add health score, HTML dashboard, Taoswap backup source（内容已在公开仓）
- `cd31ae9` Fix live scan for bittensor SDK 11, add CI gates, judge-path docs（同上）
- `f849f8f` Add .gitignore, drop pycache（.gitignore 待推，见上表 #1）
- `09ba231` Subnet Red-Team Toolkit: adversarial incentive simulation + metagraph anomaly scanning

## 推送后验收

- [ ] 公开仓文件数 22 → 30（新增 8：.gitignore、recording-prep、push-checklist、demo-kit 5 个）
- [ ] docs/demo-script.md 含「67.2/100 (grade C)」段
- [ ] docs/pitch.md 含「11 tests」
- [ ] demo-kit/screenshots 两张图能在网页打开
