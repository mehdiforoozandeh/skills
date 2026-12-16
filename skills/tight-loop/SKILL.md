---
name: tight-loop
description: >-
  Speed up an iterative loop (change, observe, get feedback, refine): measure the time,
  tokens and compute of each step, find the bottleneck, and fix it, for example with a
  fast proxy eval shown to agree with the full one. Use before the third pass of the same
  loop, or when a loop feels slow or costly. Triggers: "tight loop", "optimize the loop",
  "TTC", "slowest horse", "this takes too long to iterate", "pilot chromosomes".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.0"
---

# tight-loop: more value per cycle, less TTC

TTC is time, tokens and compute, the three currencies of building. A loop is a team of
horses: it runs at the pace of the slowest one. So measure every step, fix the slowest
step first, and leave the rest alone.

**Priority: time > tokens > compute.** This is the default. Change it when another
currency is the real limit (a usage cap is near, the allocation is nearly spent, the
queue is full), and say so in one line.

Time means wall-clock time of one cycle, from one change to the next decision. The
user's own minutes are part of it.

## 1. Map

If the session holds several loops, pick the one with the most cycles left. Write the
steps of one cycle in order, from the change to the next decision, for example:
edit → sync → queue → train → eval → plot → user looks → next edit. Include the steps
that hide: queue time, agents that re-read the same files, and the user's review.

State the **decision** the loop makes (keep or drop a change, pick a direction). Every
later step is judged by whether it still gives that decision correctly.

Done when each step has a name and the decision is one sentence.

## 2. Measure

Take numbers from records of the last 2 to 3 cycles. Guess only where no record exists,
and mark the guess.

- **Time and tokens in this session:**
  `python3 ~/.claude/skills/tight-loop/scripts/loopcost.py --since <start of the window>`.
  It reads the session transcript and prints time and tokens per step. When a subagent
  runs the cycle, pass that agent's transcript path.
  `--help` explains each row.
- **Subagent tokens:** the usage in each agent's final notification. It is one
  total per agent; do not split it into steps by guess.
- **Cluster jobs:** `sacct -j <ids> -o JobName,Submit,Start,End,Elapsed,CPUTimeRAW,ReqTRES`.
  Start minus Submit is queue time. Report queue time and run time as two steps.
- **Inside one slow script:** profile it before you change it.

Write one table: step, time, tokens, compute, share of the cycle's time. Mark the slowest
step, the most token-hungry step and the most compute-hungry step.

Done when the table accounts for most of the cycle's wall-clock time.

## 3. Pick the fix

Work on the bottleneck of the top-priority currency. Check the payoff first:

`time saved per cycle × cycles left > time to build the fix`

Cycles left is usually a guess, so give the break-even instead: "pays back after 2 cycles".
A step that takes 10% of the cycle can save at most 10%. If no fix pays back, say so and
continue the loop as it is. That is a valid result.

Try these in order. The first four leave the decision unchanged, so they need no
validation:

1. **Remove it.** If the step's output never changes the next decision, stop running it.
2. **Fail early.** Run the cheapest check that can reject a change first. Stop a run as
   soon as its rejection is certain, for example a later seed when every seed must pass
   and one failed. Stopping on a likely result is a proxy (5).
3. **Overlap it.** Run independent variants, agents and jobs at the same time, up to the
   free slots: a job past the limit queues, and your own other jobs can block the loop.
   Start the next cycle's work that does not depend on the pending result.
4. **Reuse it.** Cache what did not change. Keep a warm allocation or process. Vectorize
   or fix the slow function the profile shows.
5. **Shrink it.** Use a proxy: less data, fewer steps, a smaller model, fewer seeds. This
   changes the result, so validate it (step 4).

For the other bottlenecks:

- **Tokens:** let a script do repeated work, write long output to a file and print the
  summary, and route agents with `dispatch`.
- **Compute:** stop losing runs early, and request only what `seff` shows the job uses.
- **The user's review:** show several variants in one view, before and after side by
  side, with one question. Check your own output first, so that no cycle is spent on a
  defect you could have caught.

## 4. Validate a proxy

A proxy is a cheaper stand-in for the full eval, for example scores on a few pilot
chromosomes in place of genome-wide scores. It is good enough when it leads to the **same
next decision**. Its absolute numbers may differ.

1. Take at least 5 variants that already have full results, from clearly bad to best,
   with some close pairs. Score the proxy on their saved outputs or checkpoints, which
   costs almost nothing. With fewer than 5, get the missing full results in parallel in the background,
   and treat the proxy as provisional until they land.
2. Before you look, write down the bar. Default: the proxy orders every pair the same
   way as the full eval, for each pair whose full gap is larger than the full eval's
   seed-to-seed noise.
3. Measure the proxy's **resolution**, i.e. the smallest difference it can tell from
   noise. Default: twice the standard deviation of the paired difference across seeds or
   subsets. A smaller difference is a tie. Send a tie that matters to the full eval.
4. If it misses the bar, enlarge the proxy or choose a more representative subset, then
   repeat. Do not lower the bar.

Rules while the proxy is in use:

- Compare both arms on the same proxy. Never compare a proxy score with a full score.
- Draw the proxy from validation data. A choice tuned on test data leaks the test set.
- Re-check it against the full eval at each milestone, when the method changes in kind,
  and when proxy scores rise for many cycles. A loop can overfit its own proxy.
- Label every proxy number "proxy". Paper, report and final claims use the full eval.

Log the proxy, its agreement, its resolution and its speed-up in `DECISIONS.md`. The
choice of a dev proxy is yours. The final metric is the user's, and inside `bitesize`
the proxy is too.

## 5. Re-measure and go on

Run one cycle and measure it again. Report one line: the cycle time before and after, the
fix, and the new bottleneck. Return to step 3 only if the new bottleneck passes the
payoff check. Then go back to the real work. Tuning the loop also spends TTC.

Measure again when the loop changes, or when a cycle takes clearly longer than the last
measurement.
