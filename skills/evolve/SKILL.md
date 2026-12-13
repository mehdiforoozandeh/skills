---
name: evolve
description: >-
  Change one of the user's skills or agents and ship it: edit, bump the version, commit,
  push, open a PR, and install after the user merges. Typed with a target and the change,
  e.g. "/evolve /terse replies stay under 40 words".
disable-model-invocation: true
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.0"
---

# evolve: one change to one skill, shipped

The user types `/evolve <target> <change>`. The target is a skill (`/terse` or `terse`),
an agent (`longrun-auditor`), or `CLAUDE.md`. The change is the user's request, in the
user's words. Do this change only, at the scope the user asked for.

## 1. Find where the target lives

Resolve the installed link, `readlink ~/.claude/skills/<name>` or
`readlink ~/.claude/agents/<name>.md`. The location decides the route:

| Target lives in | Route |
|---|---|
| `~/skills/skills/<name>/`, `~/skills/agents/<name>.md`, or `CLAUDE.md` (`~/skills/global-CLAUDE.md`) | the skills repo: steps 2 to 5 |
| a real folder with its own git and no remote (for example `hpc-workspace`, `slurm-hpc`) | local-only: edit in place, commit there, no push. These hold private cluster facts and must never reach the public repo. |
| `~/crux/...` | load `evolve-crux` and follow it. Crux has its own gate. |
| `~/.claude/vendor-skills/...` or a built-in skill | stop. Another party owns it, and the next pull would overwrite an edit. Say so in one line. |

Done when you have named the route and the file to edit.

## 2. Edit in a worktree

`~/skills` stays on main. Cut a worktree from the fresh origin:

```
git -C ~/skills fetch -q origin
git -C ~/skills worktree add -b evolve/<name>-<slug> ~/skills-evolve-<name> origin/main
```

Load `writing-for-agents`, read the whole target file, then make the smallest edit
that does the change. Keep each meaning in one place: if a rule moves, delete the old
copy.

- Bump `metadata.version`: the minor version for a change in behavior, the major
  version for a rewrite. Agent files have no version.
- If the description changed, update the target's row in `README.md`.
- If the target has scripts or tests, run them.

Done when the diff does the change, nothing else, and every test that exists passes.

## 3. Check for private data

The repo is public. Read the full diff (`git -C <worktree> diff origin/main`) for
emails, names of people, cluster accounts and hostnames, private paths, tokens and keys,
and unpublished results. Remove each one and re-read the diff.

Done when the diff has none of them.

## 4. Commit, push, open the PR

Commit with a message that names the target, the change and the new version. Push the
branch and open a PR with `gh pr create`. The body states the change, why, and what you
tested. Then stop: only the user merges into main. End with the PR link and the merge
ask in the "What I need from you" block.

## 5. Install after the merge

When the user says it is merged, check with `gh pr view <n> --json state` first. A PR
that is not merged yet is not installed. Then:

```
git -C ~/skills pull --ff-only
~/skills/install.sh --core
git -C ~/skills worktree remove ~/skills-evolve-<name>
git -C ~/skills branch -d evolve/<name>-<slug>
```

Install after the merge, never before: the SessionStart hook (`sync.sh`) re-links every
skill to `~/skills` main, so a copy linked from the worktree would revert at the next
session start.

Done when the installed file shows the new version (`grep version
~/.claude/skills/<name>/SKILL.md`). Report the merge commit, the installed version, and
that the worktree and local branch are removed, and say that open sessions load the change
only after they restart.
