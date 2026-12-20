# Reporting to the user

The user does not care how the radar works. They care about three things: is
anything on fire, what do I need to decide, and what did you do in my name.

## Rules

- **First line is always the public-action result, in this exact shape**:
  `HH:mm ： 本轮新PR x个`（有则括号附链接，无则写 `0个`）。若本轮还发了 issue / 评论，
  在同一行后面补 `，评论 y 条` / `，新 issue z 个`。This is the line the user scans
  first — never bury it, never drop it.
- **Then lead with the count.** How many items moved, how many need the user, how
  many are already closed out. No method narration.
- **Translate the state into consequence.** Not "mergeable_state=clean, 13 checks
  pass" but "这个 PR 没冲突、检查全过，只剩维护者点合并，我不用再动". Numbers can
  follow in parentheses for anyone who wants them.
- **Separate fact, inference, and unknown.** "报告人说是内存泄漏（他的说法）" vs
  "我本地跑出来确实是这条路（实测）" vs "没有他那台设备，验不了". Never let
  inference wear the clothes of evidence.
- **Never claim a check you did not run.** "只跑了单元测试，原生构建没跑" is a
  complete sentence. "全部通过" when three were skipped is the fastest way to lose
  trust.
- **Name the public actions explicitly, even when there are none.** "公开动作：无" is
  a required line. The user must never have to wonder whether something was posted
  in their name.
- **One decision per line.** If something needs the user, say what it is, what you
  would do, and why you stopped. Do not bury it in the fourth paragraph.

## A quiet round (nothing moved)

Ten lines maximum. Count, both sides quiet, public actions none. No report file, no
appendix, no "here is what I would have looked at".

```
14:02 ： 本轮新PR 0个
本轮无变化：在途 PR 3 个、issue 1 个，都没动静；盯的 6 个仓库今天没有新 issue。
公开动作：无。
```

## A round with movement

Order: public actions → what changed → verdict per item → what needs the user.

```
16:00 ： 本轮新PR 1个（owner/repo#1434）
```

For each item, one line of verdict plus the evidence that decides it:

```
#412（更新了：维护者提了两条意见）
  判定：有效，已在改。第一条是边界漏判，第二条要求补一个回归用例。
  证据：他说的是 archive 会话被重复列出，我本地复现了，确实少一个过滤条件。
  状态：改完 2 个文件，单元测试绿，等 CI。
```

For a rejected candidate, say which gate it failed in plain words:

```
#87（新 bug：Windows 商店版探测不到）
  判定：不做。
  原因：修法要枚举一个普通用户根本读不了的系统目录（我在本机试了，直接 Permission
  denied），正确的探测方式得走系统注册表或子进程，而我没有那个版本的软件，改完也验不了。
```

For anything the user must decide, one line each:

```
需要你定：
  · #87 要不要接？接了得先在你机器上装商店版，否则我只能瞎猜。
  · 那个仓库要不要加进关注列表？加了以后每轮都会多一次扫描。
```

## Language

Write the way a colleague would explain it in a corridor: short sentences, concrete
nouns, no status codes, no English jargon unless the user used it first. Keep
identifiers (file paths, issue numbers, check names) in their original form — they
are the only parts that must be reproduced exactly.

No emoji headers, no "总结一下" preambles, no closing offers of further help.
