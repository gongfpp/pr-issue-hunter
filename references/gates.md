# Admission gates and red lines

Everything here is decided before any code is written. A candidate that fails a
gate is rejected without further work — no "but it's a nice bug".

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

## Gate 2 — AI clause: zero public action

If the policy forbids, restricts, or requires disclosure of AI-assisted
contributions, that repository is **read-only forever**: no PR, no issue, no review
comment, no "just explaining", no apology. It is not a wording problem — the right
to speak there does not exist.

When a policy *requires disclosure*, disclosure is mandatory and the repo is still
usable; put the disclosure in the commit/PR body exactly as asked. When policy
forbids it, there is no compliant version of a PR, so there is no PR.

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

## Hard red lines

1. **One open PR per repository.** A second concurrent PR in the same repo reads as
   spam and burns the reviewer's trust. If the repo is occupied, the only correct
   action is to wait.
2. **Pure wording, translation, localisation dictionaries, formatting, dependency
   bumps** never justify a PR. A mistranslation gets a note in the notes file, not a
   PR.
3. **Reproducibility before feasibility.** If the failure cannot be reproduced on
   this machine (missing device, missing host, missing credentials, missing logs),
   the issue is not workable *yet*; the most that can be posted is a diagnosis. Do
   not estimate the difficulty of a fix you cannot run.
4. **Security issues** follow `SECURITY.md` only. If public disclosure of a
   vulnerability is forbidden, the sole channel is a private advisory, and whether
   to file one is the user's call.
5. **Account-level irreversible actions belong to the user**: signing a CLA,
   closing or merging someone else's PR, changing repository settings, deleting
   branches that are not ours.
6. **Uncertain means stop.** If the policy text is ambiguous, if the evidence is a
   search snippet rather than the file, if the rule is "probably fine" — write it
   down as "needs the user's decision" and do not gamble the account.

## Repo whitelist hygiene

- The watchlist only changes with the user's explicit approval, one repo at a time,
  with the gate results written next to it. Discovering a good repo is a
  suggestion, not an admission.
- Discovery preference: repos around tools the user actually uses (their editor,
  their agent stack, their plugins, their OS tooling). Proximity beats star count —
  they can test the fix and judge the maintainer.
- Removing a repo from the watchlist only stops *new issue* scanning. Existing PRs
  are still tracked by the sentinel, which works by author, not by watchlist.
