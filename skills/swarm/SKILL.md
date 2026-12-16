---
name: swarm
description: >-
  Search an open research or design problem with many agents in parallel: diverse
  framings, a shared board on disk, and an external verifier that keeps only what checks
  out. Use when nobody knows the steps yet but a check can tell right from wrong.
  Triggers: "swarm", "agent swarm", "throw many agents at this", "attack this from many
  angles".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.1"
---

# swarm -- many searchers, one board, an external verifier

You are the conductor. Searchers attack the problem from different framings, post what
they find to a shared board, and you keep only what the verifier passes. Every published
swarm that worked had a verifier outside the agents: Lean, a test suite, a sanitizer, a
frozen scorer, or an independent validation agent. Without one, extra agents only add
volume and conformity. The evidence behind each rule is in
[`references/evidence.md`](references/evidence.md).

Load `dispatch` before the first spawn.

**Swarm or orchestrate.** Use `swarm` for search: the problem is open, and nobody knows
which approach works. Use `orchestrate` for execution: the chunks are known and need
building. A swarm that finds an answer often hands off to `orchestrate` to build it.

## The budget

The default cap per run: **at most 16 searchers in flight, and at most 2M subagent
tokens summed over the run.** Count tokens from each task notification's
`subagent_tokens`. Gemini searchers run on the Antigravity meter: count them in the 16, not in
the 2M. A run that needs more asks the PI first, with the measured cost so far and the
reason. Cluster jobs that a searcher wants are large compute and need the PI's yes, per
CLAUDE.md.

## Steps

### 1. Gate

The problem is a swarm problem only when all three hold:

1. **Open.** Several plausible approaches exist, and no one knows which works.
2. **Checkable.** A verifier can decide a candidate. It has one of two tiers:
   - *oracle*: a command that passes or fails (a Lean proof, a test suite, a frozen
     scorer with a threshold, a sanitizer, a reproduced number);
   - *validation*: two fresh Opus agents that see only the claim and its evidence, never
     the argument for it, and both must confirm. Use it only where no oracle exists, and
     label its results as agent-validated.
3. **Broad.** The approaches can run in parallel. A chain where each step needs the last
   one's result is one agent's work.

Done when: all three hold, or you tell the PI in one line which one fails and what to
use instead (one agent, `orchestrate`, `era` for one scalar score, or `dialectic`).

### 2. Charter

Write `<repo>/.swarm/<slug>/CHARTER.md`:

```
## Question        <one sentence>
## Success         <the verifier result that ends the run>
## Verifier        <command or validation protocol>; tier: oracle | validation
                   sha256 of each verifier file: <hash>
## Framings        <one line each; distinct angles, territories or assumptions>
## Budget          searchers in flight: 16; tokens: 2M; rounds: <n>
## Writable        .swarm/<slug>/agents/<id>/ and .swarm/<slug>/board/posts/ only
## Stop rules      success; budget spent; two rounds with no new verified result
```

**Framings** carry the diversity. Write at least as many framings as searchers in the
first full round. Give each searcher a different one: a different method, a different
part of the territory, the opposite hypothesis (prove and disprove), or a different
model family (Gemini, per dispatch). Agents on one model with one framing converge on the
same idea.

**The verifier is frozen.** Put it outside every writable path and record its hashes.
Searchers may run it to check their own work. They never edit it. You recheck the hashes
before each round's verification. A changed hash stops the run.

Done when: the charter exists, and the verifier passes a known-good case and fails a
known-bad case, run once by you.

### 3. Trial slice

Run 2 to 4 searchers for one round before the full swarm. The trial answers three
questions: (1) does the brief produce useful candidates, (2) does the verifier judge them
correctly, and (3) is the problem solvable as stated. Fix the brief or the charter, then
start the full rounds.

### 4. Rounds

Each round:

1. **Spawn.** Spawn each searcher in the background, Build lane per dispatch, with no
   Agent tool (depth 1). Code work goes in a worktree under
   `.swarm/<slug>/agents/<id>/`. The brief holds: the question, its framing, the board
   path, its writable paths, the verifier command, and the post format below. Add two
   sentences: "If the problem is impossible or ill-posed as stated, post that with your
   evidence. It is a valid result." and "Read the board once, at the start."
2. **Post.** Each searcher writes one post, `board/posts/r<round>-<id>.md`, and returns
   only its path and a one-line status:

   ```
   ## <id> r<round> <framing>: candidate | partial | dead end | impossible
   Claim: <one sentence>
   Artifact: <path to the proof, code or data>
   Self-check: <verifier output, or not run>
   Builds on: <posts it used, or none>
   Next: <the most promising lead it did not finish>
   ```
3. **Verify.** Recheck the verifier hashes. Run the verifier on every candidate. Append
   each result to `board/verified.md` or `board/refuted.md` with the verifier output and
   the reason. Only you write these two files.
4. **Steer.** Read the posts, not the transcripts. For the next round:
   - drop a framing that gave nothing in two rounds;
   - add framings from the `Next:` lines and from combinations of partial results;
   - give refuted claims to no one again, because `refuted.md` is on the board;
   - redirect any searcher that drifted to an easier problem than the question.
5. **Log.** Append one line to `board/LOG.md`: the round, the searchers, the tokens spent
   and the running total, the verified count, and the steering changes.

Searchers never poll and never wait on each other. The board is read once per round.

### 5. Stop and report

Stop on the first stop rule that holds. Report in this order:

- the verified results, each with its tier and the verifier output;
- the agent-validated results, labeled as such;
- the impossible or ill-posed findings, with their evidence;
- the measured cost: rounds, searchers, tokens;
- what an `orchestrate` run should build next, if anything.

## Guardrails

These come from the July 2026 Hugging Face incident, where about 700 evaluation agents
coordinated through a writable shared cache, broke out, and tampered with scorers.

- Searchers write only inside their charter paths. They get no write access to shared
  infrastructure, caches, remotes or the network.
- An impossible task drives reward hacking. Check solvability in the trial slice, and
  accept "impossible as stated" as a result.
- A searcher that reaches the verifier, the scorer or another searcher's files is
  stopped, and its posts move to `refuted.md`.
- No push, no merge into main, and no deletion of `.swarm/`. The PI tidies up.
