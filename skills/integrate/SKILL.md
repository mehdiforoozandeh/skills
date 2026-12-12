---
name: integrate
description: >-
  Bring a stale main up to date from many diverged branches: survey every branch
  ahead of main and every open or draft PR, triage each into merge, cherry-pick, drop
  or hold, build one integration branch, test it, and open a single PR. Triggers: "main
  is out of date", "consolidate the branches", "clean up branches and PRs", "what
  should go into main".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.1"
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

It also lists every open and draft PR (through `gh`) with where its head branch stands:
a leaf, subsumed by a leaf, already in main, missing, or on a fork. A PR whose base is
another PR's head branch is stacked, and the table names the PR under it.

Done when: you hold the report and have read the commit log of every leaf
(`git log --oneline origin/main..<leaf>`), the diff stat of every leaf with `real > 0`,
and the description of every open PR (`gh pr view <n>`).

### 2. Triage

Give every leaf exactly one verdict:

| Verdict | When |
|---|---|
| merge | `real > 0`, the work is finished, and main should have it. |
| cherry-pick | Only some commits belong on main: a fix inside an experiment, a utility inside a dead branch. Name the commits. |
| drop | `real = 0` (main already has the patches), or the work is superseded, a dead experiment, scratch, or an agent's leftover. |
| hold | Work is still active: a dirty worktree, a commit in the last 48 hours, or a live session on it. Leave it out of this round. |

Every open PR also gets one verdict, which follows its head branch:

| PR verdict | When |
|---|---|
| carried | Its head branch gets merge or cherry-pick. The integration PR brings it in. |
| close | Its head branch gets drop, is already in main, or is missing. |
| keep | Its head branch gets hold, or it comes from a fork. |

A stacked PR follows the PR under it, unless its own branch gets a different verdict.

Read the history behind a verdict, not only the counts. A leaf that is 2,000 commits
behind with one commit is usually an abandoned agent branch, but check its subject and
diff before you drop it.

Log every verdict in `DECISIONS.md` (or `.longrun/DECISIONS.md` in a longrun run):
leaf, verdict, reason, date. This follows the supervisor rule in `~/.claude/CLAUDE.md`:
decide yourself, and ask the PI with AskUserQuestion only when a verdict changes the
paper's main text. Examples: two leaves carry competing versions of the main method,
or a drop discards a result the paper reports.

Done when: every leaf and every open PR has one logged verdict.

### 3. Build the integration branch

Cut `integrate/<YYYY-MM-DD>` from `origin/main` in its own worktree. Turn on
`git config rerere.enabled true` for that worktree, so a conflict you resolve once is
replayed later. Then:

1. Merge the `merge` leaves one at a time with `git merge --no-ff <leaf>`, oldest merge
   base first. Merge; do not rebase or squash, so each branch's history stays readable.
2. Apply each `cherry-pick` with `git cherry-pick -x <sha>`. The `-x` records the source.
3. Resolve each conflict by reading both sides, and sort it into one of three classes.
   A conflict between two leaves (or two PRs) shows up here too, when the second one
   merges, and gets the same treatment. See "Conflict classes" below.
4. After each merge, run the project's tests, or the fast subset if the full suite is
   slow. A red test after a merge belongs to that merge. Fix it in a commit on the
   integration branch before you merge the next leaf.
5. Commit and push the integration branch after each merge.

#### Conflict classes

| Class | Examples | Action |
|---|---|---|
| bookkeeping | changelogs, task hubs, vault configs and indexes, generated files, lock files, version strings, formatting | Resolve it yourself: take the union of entries, or regenerate the file. Log one line. |
| compatible | both sides change nearby code, and one version can keep both behaviors | Resolve it yourself so both behaviors hold, and prove it with the tests. Log the resolution and its reason. |
| divergent | the two sides want different behavior, and keeping one drops the other: a different method, model, loss, metric, data split, preprocessing, default, interface, or result | Ask the PI before you merge that leaf. |

For a divergent conflict, abort that merge (`git merge --abort`), keep merging the leaves
that do not depend on it, and collect every divergent conflict of the round. Then ask
them all in one AskUserQuestion batch, in the format of the supervisor rule in
`~/.claude/CLAUDE.md`. Each question says what each side does, which branches or PRs
carry it, what each choice changes for the project, and your recommendation. Merge the
leaf after the answer, resolve as told, and log the answer.

When you are unsure whether a conflict is compatible or divergent, it is divergent.

Done when: every `merge` and `cherry-pick` verdict is applied, the full test suite
passes on the integration branch, and the branch is pushed.

### 4. Open the PR

Open one PR from the integration branch to main. Its body holds the verdict table, the
PRs it carries by number, the PRs to close and why, the conflicts and how you resolved
each, the test result, and the leaves and PRs on hold. Then stop:
the PI merges.

### 5. Clean up, after the PI merges

Run the survey again. Every merged or dropped leaf now shows as subsumed by main or as
a drop. List the branches and worktrees that can go, with each one's last commit and any
uncommitted changes. Rescue uncommitted work to a commit first. Ask before you delete
any branch or worktree, local or remote, and delete only what the PI approves.

Then the PRs. GitHub marks a carried PR as merged on its own when its head commit lands
in main; a cherry-picked one stays open. List every PR still open with a verdict of
carried or close, and the one-line comment you will post on each, naming the
integration PR. Closing a PR posts to GitHub, so ask the PI once for the whole list,
then close only the approved ones with `gh pr close <n> --comment "<comment>"`. Never
close a PR from a fork or one on hold.

## Gotchas

- Use `origin/main` as the base, never local `main`: local main is often far behind.
- The survey fetches only the base's remote. Other remotes, such as a cluster mirror,
  can need a login, and their branches are not candidates.
- A local branch and its `origin/` copy with different tips are two leaves. Find out
  which one is newer before triage.
- `git merge-tree` predicts conflicts against main alone. Two leaves that each merge
  clean can still conflict with each other; the survey tests those pairs.
- Large repos can have hundreds of worktrees. The survey checks only those of leaves.
