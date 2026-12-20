---
name: brief
description: >-
  Recap for the user after time away, in a 2-3 minute read: the big picture of the
  session's goals, what happened since their last message, where we are now, and what is
  next. Also resumes after a tunnel drop or usage limit. Triggers: "brief", "where are
  we", "catch me up", "what happened since", "i'm back", "tunnel's back up", "limits are
  reset, continue".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.1"
---

# brief -- the big picture first, then where we are

The user was away while work went on. They need to see where the work stands against
the goals of the session, not a list of what the agent did. Write for altitude: name
each goal and how far it got. Leave out file paths, commit hashes, tool names, commands
and intermediate steps, unless one of them changes what they decide next.

## 1. Gather

Read the record before you write. Disk outranks the conversation.

1. **Goals.** Find the goals the user set in this session, in their words: their first
   request and every later request or pivot. A goal is an outcome they asked for. A
   sub-step you chose is not a goal.
2. **Since their last message.** Find their last genuine message. A subagent report, a
   background notification or a message from another session is not one. Collect what
   changed after it: results, decisions you made, surprises, failures.
3. **Records on disk**, when they exist: the goals file `~/.claude/goals/$CLAUDE_CODE_SESSION_ID.md`, `.longrun/` (the state page, the goals ledger,
   DECISIONS.md), `DECISIONS.md`, `.orchestrate/plan.md` and its Log, `.swarm/*/board/`
   (`LOG.md`, `verified.md`), and `git status` and `git log` on the branches in play.
4. **Running work.** Check every running job once (`squeue` or `sacct` through `hpc`,
   per `slurm-hpc`) and every background agent or process this session started.

Done when: you can name every goal of the session and say for each one whether it is
done, in progress, blocked or dropped, from the record.

**Resume after an interruption.** When the cluster tunnel dropped (exit 69) or a usage
limit stopped the session, the conversation is a stale copy of the world. Then:

- A logged job is checked, never resubmitted. If it failed, report it as failed. A
  resubmission is the user's call.
- If the tunnel is still down (exit 69 again), stop and tell them to run
  `hpc up <cluster>`. Never authenticate for them.
- Say which checks you ran.

**Crux vault.** If the repo has a crux vault (a `cruxvault/` directory or a `.crux.yaml`
marker at the working directory or an ancestor), the project's science picture comes from
the vault. Run `crux brief <root> --mode=situate --json`, load `dispatch`, and spawn the
`crux-situate` agent with that output. Its picture goes into **Big picture**.

## 2. Write

Four sections, in this order, 250 to 450 words in all (a 2-3 minute read):

1. **Big picture.** The session's goals as a short table: goal (in the user's words),
   status (done, in progress, blocked, dropped), and one line on where it stands. Then
   one or two sentences on how the goals fit together, i.e. what the session is for.
2. **Since you left.** What changed since their last message, as outcomes: 3 to 6 bullets,
   each one result or decision. A decision you made goes here with its reason in a few
   words, and a pointer to where it is logged. Lead with anything that overturned an
   earlier result or plan.
3. **Where we are now.** Two or three sentences: which goal is active, which step of it,
   and what is running (with the ETA and how you got it). Say whether the laptop must
   stay open. A cluster job runs without it; a process on the laptop does not.
4. **Next.** The next 1 to 3 moves, each tied to the goal it serves.

Point to settled things instead of explaining them again: "we settled on X". Start with
the signal, with no greeting. If the session is short or has barely started, say so in
one line instead of a padded brief.

Close with the TL;DR and the "What I need from you" block that `~/.claude/CLAUDE.md`
requires. The block carries every open decision, so the brief has no separate
waiting-on-you section.

## 3. Stop

Do not start executing. Name the move you would resume with, and wait for their call.
