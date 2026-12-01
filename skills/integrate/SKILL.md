---
name: integrate
description: >-
  Bring a stale main up to date from many diverged branches: survey every branch
  ahead of main, triage each into merge, cherry-pick, drop or hold, build one
  integration branch, test it, and open a single PR. Triggers: "main is out of date",
  "consolidate the branches", "clean up branches", "what should go into main".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.0"
---

# integrate -- consolidate diverged branches into main through one integration branch

The work has a standard name: branch consolidation, i.e. integrating many topic
branches back into the trunk. The standard practice is an integration branch, i.e. a
fresh branch cut from `origin/main` into which you merge the chosen branches one at a
time, test, and then merge to main as one reviewed change. Git's own maintainers work
this way. The PI merges the final PR. You never write to main and never delete a
branch without asking.

## Steps

### 1. Survey

Run the survey. It is read-only, except `git fetch --prune`.

```bash
python3 ~/.claude/skills/integrate/scripts/survey.py <repo> --json <scratch>/survey.json
```

It collapses every branch tip ahead of `origin/main` to its leaves, i.e. tips that no
other branch contains. Merging a leaf brings every tip it subsumes, so triage covers
leaves only. Per leaf it reports: `ahead` (commits main lacks), `real` (of those, commits
whose patch main lacks, by `git cherry`), `own` (commits no other leaf carries), `behind`,
files changed, conflicts with main (`git merge-tree`), and the worktree with its state.

Done when: you hold the report and have read the commit log of every leaf
(`git log --oneline origin/main..<leaf>`) and the diff stat of every leaf with `real > 0`.

### 2. Triage

Give every leaf exactly one verdict:

| Verdict | When |
|---|---|
| merge | `real > 0`, the work is finished, and main should have it. |
| cherry-pick | Only some commits belong on main: a fix inside an experiment, a utility inside a dead branch. Name the commits. |
| drop | `real = 0` (main already has the patches), or the work is superseded, a dead experiment, scratch, or an agent's leftover. |
| hold | Work is still active: a dirty worktree, a commit in the last 48 hours, or a live session on it. Leave it out of this round. |

Read the history behind a verdict, not only the counts. A leaf that is 2,000 commits
behind with one commit is usually an abandoned agent branch, but check its subject and
diff before you drop it.

Log every verdict in `DECISIONS.md` (or `.longrun/DECISIONS.md` in a longrun run):
leaf, verdict, reason, date. This follows the supervisor rule in `~/.claude/CLAUDE.md`:
decide yourself, and ask the PI with AskUserQuestion only when a verdict changes the
paper's main text. Examples: two leaves carry competing versions of the main method,
or a drop discards a result the paper reports.

Done when: every leaf has one logged verdict.

### 3. Build the integration branch

Cut `integrate/<YYYY-MM-DD>` from `origin/main` in its own worktree. Turn on
`git config rerere.enabled true` for that worktree, so a conflict you resolve once is
replayed later. Then:

1. Merge the `merge` leaves one at a time with `git merge --no-ff <leaf>`, oldest merge
   base first. Merge; do not rebase or squash, so each branch's history stays readable.
2. Apply each `cherry-pick` with `git cherry-pick -x <sha>`. The `-x` records the source.
3. Resolve each conflict by reading both sides. Bookkeeping files that every branch
   edits (task hubs, vault configs, indexes) conflict most; take the union of entries.
   For code, keep the behavior both branches need. When the two sides disagree on what
   the code should do, that is a triage question: go back to step 2.
4. After each merge, run the project's tests, or the fast subset if the full suite is
   slow. A red test after a merge belongs to that merge. Fix it in a commit on the
   integration branch before you merge the next leaf.
5. Commit and push the integration branch after each merge.

Done when: every `merge` and `cherry-pick` verdict is applied, the full test suite
passes on the integration branch, and the branch is pushed.

### 4. Open the PR

Open one PR from the integration branch to main. Its body holds the verdict table, the
conflicts and how you resolved each, the test result, and the leaves on hold. Then stop:
the PI merges.

### 5. Clean up, after the PI merges

Run the survey again. Every merged or dropped leaf now shows as subsumed by main or as
a drop. List the branches and worktrees that can go, with each one's last commit and any
uncommitted changes. Rescue uncommitted work to a commit first. Ask before you delete
any branch or worktree, local or remote, and delete only what the PI approves.

## Gotchas

- Use `origin/main` as the base, never local `main`: local main is often far behind.
- A local branch and its `origin/` copy with different tips are two leaves. Find out
  which one is newer before triage.
- `git merge-tree` predicts conflicts against main alone. Two leaves that each merge
  clean can still conflict with each other; the survey tests those pairs.
- Large repos can have hundreds of worktrees. The survey checks only those of leaves.
