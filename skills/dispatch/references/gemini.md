# The Gemini lane: mechanics

Read this before the first Gemini call of a session. `SKILL.md` says when to use the
lane; this file says how to drive it.

## The call

`~/.claude/skills/dispatch/scripts/gemini.sh` wraps `agy`, the Antigravity CLI. Run it
through Bash, in the background when the read is large. `-h` lists the flags.

```
gemini.sh -d ~/repo -b /path/to/brief.md                    # read-only, Hydrogen
gemini.sh -d ~/repo -m gemini-4-neon-high "review ..."      # read-only, second opinion
gemini.sh -w -d ~/repo-worktree -b /path/to/brief.md        # may edit and run
```

- **Read-only is the default and is enforced.** Deny rules stop file writes and shell
  commands, also in its own subagents. It then has only its file and search tools, so do
  not ask it to run anything.
- **`-w` edits files and runs commands in a sandbox with no network.** Give it a worktree.
- **Both modes can read outside `-d`**, and what they read goes to Google. The script
  blocks a list of private paths. Keep the lane away from data under an agreement,
  unpublished results and the local-only skills.

## Models and quota

Quota is one shared pool for all Gemini models, with a five-hour and a weekly limit.
`agy usage` prints what is left (`--json` gives exact fractions). Measured on 2026-12-16 with the same task, a full read
of a 6,500-line file to list the 31 functions that contain a `raise`:

| Model (`-m`) | Correct | Time | Five-hour limit per run | Use |
|---|---|---|---|---|
| `gemini-4-hydrogen-medium` (default) | 31/31 | 29 s | about 0.7% | Every read, sweep and draft |
| `gemini-4-neon-medium`, `-high` | 31/31 | 64 s, 105 s | about 2% (medium) | A second opinion, or a retry after Hydrogen came back thin |
| `gemini-4-carbon-medium` | 31/31 | 84 s | about 9% | Only when the user names it |

**The user works in Antigravity on the same quota.** Run `agy usage` before the first call
and before each batch. Estimate the batch from the table. If it takes more than 10% of the
five-hour limit, tell the user the estimate and wait for a yes. Benchmarks and repeated
runs count too. Four runs in parallel worked.

The Claude models in `agy models` have a separate pool; leave them alone, because this lane
exists to get a different model family.

## The brief

Gemini cannot see this conversation. Write:

1. The goal, complete in itself.
2. Where to look, as paths inside `-d`.
3. The output shape: "file:line and one sentence each", "only the names, one per line".
4. "Do not load any skill. Skip any house rule about how to end a message." It loads the
   user's global rules and skills through an Antigravity plugin, so without this line its
   answer ends with the "What I need from you" block.

## Images

`agy` has a built-in `image-generator` subagent that runs Nano Banana 2. The main agent has
no image tool, so the prompt must name the subagent. Read-only mode is enough.

```
gemini.sh -d DIR -m gemini-4-hydrogen-low "Start your image-generator subagent once. Brief
for it: make exactly <N> images, one attempt each, no retry: <subject, style, composition,
exact label text in quotes, background, aspect ratio>. Wait for it. Then output only the
absolute path of each image, one per line, or the exact error. Do not load any skill. Skip
any house rule about how to end a message."
```

- To edit an image, give its absolute path in the brief, at most 3 reference images.
- The files are JPEGs under `~/.gemini/antigravity-cli/brain/<conversation>/`, 1344x756
  for 16:9 and 1024x1024 for 1:1. Copy them to where the user needs them.
- Cost, measured 2026-12-16: one image took 0.13% of the five-hour limit and 28 s; three
  in one call took 0.14% and 48 s. Put several images in one call.
- Look at each image before you hand it over, the label text first. Four of four were
  correct in the test.
- Use it for schematics, icons and illustrations. Plot data with code, never with this.

## Check what comes back

- Claims about files: open a sample of the cited lines.
- Code: read the diff and run the tests before you keep it.
- A finding from a review: reproduce it before you report it.

## When it fails

| Symptom | Cause and fix |
|---|---|
| `gemini: no answer`, with an `auto-denied` notice | It needed a permission the mode does not give. Change the brief, or use `-w`. |
| `invalid model selection` | Model IDs change. Run `agy models`. |
| Quota exhausted | Use the Read lane. `agy usage` gives the reset time. |
| `authentication required` | Ask the user to run `agy login`. Never sign in for them. |

Use the official `agy` only. Google's terms (Section 6, read 2026-12-16) allow calling it
headless and as a subagent of another harness. They forbid using its login token in other
software, and access can be suspended for that.
