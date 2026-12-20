---
name: recenter
description: >-
  Re-anchor a session on its goals after the agent ran unsupervised: restate the objective
  and goals from the session's goals file, name any drift, and write a roadmap of actions
  to each open goal. Triggers: "recenter", "refocus", "get back on track", "you drifted",
  "what are we trying to do here".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.0"
---

# recenter: back to the goals, then a roadmap

The user left the agent alone for a long time. Work went on, and some of it may serve no
goal: that is **drift**. Recenter puts the session's goals back in front, shows the drift,
and lays out the road from here to each goal. The goals file is the **anchor**: the
conversation may be compacted, but the file holds the goals as the user set them.

## 1. Load the anchor

The anchor is `~/.claude/goals/$CLAUDE_CODE_SESSION_ID.md`. If it is missing, take the
newest file in `~/.claude/goals/` whose folder line matches this working directory.

Then read every message the user typed and every answer they gave to a question, oldest
first. A line that ends in `[cut]` is longer; rerun with `0` to read the goal text in full:

```
~/.claude/skills/recenter/scripts/asks.sh
```

Compare the two. A request that adds, changes or drops a goal and is not in the file goes
into it now, with a line under Changes. An approval or a ruling supersedes an earlier
constraint: quote both. When no anchor exists, write one from these messages with
`template.md`, and say so in the report.

A goal is an outcome the user asked for, or a recommendation they accepted; quote the
accepted text then. A step you chose is not a goal.

In a longrun run, the requirements live in `.longrun/GOALS.md`, in the working directory or
in a worktree of it (`git worktree list`). The anchor keeps the session's goals and points
to that ledger for the run's requirements. A ledger row that a later ruling changed, or a
ruling with no row, is a finding for step 2.

Done when every goal the user set is in the anchor, quoted, with a done-when check.

## 2. Measure the drift

Find what the work did since the anchor last changed, from the record: `git log` and
`git status` on the branches in play, `DECISIONS.md`, and every job or agent this session
started (check each once). For each thread of work, name the goal it serves. A thread that
serves no goal is drift. Also report harm from work in scope: a shared resource it filled
or slowed for other people, an approved option that breaks an outside rule, and an anchor
or ledger that no longer matches the rulings.

For each open goal, set the status from evidence: done (its check passes), in progress,
blocked (on what), or not started.

Done when every thread of recent work is tied to a goal or marked as drift.

## 3. Write the roadmap

For each open goal, list the actions from where it stands to its done-when check, in
order. No dates. A decision the user must make comes first, as its own action. Each action is one verb and one object, tied to its goal number. Mark the
actions that wait on the user, and the ones that can run at the same time. Drift gets one
action each: stop it, finish it because a goal needs it, or park it as a follow-up.

Write the roadmap into the anchor's Roadmap section, replacing the old one.

Done when every open goal has a path to its check and the anchor is saved.

## 4. Report, then resume

Write, in this order, under 350 words besides the table:

1. **Objective**, one or two sentences.
2. **Goals**, a table: goal, status, evidence.
3. **Drift**, what it was and what happens to it. Say "none" when there is none.
4. **Roadmap**, the next 5 to 7 actions. The full roadmap is in the anchor.

Then continue with the first action. When that action is a decision for the user, ask it. Stop and ask first only when the roadmap drops,
changes or reorders a goal the user set, or parks drift that holds real work.
