# Admission gates, red lines, and preferences

Everything here is decided before any code is written. A candidate that fails a
gate is rejected without further work — no "but it's a nice bug".

Two layers, do not confuse them:

- **Red lines** (bottom of this file) are fixed. They protect the user's account
  and other people's repos. No config can switch them off.
- **Preferences** (bottom of this file) are defaults the user can change in
  `config.json`. State the default, then follow the user's value.

## Gate 1 — read the policy, in full

Fetch and read these from the default branch, in this order: `AGENTS.md`
(also `CLAUDE.md`, `.github/copilot-instructions.md` if present), `CONTRIBUTING.md`
(`CONTRIBUTING.zh.md` and other locales are usually the same text), `SECURITY.md`,
`.github/PULL_REQUEST_TEMPLATE.md`, and any `CODE_OF_CONDUCT` only if the two above
link to it.

- 404 means "no such file", record that and move on. Do not assume a policy exists
  because a similar repo has one.
- When `CONTRIBUTING.md` says "see X", "our policy", "guidelines" — open X and read
  it. A grep for the word "AI" is not reading the policy, and the clause that gets
  accounts banned is usually in the linked file, not the main one.
- Record the conclusion (and the exact sentence) in the notes file. Later rounds
  reuse it; re-reading a policy per round is waste.
- **DCO / sign-off**: if CONTRIBUTING or the PR template asks for a
  `Signed-off-by` line (Developer Certificate of Origin), every commit carries
  `git commit -s`. Check the DCO bot / CI for it; a PR without it gets rejected.
- **Issue templates**: if `.github/ISSUE_TEMPLATE/` contains YAML **forms**
  (`type: form` or `.yml` with `body:` fields), `gh issue create` cannot fill
  them — do not auto-file an issue there; say so and leave the issue to the user.
- **Never ask the user what a repo's AI policy is.** It is a fact read from the
  repo, not a preference.

## Gate 2 — AI clause

Three cases, decided by the policy text, never by guesswork:

- **Policy forbids AI-assisted contributions** → the repository is **read-only
  forever**: no PR, no issue, no review comment, no "just explaining", no apology.
  It is not a wording problem — the right to speak there does not exist.
- **Policy requires disclosure** → the repo is still usable, but only according to
  the user's `disclosure` preference:
  - `disclose` (default): put the disclosure exactly where and how the policy asks
    (commit trailer, PR body, label), then proceed.
  - `skip`: treat the repo as read-only; do not contribute there at all.
- **Policy is ambiguous / only a search snippet / "probably fine"** → treat it as
  forbidding. Read-only, record why, and put it to the user as a decision.

## Gate 3 — will the maintainer take an outside PR?

Needs positive evidence, not optimism:

- Merged PRs from outside contributors in roughly the last 45 days (count them, do
  not eyeball the contributors page). Zero external merges over months means the
  repo is maintained by its owner alone.
- No issue-to-PR pipeline that closes the loop in minutes. If the owner's own
  automation opens a fix PR within minutes of an issue, an outside PR is a race
  nobody wins.
- Corporate-owned repos (Microsoft, Google, Meta, Amazon, Apple and the like) are
  read-only by default. Working there needs **all three**: the policy does not
  forbid it, a maintainer explicitly welcomes outside help *in that issue* (quote
  it), and there is no account-level blocker. A CLA that asks whether you act on
  behalf of an employer is a decision for the user — never sign it for them.

Never use "someone else's similar PR got merged" as evidence of admission. It
proves a different account passed a different gate.

## Gate 4 — is the work already taken?

Three checks, all mandatory, in this order. Skipping any one is how duplicate work
gets opened and closed.

1. **Timeline**: `GET /repos/{r}/issues/{n}/timeline` — look for
   `cross-referenced` events pointing at PRs.
2. **Keyword reverse search**: `search/issues?q=repo:{r}+<distinctive terms>`. Use
   `gh api --method GET`, not `gh search` (which can silently return empty).
3. **Open PR sweep**: `GET /repos/{r}/pulls?state=open&per_page=100` and read the
   titles. Maintainers routinely open their own PR for an issue **without linking
   it**, so a cross-reference check alone misses exactly the case that matters.

Then open every hit and compare the changed file paths, not just the titles.

## Gate 5 — signals that the reporter is already doing it

Treat the issue as claimed, and stop, when the body or comments contain:

- "I'll open a PR", "PR to follow", "I have a patch", "could I be assigned?";
- implementation details specific enough to be a patch in prose;
- a PR opened by the same author (check `author:` in the same search, and the
  issue's own comments — reporters often link it within minutes).

Also check the reporter's history: a reporter who files issue → PR pairs habitually
means the issue tracker is their intake form, not an invitation.

## Hard red lines (not configurable)

1. **AI-policy forbidding repos: zero public action.** See Gate 2. Same for an
   ambiguous policy.
2. **Account-level irreversible actions belong to the user**: signing a CLA,
   closing or merging someone else's PR, changing repository settings, deleting
   branches that are not ours.
3. **Never fabricate evidence.** A check that was not run is not "passed"; a test
   result must come from a real run; an inference is not a measurement.
4. **Uncertain means stop.** Write "needs the user's decision" instead of gambling
   the account.
5. **Security issues** follow `SECURITY.md` only. If public disclosure of a
   vulnerability is forbidden, the sole channel is a private advisory, and whether
   to file one is the user's call.
6. **Do not delete or rewrite other people's work**, and do not push to a branch
   that is not ours.
7. **`confirm=ask` means ask.** Any push / comment / PR waits for an explicit yes
   from the user (see `confirm` in config).
8. **Never touch a repo on the user's blacklist**, and respect `avoid_industries`.

## Preferences (configurable defaults)

| Key | Default | What it controls |
| --- | --- | --- |
| `max_open_prs_per_repo` | `1` | concurrent open PRs in one repo; more reads as spam |
| `preferences.allow_wording_or_translation_prs` | `false` | pure wording / translation / formatting / dependency-bump PRs |
| `preferences.require_local_repro` | `true` | must reproduce the failure on this machine before fixing; otherwise a diagnosis at most |
| `preferences.notes_cap_bytes` | `12288` | main notes file cap before compressing into the appendix |
| `disclosure` | `disclose` | what to do when a repo REQUIRES AI disclosure (see Gate 2) |
| `action.file_issue` / `action.issue_plus_pr` | `false` | filing new issues, or issue + PR at once |
| `confirm` | `ask` | ask before every public action, or `auto` after gates pass |

## Repo whitelist hygiene

- The watchlist only changes with the user's explicit approval, one repo at a time,
  with the gate results written next to it. Discovering a good repo is a
  suggestion, not an admission.
- Discovery preference: repos around tools the user actually uses (their editor,
  their agent stack, their plugins, their OS tooling). Proximity beats star count —
  they can test the fix and judge the maintainer.
- Removing a repo from the watchlist only stops *new issue* scanning. Existing PRs
  are still tracked by the sentinel, which works by author, not by watchlist.
