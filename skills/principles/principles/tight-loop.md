# tight-loop

## Principle
Most development is a loop: make a change, observe the outcome, get feedback, refine. The
speed of that loop limits how fast the work evolves. Gain the most value per cycle for
the least TTC, i.e. time, tokens and compute.

- Measure what each step of the loop costs. A team of horses is only as fast as its
  slowest horse, so fix the slowest step first.
- The default order of importance is time, then tokens, then compute. Change the order
  when another one is the real constraint.
- In development, an evaluation must be accurate enough to point to the right next step,
  and fast enough not to limit the loop. A faster alternative is acceptable once it is
  shown to agree with the full one. Publication numbers come from the full one.

The procedure is the `tight-loop` skill.

## Why
Each cycle teaches one thing. A cycle that takes half the time teaches twice as much per
day. Effort spent on a step that is not the bottleneck does not make the cycle faster.

## Checks
- What are the steps of this loop, and which one is the slowest? Is that measured?
- Does the slow step have to run in full to make the next decision?
- If a proxy replaces it, what shows that the proxy gives the same decision?
- Which parts of the cycle can run at the same time?
- Are there enough cycles left to pay back the time spent on the fix?

`iterative-deployment` asks for few iterations. Those are deliveries that take days. This
principle is about the many short cycles inside one delivery.
