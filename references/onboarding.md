# Onboarding: the first-run interview (four steps)

Run this the first time the skill is used, and again only when the user says the
scope changed. Distinguish "first run" from "a later round": if
`<workspace>/config.json` exists (default `~/.pr-hunter/config.json`), the
interview is already done — go straight to the round procedure in SKILL.md and
do not re-ask.

## How to ask

- Ask in plain language, at most four questions per batch. Use a multiple-choice
  widget when the options are genuinely exclusive; use free text when the answer
  is a list (repos, forbidden areas).
- State a recommended default for every question, so the user can answer "都按你说的来".
- Do not ask what can be detected: the GitHub login comes from `gh api user`, the
  `gh` binary from `PATH`, the repo's AI policy from its own `AGENTS.md`/`CONTRIBUTING.md`.
- Never start scanning before the answers are in. A watchlist the user did not
  agree to is the fastest way to get the account into a repo it should not touch.
- Finish one step before starting the next. Step 1 can end the interview (no `gh`).

## Step 1 — GitHub and the environment

Run the check and relay every line verbatim — it is the cheapest way to spot a
broken setup before it wastes a round:

```bash
python3 scripts/setup.py --check
```

It reports: `gh` present and version, `gh auth status`, the resolved login,
token scopes (need `repo` to fork/push), remaining search quota, `git`, and
`git config user.name` / `user.email` / credential helper.

- **`gh` missing or not logged in → stop here.** Give the two commands
  (`install GitHub CLI`, `gh auth login`) and end the interview. Do not fall
  back to manual searching or invent a config.
- **`user.email` is a work address** → warn: public commits carry it forever.
  Offer `git config --global user.email <personal>`; the user decides.
- No credential helper and no SSH key → offer `gh auth setup-git`.
- Ask once (optional): "工作区用默认的 `~/.pr-hunter` 还是换个地方？" — default is fine.

## Step 2 — scope, actions, and the confirm gate

1. **工作来源（`source`，可多选）**
   - `own`：只盯自己已经开的 PR / issue（默认开）
   - `watchlist_issues`：盯一份关注仓库清单的新 issue（默认开，需要用户给清单）
   - `code_hunting`：自己看代码找 bug（默认关；开了也只在用户明确批准后才动）
2. **动作（`action`）**
   - `fix_existing_issue`：已有 issue → 本地修 → 开 PR（默认开）
   - `file_issue`：自己发现 bug 时主动开 issue（默认关。原因说清：很多仓库的 issue
     模板是 YAML 表单，命令行填不了；自己开 issue 也更容易被当噪音）
   - `issue_plus_pr`：issue 和 PR 同时发（默认关；多数维护者觉得这样不礼貌）
3. **仓库清单与禁区**
   - `watchlist`：让用户给 owner/repo 列表（或"帮我找"——此时先出建议表并过五闸门，
     再问要不要入册，不能自行加）
   - `blacklist`：永久不碰的仓库
   - `avoid_industries`：行业禁区（如支付、风控、金融、医疗），这类缺陷即便看懂也不接
4. **确认门与档位（两个独立字段）**
   - `confirm`：`ask`（默认，每次 push / 评论 / 开 PR 前先问用户）或 `auto`
     （过闸门自动发；只有 `mode=submit` 且用户明确同意时才可用）
   - `mode`：`observe` → `propose` → `branch`（默认）→ `submit`，含义见 SKILL.md 第 5 节

   **不要问用户"仓库的 AI 政策"**：那是技能在 Gate 1 读仓库文件得到的事实，用户答不了。
   只问一句偏好：**仓库要求披露 AI 参与时，照披露（默认）还是放弃这个仓库？**
   无论选哪个，**禁止或含糊的仓库一律只读**，这不是可配置项。
5. **公开动作署名**：评论/PR 用谁的账号、是否写 AI 参与（仓库要求披露时按仓库格式写；
   否则按用户偏好）。

## Step 3 — scheduling

Ask how often: **12h default**, 3h as the high-frequency option, 24h for quiet
weeks. Explain the cost: every round costs two search calls plus the model's
time; the expensive part is only when something moved.

- Host has scheduled tasks: create one **after the user agrees**. The task prompt
  contains only the task itself (no interval, no working directory), and must say
  "if config.json exists, do not re-interview; run one round". Mention that every
  round reads the local notes and consumes quota.
- Host has no scheduled tasks: print an equivalent cron / systemd timer / GitHub
  Actions snippet for the user to install themselves. Do not pretend one exists.
- User did not ask for a schedule → do not create one; they can say "跑一轮" manually.

## Step 4 — everything else

1. Report language: `zh` (default) or `en`.
2. Workspace location: `~/.pr-hunter` (default) or `--root <dir>`.
3. Hand over the briefing below, once, in plain language.
4. Ask the closing question: 「先跑一轮只读看看输出，还是直接开工？」

## After the answers

```bash
python3 scripts/setup.py --mode branch --confirm ask \
  --sources own,watchlist_issues --actions fix_existing_issue \
  --watchlist owner/repo,owner/repo2 --blacklist owner/repo3 \
  --avoid-industries finance,payment --cadence-hours 12 \
  --disclosure disclose --language zh
python3 scripts/sentinel.py --full --save    # baseline; also proves gh works
python3 scripts/radar.py --full --save
python3 scripts/budget.py
```

`setup.py` prints the resolved settings and the environment block; relay the
environment lines verbatim.

**The first round is observe-only regardless of `mode`**: no branch push, no
comment, no PR — produce the report from real output, show it to the user, then
confirm the mode and run `python3 scripts/setup.py --mark-first-round-done`.

## First-run briefing (hand this to the user, in their words, once)

Eight lines, plain language, no jargon. Do not pad it into a document.

- 我会按你选的档位工作，档位和"每次先问"随时能改，改一句就行。
- **公开动作发出去就收不回**：开 PR、发评论会被别人看到、被搜索引擎收录，改过也会留历史。
- **有 AI 使用政策的仓库我一律不碰**，连"解释一下""道个歉"都不发——那种仓库里说话的资格
  本身就不存在，不是措辞问题。
- **同一个仓库同时只挂一个 PR**。刷量是维护者最反感的行为，也会连累后面所有 PR。
- **签 CLA、合并别人 PR、改仓库设置这些账号级操作我不做**，会留给你。
- **我的判断会出错**：CI 红了可能不是我们的改动导致的，issue 可能已经有人在修，维护者
  可能已经自己改完了。所以我会先查证据再动手，查不到证据就说查不到。
- **我会在本地记笔记**（记哪条规则被验证、哪条被推翻），只存在你机器上，不上传。
- 报告第一行会先说这轮公开做了什么，再说人话：几件事、要不要你出手、细节。
