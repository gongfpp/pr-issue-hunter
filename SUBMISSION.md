# 作品说明

## 一句话

一个长期轮转的开源贡献巡检技能：盯自己提交的 PR / issue 有没有人回复、CI 有没有变红，
同时从一批关注仓库里挑出可修的缺陷，并判断这条活到底能不能接。

## 适用场景

- 手上有几个在别人仓库里挂着的 PR，想知道有没有人 review、CI 是不是变红了。
- 想持续参与开源，但每天翻十几个仓库找可修的 bug 成本太高。
- 找到了候选缺陷，但不确定这个仓库欢不欢迎外部 PR、这条活是不是已经有人在修。

## 使用方法

首次使用是四步访谈（环境体检 → 范围/动作/确认门 → 定时 → 其他偏好），完成后才建基线：

```bash
python3 scripts/setup.py --check
python3 scripts/setup.py --mode branch --confirm ask \
  --sources own,watchlist_issues --actions fix_existing_issue \
  --watchlist owner/repo1,owner/repo2
python3 scripts/sentinel.py --full --save
python3 scripts/radar.py --full --save

# 每轮
python3 scripts/budget.py            # 笔记体积体检
python3 scripts/sentinel.py --save   # 我自己的 PR / issue 有没有动静
python3 scripts/radar.py --save      # 关注仓库有没有新建 issue
```

工作区默认 `~/.pr-hunter/`（`--root` 或 `$PR_HUNTER_ROOT` 可改）。
`sentinel.py` / `radar.py` 都只做一件事：把远端当前状态和本地快照做 diff，只报变化。
没变化就 `exit 0`，这一轮直接结束。`--full --save` 重建基线。

`mode` 分四档（`observe` / `propose` / `branch` / `submit`，默认 `branch`），
`confirm` 默认 `ask`（每次公开动作前确认），`confirm=auto` 只在 `mode=submit` 且用户明确同意时生效；
**第一轮固定只读**，只出报告，不推分支、不评论、不开 PR。

## 演示截图

![实际运行输出：第一轮建立基线列出 73 条 open issue，第二轮 NO_CHANGE 直接收工，体检显示笔记 299 B 远低于上限](assets/screenshot-rounds.png)

真实运行输出，关注 `astral-sh/uv` 与 `pallets/flask` 两个仓库：第一轮建基线，
第二轮没有任何变化直接收工——这正是绝大多数轮次应有的样子。

# 设计说明

## 解决什么问题

手工盯开源贡献有三件苦差：翻几十个仓库看有没有新 bug、判断这个 bug 是不是已经有人在修、
判断这个仓库欢不欢迎外部 PR。第三件最容易翻车——发错仓库不只是浪费一个 PR，
可能直接违反对方的 AI 使用政策，而这类政策通常写在 `CONTRIBUTING.md` 链接出去的
另一个文件里。

## 创新点

**1. 把"有没有事"做成两次 API 调用。**
传统做法是每轮把几十个仓库的 issue 全拉一遍。这里改成「远端当前状态 vs 本地快照」的 diff，
`updated_at` 一次覆盖评论 / 评审 / push / CI 完成四类事件。无事发生的轮次成本接近零，
因此可以把频率提上去，而不必担心额度和限流。

**2. 判断力写进文件，不写进模型。**
准入的五道闸门、硬红线、以及一份"踩过的坑"清单（快照洞长得跟机会一模一样、
分页边界抖动、自己把自己叫醒、报告人版本早于修复、维护者开始动手就停手）都落成可审计的
Markdown。规则可被复查、可被推翻、可被迁移，而不是散落在一次性的对话里。

**3. 权限四档 + 每步确认，默认保守。**
`observe` 只读 / `propose` 出方案 / `branch` 本地修 / `submit` 自动开 PR。
公开发言是不可撤销的动作，所以默认 `branch + confirm=ask`，首轮固定只读，每次公开动作前先确认；
只有在用户显式选择 `submit` 且允许 `auto` 时才会自动发。
同一条纪律覆盖"回一句解释"——在有 AI 使用条款的仓库里，解释也不发。

**4. 上下文体积当成硬约束。**
长期运行的巡检会不断往笔记里堆"新经验"，最后规则被埋掉、每轮都变贵。
所以把笔记体积做成每轮第一步的体检，超限时把明细搬进附录、主文件只留判据和指针，
并且明确禁止为了达标删条目。
