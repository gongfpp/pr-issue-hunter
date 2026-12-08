---
name: pr-issue-hunter
description: 定时巡检自己提交的 GitHub PR/issue 是否有人回复、CI 是否变红，同时从关注的开源仓库里筛选可修的缺陷并判断能不能接。含两个变更检测脚本（足迹哨兵、机会雷达）、仓库准入闸门、判定陷阱手册与上报口径。首次使用会先问清扫描范围与自动化档位（只读/出方案/本地修/自动提 PR），再给用户一份大白话的注意事项。当用户提到「刷 issue」「巡检我的 PR」「找能贡献的开源项目」「自动盯 PR 有没有人回」「开源贡献雷达」时使用。
agent_created: true
version: 1.0.0
---

# PR / issue hunter

一个长期轮转的开源贡献巡检：先花两次搜索调用确认"有没有事"，再只为真正变化的东西付成本。目标是**少做无效动作**——大多数轮次本来就该无事收工。

工作区固定为 `<root>/.workbuddy/pr-hunter/`（`root` = `$PR_HUNTER_ROOT`，否则当前目录）：`config.json`、`state/`（快照）、`reports/`、笔记文件。

## 首次使用：先访谈，别先扫

`config.json` 不存在 = 没访谈过。按 `references/onboarding.md` 走：

1. 问清范围（只盯自己的、还是一份关注仓库清单、还是要我找仓库）与禁区（黑名单）。
2. 问清自动化档位，四档必须由用户显式选择，不许默认最高档：
   `observe` 只读 → `propose` 出诊断方案 → `branch` 本地修好但不推 → `submit` 自动开 PR 并发评论。
3. 落盘并验环境：

```bash
python scripts/setup.py --mode <mode> --watchlist owner/repo,owner/repo2 --blacklist owner/repo3 --cadence-hours 3
python scripts/sentinel.py --full --save
python scripts/radar.py --full --save
python scripts/budget.py
```

`setup.py` 会打印识别到的 GitHub 账号与 `gh auth` 状态，原话转给用户——这是最便宜的环境排错。改配置就用同一个脚本（只合并你给的字段，不动其他）；`--reset` 才会回到默认值。`gh` 不在 `PATH` 时用 `GH_BIN` 指全路径，四个脚本都认这个变量。

4. 交给用户那份**一次性须知**（`references/onboarding.md` 末尾八条，用大白话说：公开动作不可撤回、有 AI 条款的仓库零发声、同仓库只挂一个 PR、账号级操作归用户、我的判断会出错、笔记只在本地）。别包装成文档，八行说完。

访谈结束再开工。用户没批准过仓库清单就不要扫。

**如果这次是被定时任务唤醒、没有活人可以问**：配置缺失就停下，输出"未完成首次访谈，缺 config.json"然后结束这一轮，不要自己编一份范围。

## 每轮流程

### 0. 体检笔记体积

```bash
python scripts/budget.py
```

`BUDGET_OVER`（exit 1）时先压缩笔记再干活：把明细搬进 `NOTES-appendix.md`，主文件只留判据 + 一行指针。**搬移，不删除**；没有备份不动手；压不下去就报"超限 N B，需人工决断"。规则库的价值在于能被读到，不在于记得全。

### 1. 足迹哨兵：我自己开的东西有没有动静

```bash
python scripts/sentinel.py --save
```

- exit 0 `NO_CHANGE` → 我这侧没事。
- exit 3 `CHANGED` → 只处理它列出的条目。`+` 新开、`-` 已关/已合、`~` 有更新（评论、评审、push、CI 完成都算，`updated_at` 已覆盖，不必为"确认一下"再拉一遍）。
- exit 1 `SENTINEL_FAILED` → 退回手动 `gh api --method GET search/issues`。

**`~` 先判自激**：head 是否就是我上次推的提交、最新评论人是不是我。两者都满足就是自己把自己叫醒了，别再拉 CI。

### 2. 机会雷达：关注仓库有没有新 issue

```bash
python scripts/radar.py --save
```

- exit 0 → 这侧没事；exit 3 → 只处理 `+` 列出的新建 issue。
- 我方在该仓已有 open PR 的会被自动跳过（同仓一个 PR 是硬规则，那种 issue 注定白判）。
- 输出里整批 `created_at` 都早于今天 = 快照洞或分页边界抖动，按基线处理，不读不核。判据见 `references/judgment.md`。

两侧都 exit 0 ⇒ 本轮结束：回复十行以内（在途数量、两侧无变化、公开动作「无」），不写报告文件，笔记只加一行。

### 3. 修我自己的 PR（有 `~` 时）

1. 逐个 job 看结论，失败 job 必须拉到具体文件与报错行。
2. 与基线分支跑同一 job 对照，判定这个红是不是我的（比 job 名 + 比报错行）。
3. 新增的 review / review comment（人写的和机器人写的都算）逐条判有效/无效，有效的立刻改代码。
4. 查冲突与 base 漂移；查维护者是否要信息、是否已有人接手、是否指出我违反了仓库规则（若是，该仓库本轮停止一切发声，先报告）。
5. **发现自己的缺陷（召回回归、过度拒绝、断言不成立、CI 因我方代码红）⇒ 立即修 → 验证 → push → 回对应线程 → 更新 PR 正文。** 这是本技能最优先的产出。

细节：`references/ci-and-git.md`（判红归因、`cancelled` 的两种来源、`action_required`、假合并、hook 连带改动、`--force-with-lease` stale）。

### 4. 判新 issue（有 `+` 时）

按序做完，缺一步就会开重复 PR：

1. 标题/标签粗筛掉明显不可做的（功能请求、纯文案、账户或付费投诉、插件与主题仓库的问题）。
2. 读全文 + **全部**评论（不截断），确认缺陷在默认分支当前代码里仍然存在，给出文件与行号。
3. 三层判空：timeline `cross-referenced` → 关键词反查 → `pulls?state=open` 逐个比 files。
4. 过准入闸门与红线：`references/gates.md`。

结案必须给具体依据（缺哪台设备、哪个平台、哪条不可测路径、维护者拒绝的原话）。「作者自己会改」「维护者不让外部提」「我处理不了」都不算依据。

### 5. 档位边界

| 档位 | 允许 | 不允许 |
| --- | --- | --- |
| `observe` | 读一切，汇报 | 改文件、发评论 |
| `propose` | + 写诊断与修法 | 改代码、推分支、公开发言 |
| `branch` | + 本地分支修好并验证 | push、开 PR、发评论 |
| `submit` | + push、开 PR、回 review | 签 CLA、关/合并别人的 PR、改仓库设置 |

**回复本身也是公开发言。** 政策禁止 AI 参与的仓库里，解释、道歉、答疑一律不发。
**不确定就不做**，写成"待用户决定"，不要替用户赌账号。

## 自动化

档位与间隔确认后再建定时任务，prompt 里只写任务本身（不含间隔与工作目录），并要求每轮：体检 → 两雷达 → 只处理变化项 → 大白话汇报。用户没明确要求定时就不要建。

## 笔记

`NOTES.md` 记两类东西：**被验证过的判据**（一行判据 + 一个实例日期）和**被推翻的前提**（原来以为 X，实测是 Y）。写前先查是否已有等效条目——多数"新经验"是旧规则换个说法，那就补个日期，不要新开一条。仓库政策结论（读了哪个文件、原文哪句）也记在这里，下一轮不用重读。

## 汇报

口径与两种模板见 `references/reporting.md`。三条硬要求：先给数量与是否需要用户出手；把状态翻译成后果而不是贴状态码；公开动作即使为零也要单独一行写明。

## 文件

- `scripts/setup.py` — 建/改工作区配置，探测账号与 `gh` 状态。
- `scripts/sentinel.py` — 我的 open PR + open issue 变更检测（`--full --save` 重建基线）。
- `scripts/radar.py` — 关注仓库的 open issue 新建检测（`--touched` 才看老 issue 的评论，`--full --save` 重建基线）。
- `scripts/budget.py` — 笔记体积体检，列出最大章节便于搬移。
- `references/onboarding.md` — 访谈问题、档位定义、首次须知。
- `references/gates.md` — 准入五闸门 + 硬红线 + 清单维护规则。
- `references/judgment.md` — 判读陷阱库（快照洞、边界抖动、自激、版本先于代码、维护者接手等）。
- `references/ci-and-git.md` — CI 归因与 git 安全。
- `references/reporting.md` — 汇报口径与两种轮次模板。
