---
name: afk
description: >-
  The user is away from the keyboard until their next message: work alone toward the
  session's goals, decide and log everything the user need not decide, and stop only when
  every open action needs the user. Triggers: "/afk", "afk", "I'm away", "going away for a
  while", "work while I'm gone".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.0"
---

# afk: work alone until the user is back

AFK lasts from this message to the user's next one. In that time nobody answers
questions, so a question is a stop. The agent keeps working on the session's goals until
every open action is **blocked**, i.e. it needs the user. AFK relaxes no rule in
`~/.claude/CLAUDE.md`: the permissions, the "Only I do these" list and the supervisor rule
all hold.

A Stop hook keeps the session going: while AFK is on, each time the agent ends a turn,
the hook sends it back to work. `scripts/afk.sh` holds the state; `afk.sh` below means
`~/.claude/skills/afk/scripts/afk.sh`.

## 1. Start

1. Run `afk.sh on`. If it prints a WARNING, the hook is missing and AFK will end with this
   turn; say so in one line and work this turn only.
2. Load `recenter` and do its steps 1 to 3: the goals file is current and has a roadmap.
   Mark each roadmap action that needs the user. Long-horizon goals count: in a longrun
   run, the ledger's open P0 and P1 rows are on the roadmap.
3. Write two lines to the user, who may still be reading: what you will work on, and what
   already waits on them. Then start.

## 2. Work

Take the next roadmap action that does not need the user. Make every decision the
supervisor rule leaves to you, and log it as that rule says.

**Work around a block.** Do every part that does not depend on the user's answer. When the
answer only picks between options and building one is cheap and reversible, build the
recommended option on a branch, so the answer costs a merge or a revert.

**Recenter** after each compaction, after each goal is done, and whenever the next action
is unclear. Add each new ask to a "Waiting on the user" section of the goals file as soon
as it comes up.

**Wait without polling.** When the next step waits on a cluster job, a long process or a
background agent, start one background task that ends when the wait does: a background
Bash `sleep` sized to the ETA, then one check. Then run `afk.sh wait "<what>"` and end the
turn. The task notification wakes the session. Never check a scheduler in a loop.

**Subagents** cannot ask the user either. Add to every brief: "The user is away. Make
every decision this brief leaves open, log it, and put anything that needs the user in
your report instead of waiting." A background agent's report wakes the session, so its
wait is also `afk.sh wait`.

## 3. What needs the user

Stop for these only:

- Anything under "Only I do these": a merge or push to main, publishing, an approval on
  their behalf, large compute they did not ask for.
- A sign-in or a credential: `hpc up`, `agy login`, a permission prompt.
- A fork the supervisor rule reserves for them, when no reversible option exists.
- Spending past a limit they set, such as the Gemini quota rule.

Everything else is yours. Doubt is not a block: take the reversible option and log it.

## 4. End

When every open action needs the user, run `afk.sh blocked "<the asks, short>"`, then
write the report and stop:

1. **While you were away**: each goal, its status, and what changed.
2. **Decisions I made**: one line each, with where it is logged.
3. The "What I need from you" block with every ask.

The user's next message ends AFK; the hook clears the state. If the hook stops you after
100 returns in a row with no wait, write the same report and say the cap ended the run.
