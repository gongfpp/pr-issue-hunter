# CI triage and git safety

## Is the red mine?

Work per job, not per PR. An aggregate "3 failed checks" tells you nothing.

1. List the check runs for the current head and read each `conclusion`. A check named
   the same way can appear several times (editing the PR body re-runs it) — take the
   newest `started_at`, or just use `gh pr checks <n>`.
2. Open the log of a failing job and locate the failing file and line.
3. Run the same job **on the base branch** — pull the base run of the same job name
   and compare the error line. Identical failure on base means environment or a
   pre-existing break; only a difference belongs to your diff.

Traps in this step:

- `cancelled` has two unrelated causes: a newer push superseded the run, and a matrix
  job with `fail-fast` on killed its siblings. Count neither as failures until you
  have read `conclusion` per lane.
- `Test Files N passed` belongs to one shard. It is not the suite total.
- Zero check runs, `status: pending`, and empty statuses together mean the run is
  waiting for approval (`action_required`) — typically the first-time-contributor
  gate. Without admin rights you cannot re-run it; the fix is a maintainer approval,
  which means wait, not push again.
- `mergeable: null` with zero jobs usually means the PR was just merged, or the head
  has not settled. Re-read after a moment before investigating.
- A commit sha is a snapshot: if the branch moved, re-resolve head with
  `git ls-remote` and re-check `mergeable`.

## Git discipline

- **Base branch may not be `main`.** Read the PR template and the repo's
  contributing guide first; some projects take PRs against a development or nightly
  branch where CI actually runs.
- **Align with base using `git merge`, never `reset --soft` + recommit.** The latter
  drops `MERGE_HEAD` and produces a single-parent "fake merge": the tree looks right,
  the history does not, and the PR instantly shows thousands of files and stays
  dirty against the new base. Verify with `git log -1 --format=%P` — two parents or
  it is wrong.
- **`--force-with-lease` refusing with "stale info" means the remote moved.** Run
  `git ls-remote`, inspect, then decide. Do not switch to plain `--force`.
- **Check the head ref before pushing**: if the branch belongs to a PR that someone
  else pushed to in the meantime, your push will either be rejected or destroy their
  work.
- **Stop if the branch carries third-party agent commits.** A branch with a bot
  commit on it is not yours to force-push, and commenting there is noise. If later
  commits are yours, proceed normally.
- **Never `--no-verify`.** A failing hook is a finding, not an obstacle.
- **Do not force-push to fix a commit message or trailer.** For a first-time
  contributor, a push resets the workflow approval gate and the PR sits unapproved
  until a human looks again. Live with the wording; fix it in the next PR.

## Commit hygiene on repos with hooks

Repos with pre-commit hooks (lint autofix, formatter) run them on **all staged
files**, including files you did not touch, and a merge commit stages far more than
your diff. After committing, compare both directions against the base branch:

```bash
git diff --name-only <base>        # extra files? revert the ones you did not mean to touch
git show --name-only HEAD          # a file you meant to include missing? it was never staged
git show HEAD:<path> | grep <new-symbol>   # confirm the actual change is inside the commit
```

Then read `git show --name-only HEAD` one final time before pushing. "The diff
looked fine" is how an unrelated reformatted file gets merged.

## Reporting CI state

Three distinct words, never blurred: **passed locally**, **pushed / CI pending**,
**CI passed on the latest commit**. List any platform you could not build, and why.
