# Onboarding: the first-run interview

Run this the first time the skill is used in a workspace, and again only when the
user says the scope changed. Distinguish "first run" from "a later round": if
`<root>/.workbuddy/pr-hunter/config.json` exists, the interview is already done —
go straight to the round procedure in SKILL.md and do not re-ask.

## How to ask

- Ask in plain language, at most four questions per batch, two batches maximum.
  Use a multiple-choice widget when the options are genuinely exclusive; use free
  text when the answer is a list (repos, forbidden areas).
- State a recommended default for every question, so the user can answer "都按你说的来".
- Do not ask what can be detected: the GitHub login comes from `gh api user`, the
  `gh` binary from `PATH`, the branch/base rules from the target repo itself.
- Never start scanning before the answers are in. A watchlist the user did not
  agree to is the fastest way to get the account into a repo it should not touch.

## Batch 1 — scope

1. **管哪些仓库？** 三个选项，任选或混答：
   - 只盯自己已经开的 PR / issue（不主动找新活）；
   - 自己开的 + 一份指定的"候选仓库清单"（用户给 owner/repo 列表）；
   - 自己开的 + 让 Agent 自己发现候选仓库（此时必须先出建议表再问要不要入册，不能自行加）。
   推荐：第二档。第三档只在用户明确说"帮我找新仓库"时启用。
2. **哪些仓库/领域永久不碰？** 让用户给黑名单（写进 `blacklist`）。同时问一句是否
   有行业禁区（例如支付、风控、金融、医疗），这类缺陷即便看懂了也不接手。
3. **每轮跑多勤？** 推荐 3 小时；给出 1 / 3 / 12 小时的选项并说明代价：越勤越费额度，
   但每一轮都只花两次搜索调用，真正的成本在"有新东西时"的深挖。
4. **报告用中文还是英文？** 默认跟随用户当前会话语言。

## Batch 2 — autonomy (the one that matters)

5. **允许我做到哪一步？** 四档，必须让用户显式选，不能默认最高档：

   | 档位 | Agent 会做 | Agent 不会做 |
   | --- | --- | --- |
   | `observe` | 读 issue / PR / CI / 代码，汇报 | 改任何文件，发任何评论 |
   | `propose` | 上面全部 + 手写诊断与修法方案 | 改代码，推分支，公开发言 |
   | `branch` | 上面全部 + 本地分支修好并验证 | push，开 PR，发评论 |
   | `submit` | 上面全部 + 推分支、开 PR、回 review | 账号级不可逆操作（见下） |

   推荐：`propose`。`submit` 只给已经连续几轮判断准确、且用户明确说"不用每件事都问我"的场景。

6. **公开说话的口径？** 需要确认两件事：
   - 评论/PR 里是否允许出现"AI 参与"的表述（有些仓库政策要求声明，有些仓库禁止 AI 贡献，
     两件事冲突时以仓库政策为准，政策禁止就整仓零动作）；
   - 署名与责任人写谁（有的用户要求写本人、团队名或组织名）。

7. **自动化方式？** 定时任务（推荐，跑上面那个间隔）还是用户手动喊一声。定时任务要
   用户明确同意后再建，且要说明"每轮都会读本地笔记、会消耗额度"。

## After the answers

```bash
python scripts/setup.py --mode propose --watchlist owner/repo,owner/repo2 \
  --blacklist owner/repo3 --cadence-hours 3
python scripts/sentinel.py --full --save    # 建立基线，顺便验证 gh 可用
python scripts/radar.py --full --save
python scripts/budget.py
```

`setup.py` prints the detected login and the `gh auth` state; relay those two lines
verbatim — they are the cheapest way for the user to spot a broken environment
before it wastes a whole round.

## First-run briefing (hand this to the user, in their words, once)

Eight lines, plain language, no jargon. Do not pad it into a document.

- 我会按你选的档位工作，档位随时能改，改一句就行。
- **公开动作发出去就收不回**：开 PR、发评论会被别人看到、被搜索引擎收录，改过也会留历史。
- **有 AI 使用政策的仓库我一律不碰**，连"解释一下""道个歉"都不发——那种仓库里说话的资格
  本身就不存在，不是措辞问题。
- **同一个仓库同时只挂一个 PR**。刷量是维护者最反感的行为，也会连累后面所有 PR。
- **签 CLA、合并别人 PR、改仓库设置这些账号级操作我不做**，会留给你。
- **我的判断会出错**：CI 红了可能不是我们的改动导致的，issue 可能已经有人在修，维护者
  可能已经自己改完了。所以我会先查证据再动手，查不到证据就说查不到。
- **我会在本地记笔记**（记哪条规则被验证、哪条被推翻），只存在你机器上，不上传。
- 报告我会说人话：先告诉你有几件事、要不要你出手，再给细节。

Then ask one closing question: 「现在这个范围可以开工吗？还是先只跑一轮看看输出？」 — the
second option is a real option and often the right one.
