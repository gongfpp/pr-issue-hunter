---
name: pr-issue-hunter
description: 定时巡检自己提交的 GitHub PR/issue 是否有人回复、CI 是否变红，同时从关注的开源仓库里筛选可修的缺陷并判断能不能接。含两个变更检测脚本（足迹哨兵、机会雷达）、仓库准入闸门、判定陷阱手册与上报口径。首次使用按四步访谈：先接 GitHub 与环境，再定扫描范围与动作偏好（来源、黑名单、要不要问用户再公开），然后定时设置，最后给一份大白话的注意事项；首轮固定只读。当用户提到「刷 issue」「巡检我的 PR」「找能贡献的开源项目」「自动盯 PR 有没有人回」「开源贡献雷达」时使用。
agent_created: true
version: 1.1.0
---

# PR / issue hunter

一个长期轮转的开源贡献巡检：先花两次搜索调用确认"有没有事"，再只为真正变化的东西付成本。目标是**少做无效动作**——大多数轮次本来就该无事收工。

工作区默认 `~/.pr-hunter/`（`--root` 或 `$PR_HUNTER_ROOT` 可改）：`config.json`、`state/`（快照）、`reports/`、笔记 `NOTES.md`。**不要写进用户当前仓库。**

## 首次使用：四步访谈，别先扫

`config.json` 不存在 = 没访谈过。严格按 `references/onboarding.md` 的四步走，每步做完再进下一步：

1. **接上 GitHub 和环境。** 跑 `python3 scripts/setup.py --check`，原话转给用户。缺 `gh` 或未登录 = 停，给安装/登录命令，**不降级**成手动搜索。同时确认 git 的 `user.name`/`user.email`（不能是工作邮箱）与 push 方式（`gh auth setup-git` 或 SSH）。
2. **扫描范围与动作偏好。** 问用户三件事，**仓库的 AI 政策不要问用户**——那是技能读 `AGENTS.md`/`CONTRIBUTING.md` 判定的事实：
   - 工作来源（`source`）：`own` 只盯自己的 ／ `watchlist_issues` 盯 watchlist 新 issue ／ `code_hunting` 自己看代码找 bug。默认前两项开、第三项关。
   - 动作（`action`）：`fix_existing_issue`（已有 issue → 修 → PR，默认开）／`file_issue`（自己开 issue，默认关）／`issue_plus_pr`（同发，默认关）。
   - 确认门（`confirm`）：`ask` 每次公开动作前问（默认）／`auto` 过闸门自动发（要用户显式同意，且 `mode=submit`）。
   - 另问：黑名单 `blacklist`、行业禁区 `avoid_industries`、仓库要求披露 AI 参与时 `disclosure=disclose`（默认）还是 `skip`。
3. **定时设置。** 问频率（默认 12h，3h 是高频选项）。宿主有定时能力就建任务，prompt 只写任务本身、**不写间隔与工作目录**，并声明「config.json 存在就不要再访谈」；宿主没有就输出 cron / systemd timer / GitHub Actions 片段给用户自己挂。用户没明确要求就不建。
4. **其他确认。** 报告语言（默认中文）、工作区位置（默认 `~/.pr-hunter`）、公开动作的署名口径，然后交给用户 `references/onboarding.md` 末尾的**一次性须知**（大白话，别包装成文档）。最后问一句：先跑一轮只读看看，还是直接开工？

访谈结束前落盘并建基线：

```bash
python3 scripts/setup.py --mode branch --confirm ask \
  --sources own,watchlist_issues --actions fix_existing_issue \
  --watchlist owner/repo,owner/repo2 --blacklist owner/repo3 \
  --cadence-hours 12 --disclosure disclose
python3 scripts/sentinel.py --full --save
python3 scripts/radar.py --full --save
python3 scripts/budget.py
```

改配置用同一个 `setup.py`（只合并你给的字段，不动其他）；`--reset` 才回到默认值。`gh` 不在 `PATH` 时用 `GH_BIN` 指全路径，四个脚本都认这个变量。

**第一轮固定只读**（不管档位）：不推分支、不发评论、不开 PR，只出报告给用户看真实输出；用户确认后再按所选档位开工，并 `python3 scripts/setup.py --mark-first-round-done`。

**如果这次是被定时任务唤醒、没有活人可以问**：配置缺失就停下，输出"未完成首次访谈，缺 config.json"然后结束这一轮，不要自己编一份范围。

## 每轮流程

### 0. 体检笔记体积

```bash
python3 scripts/budget.py
```

`BUDGET_OVER`（exit 1）时先压缩笔记再干活：把明细搬进 `NOTES-appendix.md`，主文件只留判据 + 一行指针。**搬移，不删除**；没有备份不动手；压不下去就报"超限 N B，需人工决断"。规则库的价值在于能被读到，不在于记得全。

### 1. 足迹哨兵：我自己开的东西有没有动静

```bash
python3 scripts/sentinel.py --save
```

- exit 0 `NO_CHANGE` → 我这侧没事。
- exit 3 `CHANGED` → 只处理它列出的条目。`+` 新开、`-` 已关/已合、`~` 有更新（评论、评审、push、CI 完成都算，`updated_at` 已覆盖，不必为"确认一下"再拉一遍）。
- exit 1 `SENTINEL_FAILED` → 退回手动 `gh api --method GET search/issues`。

**`~` 先判自激**：head 是否就是我上次推的提交、最新评论人是不是我。两者都满足就是自己把自己叫醒了，别再拉 CI。

### 2. 机会雷达：关注仓库有没有新 issue

```bash
python3 scripts/radar.py --save
```

- exit 0 → 这侧没事；exit 3 → 只处理 `+` 列出的新建 issue。
- 我方在该仓已有 open PR 的会被自动跳过（同仓一个 PR 是硬规则，那种 issue 注定白判）。
- 输出里整批 `created_at` 都早于今天 = 快照洞或分页边界抖动，按基线处理，不读不核。判据见 `references/judgment.md`。

两侧都 exit 0 ⇒ 本轮结束：回复十行以内（首行公开动作，其次在途数量与两侧无变化），不写报告文件，笔记只加一行。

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

### 5. 档位与确认门

`mode` 是能力上限，`confirm` 是每次公开动作前要不要问，两者独立：

| `mode` | 允许 | 不允许 |
| --- | --- | --- |
| `observe` | 读一切，汇报 | 改文件、发评论 |
| `propose` | + 写诊断与修法 | 改代码、推分支、公开发言 |
| `branch` | + 本地分支修好并验证 | 推分支、开 PR、发评论（除非用户逐次批准） |
| `submit` | + push、开 PR、回 review | 签 CLA、关/合并别人的 PR、改仓库设置 |

- `confirm=ask`（默认）：任何 push / 评论 / 开 PR 之前先把「要做什么 + 证据」给用户，得到明确同意才发。
- `confirm=auto`：过完闸门自动发；只在 `mode=submit` 且用户明确选过时生效。

**回复本身也是公开发言。** 政策禁止 AI 参与的仓库里，解释、道歉、答疑一律不发。
**不确定就不做**，写成"待用户决定"，不要替用户赌账号。

## 红线与偏好（公开版边界）

**不可改的红线**（写死在 `references/gates.md`）：AI 条款禁止/模糊的仓库零公开动作；签 CLA、关/合别人 PR、改仓库设置归用户；不编造证据与测试结果；不删别人的东西；不确定就停。

**可改的偏好**（`config.json` 的 `preferences`，默认值来自作者习惯，用户可调）：不接纯文案/翻译 PR（`allow_wording_or_translation_prs`，可开）；必须本机复现（`require_local_repro`）；同仓最多几个 open PR（`max_open_prs_per_repo`，默认 1）；笔记主文件上限（`notes_cap_bytes`，默认 12288）。

## 自动化

档位与间隔确认后再建定时任务，prompt 里只写任务本身（不含间隔与工作目录），并要求每轮：体检 → 两雷达 → 只处理变化项 → 按 `references/reporting.md` 汇报。宿主没有定时能力时，给出 cron / systemd timer / GitHub Actions 的等价片段，不假装已建好。

## 笔记

`NOTES.md` 记两类东西：**被验证过的判据**（一行判据 + 一个实例日期）和**被推翻的前提**（原来以为 X，实测是 Y）。写前先查是否已有等效条目——多数"新经验"是旧规则换个说法，那就补个日期，不要新开一条。仓库政策结论（读了哪个文件、原文哪句）也记在这里，下一轮不用重读。

## 汇报

口径与模板见 `references/reporting.md`。硬要求：**首行写公开动作成果**（`HH:mm ： 本轮新PR x个`，无则 `0个`），然后才是内容；先给数量与是否需要用户出手；把状态翻译成后果而不是贴状态码；公开动作即使为零也要单独一行写明。

## 文件

- `scripts/setup.py` — 环境体检（`--check`）与建/改工作区配置。
- `scripts/sentinel.py` — 我的 open PR + open issue 变更检测（`--full --save` 重建基线）。
- `scripts/radar.py` — 关注仓库的 open issue 新建检测（`--touched` 才看老 issue 的评论，`--full --save` 重建基线）。
- `scripts/budget.py` — 笔记体积体检，列出最大章节便于搬移。
- `references/onboarding.md` — 四步访谈问题、档位与确认门定义、首次须知。
- `references/gates.md` — 准入五闸门 + 硬红线 + 偏好清单 + 清单维护规则。
- `references/judgment.md` — 判读陷阱库（快照洞、边界抖动、自激、版本先于代码、维护者接手等）。
- `references/ci-and-git.md` — CI 归因与 git 安全。
- `references/reporting.md` — 汇报口径与两种轮次模板。
