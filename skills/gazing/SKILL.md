---
name: gazing
description: >-
  Look at a large biological omics dataset (epigenomic, transcriptomic, genomic) with
  fast statistics until something unexpected shows, then test it and write it up as a
  conjecture: a specific claim with evidence, limits and follow-ups. Triggers: "gaze at
  the data", "gazing", "look for something interesting in this data", "find conjectures",
  "what is surprising in this data".
license: MIT
metadata:
  author: Mehdi Foroozandeh
  version: "1.0"
---

# gazing: look at the data until it surprises you, then try to kill the surprise

Agents look at data with fast statistics, note what is unexpected, and hand on only what
survives an attack. The output is a **conjecture**: a specific claim that strong evidence
supports but no experiment has confirmed. It states the claim, the evidence, why it would
matter, and the follow-ups. The method follows Anthropic's Claude Conjectures (2026-12):
a gaze makes many **leads**, agents critique them, check novelty in the literature,
reproduce the analysis and grade importance, and a scientist keeps the few that hold.

A lead is cheap and a conjecture is expensive. Most leads die in step 5, and that is the
method working.

Load `dispatch` before any spawn, and `hpc-workspace` and `slurm-hpc` when the data is on
a cluster. Data stays where it lives. In a crux vault, load `crux` too.

## 1. Charter

Write `<repo>/gaze/<slug>/CHARTER.md` and agree it with the user in one batch:

- **Data**: each table or track set, where it lives, how many items, and what is excluded.
  Blind or test data is excluded at the read, never filtered later.
- **Aim**: biology (leads toward mechanisms, new data or wet-lab tests), or method (leads
  that change a model). It decides what "important" means in step 5.
- **Provenance**: sample metadata (what each sample is, even when the IDs are coded),
  known data defects already on record, and the annotation files the lenses need (GC,
  mappability, blacklist, genes, repeats).
- **The split**: a discovery set to gaze at and a confirmation set nobody opens until
  step 5, chosen now. Split by the axis the claim must generalize over. A chromosome split
  tests a claim across the genome; a cell-type, donor or lab split tests it across samples.
  Data that an earlier gaze already opened cannot confirm.
- **Budget**: compute (CPU or GPU hours), wall time, agent tokens, and the number of
  conjectures to stop at.

Done when the user accepted the charter, or said the defaults are fine.

## 2. Census: learn what is boring

A surprise means nothing until you know what normal looks like. On the discovery set,
measure the known structure and write `census.md`. If an earlier gaze on this data wrote
a census, check it against the files and reuse it.

1. **Marginals**: distributions, sparsity, tails, per item and per class.
2. **Noise**: the floor from technical replicates or pseudoreplicates (a random split of
   one sample's reads), the noise ceiling for any predictor, and noise correlation
   between neighbors.
3. **Covariates**: how much depth, lab or batch, read length, platform and processing
   explain of each summary statistic. Name the confounded pairs (for example lab and
   cell type).
4. **Known structure**: the mean across samples, the low-rank part, the correlation
   between modalities, and the scale of spatial or temporal correlation.
5. **Baseline model**: the simplest predictor that uses the known structure, built as a
   ladder that adds one feature group at a time (the cross-sample mean, then a few
   principal directions, then other modalities).

Build a cache first, so each later look takes minutes: the gaze is a loop, and
`tight-loop` applies. Write every number to `numbers.json` with the code that made it.

Done when every later lead can be stated as "X beyond the noise floor and beyond the
baseline".

## 3. Gaze

Look at what the baseline does not explain: residuals, outliers, discordance, rare
combinations. `references/lenses.md` lists the lenses, general and epigenomic. Use each
lens chosen in the charter, plus any that a finding opens.

Log every look in `leads.tsv`, including the ones that showed nothing:

`id | lens | observation | effect | noise floor | n | test | p or interval | code | status`

The count of looks is the multiple-testing burden; step 5 needs it. A lead is an
observation with a number, its size against the noise floor, and the code path. "This
looks odd" without a number is not a lead yet.

`n` is the count of independent units: cells, donors or studies, never bins or windows.
With millions of bins every p-value is tiny; the test runs across the units. When a lead
comes from one row or band of a table, keep the whole table with it.

**One agent or many.** One agent with a good cache covers a dozen lenses in a few CPU
hours. Run a `swarm` only when one agent cannot finish the lenses in the budget, for
example over many datasets: one lens or data slice per searcher, all on the same cache,
posting to `leads.tsv`. Give some searchers Gemini (per `dispatch`) for model diversity.
Searchers gaze; they never judge their own leads.

Done when every chosen lens ran, the budget for this step is spent, or leads stopped
coming for two rounds.

## 4. Pick the leads to attack

Rank the open leads by three grades, each low, medium or high:

- **Size**: the effect against the noise floor and the baseline.
- **Surprise**: how far it is from what the census and the field expect. A quick
  "known?" pass from the literature sets this grade; step 5 checks it properly.
- **Importance if true**: for the aim of the charter.

Take the top leads, up to five times the number of conjectures in the budget. Merge leads
that are one effect seen through two lenses.

## 5. Attack each lead

Agents that did not find a lead attack it (`dispatch`: the critic and the reproducer run
and judge, so Opus; the literature reader is Sonnet). Start with a desk critic: one agent
reads every picked lead against `references/artifacts.md` and the census, with no new
computation. Only the leads it cannot explain away go on to the four checks:

1. **Critic**: try to explain it away with every entry in `references/artifacts.md`
   that applies. Each explanation is tested with data, not argued.
2. **Reproducer**: rerun it from the lead's code and data paths alone. A number that does
   not come back kills the lead.
3. **Literature**: is it known? Search the literature, and in a crux vault the wiki
   (`crux-wiki`, `crux-litsearch`). Known is not dead: a known effect seen in new data
   is a different, smaller claim.
4. **Confirmation**: write the predictions for every surviving lead first, then open the
   confirmation set once, for all of them together, and test them. Record a failure as
   a failure.

Correct for the number of looks in `leads.tsv`: a permutation null or a false discovery
rate over all of them. Report how many leads were attacked and how many survived.

Done when each attacked lead is dead (with the reason), known, or survived all four.

## 6. Write the conjectures

Each survivor gets `conjectures/<n>-<slug>.md` from `templates/conjecture.md`. The title
is a hedged claim ("X may Y"). It says what is new over the known literature, and how
sure (high, moderate or low, with the reason). Every evidence block carries its
limitations and its data, inputs, method and outputs, so anyone can rerun it. Follow-ups
name three kinds: computation, new data, and wet-lab tests.

Write `GAZE.md` as the index: the charter in brief, the census, a table of conjectures,
the dead leads with one line each, the limits, and the decisions made with the options.
In a crux vault, each conjecture becomes a hypothesis with its evidence, and each dead
lead a dropped node.

Before you hand it over, check that every number in `GAZE.md` and the conjectures appears
in `numbers.json`. A number that does not is a bug: find its source or cut it.

Then stop. The user reads each conjecture and decides which become work. Nothing here is
confirmed; say "conjecture", never "finding" or "discovery".

## The record

```
gaze/<slug>/              (in a crux vault: cruxvault/results/<task id>/gaze/)
  CHARTER.md  census.md  numbers.json  leads.tsv
  conjectures/<n>-<slug>.md  GAZE.md  figs/  code/  JOBS.tsv
```

Code lives in the repo; big outputs stay on the cluster. Small JSON results come down,
and figures are drawn from them.
