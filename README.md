<img src="assets/icon.png" alt="pr-issue-hunter 图标：深色圆角方块上的雷达弧线与扫描指针" width="96" height="96" align="left" hspace="16" vspace="4">

# pr-issue-hunter

一个长期轮转的开源贡献巡检技能：盯自己提交的 PR / issue 有没有人回复、CI 有没有变红，
同时从一批关注仓库里挑出可修的缺陷，并判断这条活到底能不能接。

它的设计目标是**少做无效动作**——大多数轮次本来就该无事收工，两分钟结束，不烧额度。

<br clear="left">

![实际运行输出：第一轮建立基线列出 73 条 open issue，第二轮 NO_CHANGE 直接收工，体检显示笔记 299 B 远低于上限](assets/screenshot-rounds.png)

上图是真实运行输出（关注 `astral-sh/uv` 与 `pallets/flask` 两个仓库）：第一轮建基线，
第二轮没有任何变化，直接 `NO_CHANGE` 收工——这正是绝大多数轮次应有的样子。

## 它解决什么问题

手工盯开源贡献有三件苦差：翻几十个仓库看有没有新 bug、判断这个 bug 是不是已经有人在修、
判断这个仓库欢不欢迎外部 PR。第三件最容易翻车——发错仓库不只是浪费一个 PR，可能直接违反
对方的 AI 使用政策。

这个技能把三件事拆开：**变化检测交给脚本**（便宜、确定），**判断交给一套写死的闸门和陷阱清单**
（可复用、可审计），**发言权交给用户**（四档权限，默认只出方案）。

## 安装

作为一个技能放进 `~/.workbuddy/skills/`（用户级，跨工作区生效）：

```bash
git clone https://github.com/<you>/pr-issue-hunter ~/.workbuddy/skills/pr-issue-hunter
```

依赖：Python 3.10+、`gh` CLI 且已 `gh auth login`。`gh` 不在 `PATH` 时用 `GH_BIN` 指全路径。

## 首次使用：先访谈，不会先开扫

第一次运行时还没有配置文件，技能会先问两组问题（最多八个），问完再动手：

1. **范围**——只盯自己开的 PR/issue，还是加一份关注仓库清单，还是要它帮你找仓库；
   哪些仓库或领域永久不碰；每轮多久跑一次。
2. **权限**——四档必须显式选择：

   | 档位 | 会做 | 不会做 |
   | --- | --- | --- |
   | `observe` | 读 issue / PR / CI / 代码，汇报 | 改文件，发评论 |
   | `propose` | 上面全部 + 写诊断与修法方案（默认） | 改代码，推分支，公开发言 |
   | `branch` | 上面全部 + 本地分支修好并验证 | push，开 PR，发评论 |
   | `submit` | 上面全部 + 推分支、开 PR、回 review | 签 CLA、关/合并别人的 PR、改仓库设置 |

问完会给一份八行的大白话须知：公开动作发出去收不回、有 AI 使用政策的仓库一个字都不发、
同一个仓库只挂一个 PR、账号级操作归你、判断会出错所以先查证据、笔记只存本地。

如果这轮是被定时任务唤醒、没有活人可以问，配置缺失就直接报「未完成首次访谈」并停下，
不会自己编一份范围。

## 每轮怎么跑

```bash
python scripts/budget.py            # 笔记体积体检，超限先压缩再干活
python scripts/sentinel.py --save   # 我自己的 open PR / issue 有没有动静
python scripts/radar.py --save      # 关注仓库有没有新建 issue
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
  加六条硬红线：同仓只挂一个 PR、纯文案不提 PR、可复现性先于可行性、安全类只走私密通道、
  账号级操作归用户、不确定就不做。
- **`judgment.md`** — 判读陷阱：快照洞长得跟机会一模一样、分页边界抖动、自己把自己叫醒、
  报告人版本早于修复、维护者开始动手就停手、一个布尔值解释不了原因。
- **`ci-and-git.md`** — CI 归因（`cancelled` 的两种来源、`action_required` 门禁）与 git 安全
  （假合并、`--force-with-lease` stale、hook 连带改动无关文件）。
- **`reporting.md`** — 汇报口径：先给数量与是否需要你出手，把状态翻成后果而不是贴状态码，
  公开动作为零也要单独一行写明。

## 文件

```
SKILL.md                 技能主流程（首次访谈 → 每轮流程 → 档位边界）
scripts/setup.py         建/改配置，探测 gh 账号与登录状态
scripts/sentinel.py      我的 open PR + issue 变更检测
scripts/radar.py         关注仓库的新建 issue 检测
scripts/budget.py        笔记体积体检，列出最大章节便于搬移
references/onboarding.md 访谈题、档位定义、首次须知
references/gates.md      准入闸门与红线
references/judgment.md   判读陷阱库
references/ci-and-git.md CI 归因与 git 安全
references/reporting.md  汇报口径与模板
assets/config.template.json  配置模板
SUBMISSION.md            作品说明与设计说明（投稿/上架用）
assets/icon.svg             图标源文件（README 用的是 icon.png）
```

工作区固定在 `<root>/.workbuddy/pr-hunter/`：`config.json`、`state/`（快照）、`notes`。

## 边界

- 不做账号级不可逆操作：签 CLA、合并别人 PR、改仓库设置。
- 不把「别人同类 PR 被合了」当准入证据——那是另一个账号过了另一道门。
- 不为了变绿删检查，不 force-push 只为改一句 commit 说明。
- 判断不了就写「待你决定」，不替你赌账号。

## License

MIT
