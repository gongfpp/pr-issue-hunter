<img src="assets/icon.png" alt="pr-issue-hunter 图标：深色圆角方块上的雷达弧线与扫描指针" width="96" height="96" align="left" hspace="16" vspace="4">

# pr-issue-hunter

一个长期轮转的开源贡献巡检技能：盯自己提交的 PR / issue 有没有人回复、CI 有没有变红，
同时从一批关注仓库里挑出可修的缺陷，并判断这条活到底能不能接。

它的设计目标是**少做无效动作**——大多数轮次本来就该无事收工，两分钟结束，不烧额度。

已发布到 [SkillHub](https://skillhub.cn/skills/pr-issue-hunter)（`@user_c0ed1afc/pr-issue-hunter`），也可以在 [Releases](https://github.com/gongfpp/pr-issue-hunter/releases) 下载打包好的 zip。

<br clear="left">

<p align="center">
  <a href="https://linux.do" title="LINUX DO 社区"><img src="https://img.shields.io/badge/LINUX-DO-FFB003.svg?logo=data:image/svg%2bxml;base64,DQo8c3ZnIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyIgd2lkdGg9IjEwMCIgaGVpZ2h0PSIxMDAiPjxwYXRoIGQ9Ik00Ni44Mi0uMDU1aDYuMjVxMjMuOTY5IDIuMDYyIDM4IDIxLjQyNmM1LjI1OCA3LjY3NiA4LjIxNSAxNi4xNTYgOC44NzUgMjUuNDV2Ni4yNXEtMi4wNjQgMjMuOTY4LTIxLjQzIDM4LTExLjUxMiA3Ljg4NS0yNS40NDUgOC44NzRoLTYuMjVxLTIzLjk3LTIuMDY0LTM4LjAwNC0yMS40M1EuOTcxIDY3LjA1Ni0uMDU0IDUzLjE4di02LjQ3M0MxLjM2MiAzMC43ODEgOC41MDMgMTguMTQ4IDIxLjM3IDguODE3IDI5LjA0NyAzLjU2MiAzNy41MjcuNjA0IDQ2LjgyMS0uMDU2IiBzdHlsZT0ic3Ryb2tlOm5vbmU7ZmlsbC1ydWxlOmV2ZW5vZGQ7ZmlsbDojZWNlY2VjO2ZpbGwtb3BhY2l0eToxIi8+PHBhdGggZD0iTTQ3LjI2NiAyLjk1N3EyMi41My0uNjUgMzcuNzc3IDE1LjczOGE0OS43IDQ5LjcgMCAwIDEgNi44NjcgMTAuMTU3cS00MS45NjQuMjIyLTgzLjkzIDAgOS43NS0xOC42MTYgMzAuMDI0LTI0LjM4N2E2MSA2MSAwIDAgMSA5LjI2Mi0xLjUwOCIgc3R5bGU9InN0cm9rZTpub25lO2ZpbGwtcnVsZTpldmVub2RkO2ZpbGw6IzE5MTkxOTtmaWxsLW9wYWNpdHk6MSIvPjxwYXRoIGQ9Ik03Ljk4IDcwLjkyNmMyNy45NzctLjAzNSA1NS45NTQgMCA4My45My4xMTNRODMuNDI2IDg3LjQ3MyA2Ni4xMyA5NC4wODZxLTE4LjgxIDYuNTQ0LTM2LjgzMi0xLjg5OC0xNC4yMDMtNy4wOS0yMS4zMTctMjEuMjYyIiBzdHlsZT0ic3Ryb2tlOm5vbmU7ZmlsbC1ydWxlOmV2ZW5vZGQ7ZmlsbDojZjlhZjAwO2ZpbGwtb3BhY2l0eToxIi8+PC9zdmc+" alt="LINUX DO 社区" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/gongfpp/pr-issue-hunter?label=License" alt="License" /></a>
  <a href="https://github.com/gongfpp/pr-issue-hunter/releases/latest"><img src="https://img.shields.io/github/v/release/gongfpp/pr-issue-hunter?label=Release" alt="Latest release" /></a>
</p>

![实际运行输出：第一轮建立基线列出 73 条 open issue，第二轮 NO_CHANGE 直接收工，体检显示笔记 299 B 远低于上限](assets/screenshot-rounds.png)

上图是真实运行输出（关注 `astral-sh/uv` 与 `pallets/flask` 两个仓库）：第一轮建基线，
第二轮没有任何变化，直接 `NO_CHANGE` 收工——这正是绝大多数轮次应有的样子。

## 它解决什么问题

手工盯开源贡献有三件苦差：翻几十个仓库看有没有新 bug、判断这个 bug 是不是已经有人在修、
判断这个仓库欢不欢迎外部 PR。第三件最容易翻车——发错仓库不只是浪费一个 PR，可能直接违反
对方的 AI 使用政策。

这个技能把三件事拆开：**变化检测交给脚本**（便宜、确定），**判断交给一套写死的闸门和陷阱清单**
（可复用、可审计），**发言权交给用户**（四档权限 + 每次公开动作确认，首轮固定只读）。

## 安装

作为一个技能放进 `~/.workbuddy/skills/`（用户级，跨工作区生效）：

```bash
git clone https://github.com/gongfpp/pr-issue-hunter ~/.workbuddy/skills/pr-issue-hunter
```

或者下载 [Releases](https://github.com/gongfpp/pr-issue-hunter/releases/latest) 里的 `pr-issue-hunter.zip`，解压后把 `pr-issue-hunter/` 放到 `~/.workbuddy/skills/`。

依赖：Python 3.10+、`gh` CLI 且已 `gh auth login`（需要 `repo` scope）、`git`。
`gh` 不在 `PATH` 时用 `GH_BIN` 指全路径。工作区默认 `~/.pr-hunter/`，可用 `--root` 或
`$PR_HUNTER_ROOT` 改；技能不会把状态写进你当前打开的项目仓库。

## 首次使用：四步访谈，不会先开扫

第一次运行时还没有 `config.json`，技能会严格按四步访谈走，每步完成再进下一步：

1. **环境体检**——先跑 `python3 scripts/setup.py --check`，把 `gh` 版本、登录账号、token
   scopes、search 配额、`git` 与 `user.name` / `user.email` 原样给你看。缺 `gh` 或未登录
   就直接停下给安装 / 登录命令，不降级成手动搜索。工作邮箱会单独提醒（公开 commit 会永久带着它）。
2. **范围、动作与确认门**——问清工作来源（`own` 自己的 PR/issue、`watchlist_issues`
   关注仓库新 issue、`code_hunting` 自己看代码找 bug），动作偏好（修已有 issue 开 PR、
   自己开 issue、两者同发），仓库清单和行业禁区；再单独选能力档位 `mode` 与确认门 `confirm`。
   **仓库的 AI 政策不问用户**——那是技能读 `AGENTS.md` / `CONTRIBUTING.md` 判定的事实。
   仓库要求披露 AI 参与时，只问偏好：照披露（默认）还是放弃该仓库。
3. **定时**——默认 12 小时一轮，也可以 3 小时 / 24 小时。只有你明确同意后才创建宿主定时任务；
   宿主没有定时能力就给 cron / systemd timer / GitHub Actions 片段，不假装已经建好。
4. **其他**——报告语言（默认中文）、工作区位置（默认 `~/.pr-hunter`）、公开动作用谁的账号，
   再给一份八行大白话须知：公开动作发出去收不回、有 AI 使用政策的仓库一个字都不发、
   同一个仓库只挂一个 PR、签 CLA / 合并别人 PR / 改仓库设置归你、判断会出错所以先查证据、
   笔记只存在本地。

访谈答案落盘后才建基线：

```bash
python3 scripts/setup.py --mode branch --confirm ask \
  --sources own,watchlist_issues --actions fix_existing_issue \
  --watchlist owner/repo,owner/repo2 --blacklist owner/repo3 \
  --avoid-industries finance,payment --cadence-hours 12 \
  --disclosure disclose --language zh
python3 scripts/sentinel.py --full --save    # 基线，同时验证 gh 真能用
python3 scripts/radar.py --full --save
python3 scripts/budget.py
```

**第一轮固定只读**（不管选了哪个档位）：不推分支、不发评论、不开 PR，只把真实输出整理成报告给你看；
你确认后再按所选档位开工，并运行 `python3 scripts/setup.py --mark-first-round-done`。
如果这轮是被定时任务唤醒、没有活人可以问，而 `config.json` 还不存在，就输出
「未完成首次访谈，缺 config.json」后停下，不会自己编一份范围。

### 档位与确认门

`mode` 定义能力上限，`confirm` 定义每个公开动作前要不要问，两者相互独立：

| `mode` | 会做 | 不会做 |
| --- | --- | --- |
| `observe` | 读 issue / PR / CI / 代码，汇报 | 改文件，发评论，开 PR |
| `propose` | 上面全部 + 写诊断与修法方案 | 改代码，推分支，公开发言 |
| `branch`（默认） | 上面全部 + 本地分支修好并验证 | 未经确认 push、开 PR、发评论 |
| `submit` | 上面全部 + push、开 PR、回 review | 签 CLA、关/合并别人的 PR、改仓库设置 |

- `confirm=ask`（默认）：每次 push / 评论 / 开 PR 前先给你看「要做什么 + 证据」，得到同意才发。
- `confirm=auto`：过完闸门自动发；只在 `mode=submit` 且你明确同意后才生效。
- 即使 `mode=submit`，首轮也只读；签 CLA、合并 / 关闭别人的 PR、改仓库设置始终留给用户。

可改的偏好也在 `config.json`（`preferences`）：是否接纯文案 / 翻译 PR（默认关）、
是否要求本机复现（默认开）、同仓最多几个 open PR（默认 1）、笔记主文件上限（默认 12288 B）。

## 每轮怎么跑

```bash
python3 scripts/budget.py            # 笔记体积体检，超限先压缩再干活
python3 scripts/sentinel.py --save   # 我自己的 open PR / issue 有没有动静
python3 scripts/radar.py --save      # 关注仓库有没有新建 issue
```

两个雷达都是「先 diff 本地快照，只报变化」：

| 退出码 | 哨兵 | 雷达 |
| --- | --- | --- |
| `0` | 没变化，收工 | 没变化，或只有评论噪音 |
| `3` | 有新开 / 已关 / 有更新，只处理列出的条目 | 有新建 issue |
| `1` | 调用失败，退回手动 `gh api` | 扫描失败，退回手动 |

`--full --save` 重建基线。`radar.py --touched` 才看老 issue 的新评论（默认不看，活跃仓库噪音太大）。

## 判断依据

判断这一半不在脚本里，在 `references/`：

- **`gates.md`** — 准入五道闸门：读政策原文 → 有无 AI 条款 → 维护者是否接受外部 PR →
  活是不是已经被占了（timeline / 关键词 / open PR 三层反查）→ 报告人是否已经自己动手。
  加硬红线：同仓只挂一个 PR、纯文案不提 PR、可复现性先于可行性、安全类只走私密通道、
  账号级操作归用户、不确定就不做；另含 DCO 与 issue 表单限制等仓库级硬要求。
- **`judgment.md`** — 判读陷阱：快照洞长得跟机会一模一样、分页边界抖动、自己把自己叫醒、
  报告人版本早于修复、维护者开始动手就停手、一个布尔值解释不了原因。
- **`ci-and-git.md`** — CI 归因（`cancelled` 的两种来源、`action_required` 门禁）与 git 安全
  （假合并、`--force-with-lease` stale、hook 连带改动无关文件）。
- **`reporting.md`** — 汇报口径：首行固定写公开动作结果，先给数量与是否需要你出手，
  把状态翻成后果而不是贴状态码，公开动作为零也要单独一行写明。

## 文件

```
SKILL.md                 技能主流程（四步首次访谈 → 每轮流程 → 档位与确认门）
scripts/setup.py         环境体检（--check）、建/改配置
scripts/sentinel.py      我的 open PR + issue 变更检测
scripts/radar.py         关注仓库的新建 issue 检测
scripts/budget.py        笔记体积体检，列出最大章节便于搬移
references/onboarding.md 四步访谈问题、档位定义、首次须知
references/gates.md      准入闸门、红线、偏好与仓库规则
references/judgment.md   判读陷阱库
references/ci-and-git.md CI 归因与 git 安全
references/reporting.md  汇报口径与模板
assets/config.template.json  配置模板
SUBMISSION.md            作品说明与设计说明（投稿/上架用）
assets/icon.svg             图标源文件（README 用的是 icon.png）
```

工作区默认是 `~/.pr-hunter/`：`config.json`、`state/`（快照）、`reports/`、`NOTES.md`。

## 边界

- 不做账号级不可逆操作：签 CLA、合并别人 PR、改仓库设置。
- 不把「别人同类 PR 被合了」当准入证据——那是另一个账号过了另一道门。
- 不为了变绿删检查，不 force-push 只为改一句 commit 说明。
- 判断不了就写「待你决定」，不替你赌账号。

## License

MIT
