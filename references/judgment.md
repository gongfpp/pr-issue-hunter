# Judgement playbook: traps that cost real rounds

Each entry is a failure mode that has already burned a round somewhere. Read the
relevant one before concluding; do not read this file every round.

## Reading the radar output

- **Snapshot holes look exactly like opportunities.** The radar drops repos where
  one of our PRs is open, which also freezes those repos in the snapshot. The
  moment the PR merges, the repo comes back and its *entire* backlog of open issues
  reappears as `new`. Judge by `created_at`: if every row is older than today, it is
  a hole, not a burst of bugs. Read it as a baseline refresh.
- **Page-boundary jitter.** Each repo is read 2 pages × 100. A busy repo with more
  than that in the window has a moving boundary, so an old issue can be reported as
  new. Same judgement: check `created_at` before reading anything.
- **First scan of a new repo is a baseline, never a candidate list.** A repo with
  200 open issues in the window will report all of them as new on its first sweep.
- **Self-excitation.** The sentinel keys on `updated_at`, so our own comment or push
  re-reports the same PR next round. Before spending anything on a `~` row: compare
  the head commit with our last push, and check whether the newest comment author is
  us. Both true means nothing happened.
- **The sentinel is blind to anything born and buried between two rounds** — a PR
  opened and closed inside the interval is in neither snapshot. When the totals
  shrink but the `gone` list does not explain it, query
  `search/issues?q=author:<login>+updated:>=<last round>` once and reconcile.
- **Never persist a partial sweep.** A repo that failed mid-scan must not update the
  baseline, or its tail returns next round as "new".

## Reading an issue

- **Version before code.** Compare the reporter's version with the release that
  contains the fix. A report filed on a build older than the fix is expected
  behaviour; rewriting the code is wasted work and looks careless in review.
- **Verify the reporter's root cause by running it.** Reporters are usually right
  about the symptom and often wrong about the mechanism.
- **One boolean is not a cause.** Return "reason + trigger" from a parser, and grep
  every consumer of the value — the same input often has two consumers that
  disagree.
- **Any new "auto-correct / auto-clean" rule needs two boundaries spelled out**: who
  produced the input (user / program / migration), and the interaction preconditions
  (selection collapsed? caret at block end? focus? lock state?). A rule that only
  describes the shape of the content will eventually destroy something the user
  meant to keep.
- **A "still broken" comment is a version question first.** Check whether their
  build predates the merge before touching code.

## When the maintainer moves

- If the maintainer closes with a commit and "this is now on main", that is
  acceptance. Do nothing: no reply, no re-open, no leftover branch cleanup drama.
- If the maintainer adds a one-line log purely to attribute the bug, attribution was
  accepted. Do not continue into the implementation.
- If the maintainer fixes it themselves within hours, the bug was too small to be
  worth picking. Do not pick that class again in that repo.
- If the maintainer or the reporter's own PR takes over, stop. Adding a second PR is
  not "helping".

## Scope and attribution

- **Check that the referenced code lives in this repo** before accepting a bug
  report. A stack trace that ends in a different package is an upstream issue; the
  correct output is a scoped explanation, not a patch here.
- **Local environment is not the only environment.** Never "correct" evidence from
  another machine with your own; never rewrite someone else's PR body.
- **CI red is not automatically yours.** Reproduce the same job on the base branch
  first and compare job names and the failing line.
- **Never make CI green by removing the check.** Deleting a probe or widening an
  assertion is worse than a red build.

## Verification

- **Recall regressions outrank false positives.** A change that drops legitimate
  results is worse than one that reports too much. Prove it with a behaviour diff:
  run the same probes against the base branch and the patched branch and compare
  outputs, not just "tests pass".
- **A new test must fail without the fix.** Write the regression test, revert the
  fix, watch it fail, restore the fix, watch it pass. A test that passes both ways
  documents nothing.
- **Say what you did not run.** "Unit tests green, native build not attempted" is a
  finished report. "All checks pass" when three were skipped is a lie that surfaces
  in review.
