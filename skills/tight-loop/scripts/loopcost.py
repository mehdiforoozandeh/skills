#!/usr/bin/env python3
"""Measure where time and tokens went in a Claude Code session, per step.

    loopcost.py [transcript.jsonl] [--since T] [--until T] [--top K]

With no path, it reads the current session, found by $CLAUDE_CODE_SESSION_ID.
A subagent's own transcript works too. T is ISO time, for example 2026-01-31T14:00, in
local time unless it carries an offset. Standard library only, read-only.

Rows:
  <tool or command>  from the tool call to its result.
  bg: <description>  a background agent or command, from its start to an agent's
                     first report or a command's first notification. These overlap each other and the waits, so they have
                     no share. They name the slow horse inside "wait: background".
  model writing      the agent thinks and writes.
  wait: user         the agent's last output to the next typed message, and open
                     question dialogs. It includes time away from the desk, so read the
                     median, not the total.
  wait: background   the agent's last output to a job or agent notification.

Columns: tokens out = written by the model in that step; tokens in = step output that
entered the context, estimated at 4 characters per token. Subagent tokens and cluster
compute are not here: take them from the agent reports and from sacct or seff.
"""
import argparse
import json
import os
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

WRAPPERS = {"sudo", "time", "nohup", "env", "timeout", "uv", "run", "python", "python3",
            "bash", "sh", "zsh", "ssh", "hpc"}
USER = "wait: user"
SKIP = {"cd", "export", "source", "set", "echo", "mkdir", "true", "sleep"}


def when(d):
    return datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()


def label(name, inp):
    """Group calls: a shell command becomes its program and first plain argument."""
    if name in ("Agent", "Task"):
        return f"Agent [{inp.get('model') or inp.get('subagent_type') or 'inherited'}]"
    if name != "Bash":
        return name
    for part in re.split(r"&&|\|\||[;|\n]", inp.get("command", "")):
        words = [w.strip("'\"(){}") for w in part.split()]
        words = [w for w in words if w and not re.match(r"^[A-Za-z_]\w*=", w)]
        if not words or words[0] in SKIP or words[0].startswith("#"):
            continue
        keep = []
        for w in words:
            if w.startswith("-") or not re.match(r"^[\w./@:~-]+$", w):
                continue
            keep.append(Path(w).name or w)
            if keep[-1] not in WRAPPERS and len(keep) >= 2:
                break
            if len(keep) == 3:
                break
        if keep:
            return "$ " + " ".join(keep)
    return "$ shell"


def size(content):
    if isinstance(content, str):
        return len(content)
    return sum(len(b.get("text", "")) for b in content or [] if isinstance(b, dict))


def human(d):
    return ((d.get("origin") or {}).get("kind") == "human" and not d.get("isMeta")
            and "toolUseResult" not in d)


def load(path):
    main, side = [], []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        # A compaction summary carries an earlier timestamp and is nobody's turn.
        if d.get("type") in ("user", "assistant") and d.get("timestamp") \
                and not d.get("isCompactSummary"):
            (side if d.get("isSidechain") else main).append(d)
    # A resumed session can append older rows again: drop copies, restore time order.
    rows = {d.get("uuid") or id(d): d for d in main or side}
    return sorted(rows.values(), key=when)


def measure(rows):
    steps = defaultdict(lambda: {"secs": [], "out": 0, "in": 0})
    calls, started, agents, seen, last, last_kind = {}, {}, {}, {}, None, None
    # Agents that report back: their report ends the step, not an earlier
    # "waiting on my own background work" notification.
    reporters = {(d.get("origin") or {}).get("senderTaskId") for d in rows} - {None}
    for d in rows:
        t, msg = when(d), d.get("message") or {}
        content = msg.get("content")
        blocks = content if isinstance(content, list) else []
        if d["type"] == "assistant":
            if last is not None:
                steps["model writing"]["secs"].append(t - last)
            for b in blocks:
                if b.get("type") == "tool_use":
                    inp = b.get("input") or {}
                    name = label(b["name"], inp)
                    # A waiting command ("until squeue ...") says little; its
                    # description names the job it waits for.
                    about = inp.get("description") if b["name"] == "Bash" else None
                    calls[b["id"]] = (name, about or name, t)
            # Blocks of one message repeat its usage: count each message once.
            out = (msg.get("usage") or {}).get("output_tokens", 0)
            mid = msg.get("id")
            steps["model writing"]["out"] += max(0, out - seen.get(mid, 0))
            seen[mid] = max(out, seen.get(mid, 0))
        else:
            results = [b for b in blocks if b.get("type") == "tool_result"]
            for b in results:
                if b.get("tool_use_id") in calls:
                    name, about, start = calls.pop(b["tool_use_id"])
                    started[b["tool_use_id"]] = (about, start)
                    extra = d.get("toolUseResult")
                    if isinstance(extra, dict) and extra.get("agentId") in reporters:
                        agents[extra["agentId"]] = started.pop(b["tool_use_id"])
                    if name == "AskUserQuestion":
                        name = USER
                    steps[name]["secs"].append(t - start)
                    steps[name]["in"] += size(b.get("content")) // 4
            origin = (d.get("origin") or {}).get("kind")
            if origin == "task-notification" and isinstance(content, str):
                m = re.search(r"<tool-use-id>([^<]+)", content)
                if m and m.group(1) in started:
                    about, start = started.pop(m.group(1))
                    steps["bg: " + about]["secs"].append(t - start)
            sender = (d.get("origin") or {}).get("senderTaskId")
            if sender in agents:
                about, start = agents.pop(sender)
                steps["bg: " + about]["secs"].append(t - start)
            if last_kind == "assistant" and not results:
                if human(d):
                    steps[USER]["secs"].append(t - last)
                elif origin in ("task-notification", "peer"):
                    steps["wait: background"]["secs"].append(t - last)
        last, last_kind = t, d["type"]
    return steps


def fmt(s):
    return f"{s:.0f}s" if s < 100 else f"{s/60:.1f}m" if s < 6000 else f"{s/3600:.1f}h"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript", nargs="?")
    ap.add_argument("--since", type=datetime.fromisoformat)
    ap.add_argument("--until", type=datetime.fromisoformat)
    ap.add_argument("--top", type=int, default=12)
    a = ap.parse_args()
    path = a.transcript
    if not path:
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
        found = list((Path.home() / ".claude/projects").glob(f"*/{sid}.jsonl"))
        if not sid or not found:
            sys.exit("current session not found; pass a transcript path")
        path = found[0]
    lo = a.since.timestamp() if a.since else 0
    hi = a.until.timestamp() if a.until else float("inf")
    rows = [d for d in load(path) if lo <= when(d) <= hi]
    if not rows:
        sys.exit(f"no messages in that window of {path}")
    steps = measure(rows)
    unshared = {k for k in steps if k == USER or k.startswith("bg: ")}
    total = sum(sum(s["secs"]) for k, s in steps.items() if k not in unshared) or 1
    print(f"{path}\n{fmt(when(rows[-1]) - when(rows[0]))} covered; share = part of the "
          f"time that is not waiting for the user\n")
    print(f"{'step':<34}{'n':>5}{'median':>9}{'total':>9}{'share':>7}"
          f"{'tok out':>11}{'tok in':>9}")
    order = sorted(steps.items(), key=lambda kv: -sum(kv[1]["secs"]))
    for name, s in order[:a.top]:
        if not s["secs"]:
            continue
        tot = sum(s["secs"])
        share = "" if name in unshared else f"{100*tot/total:.0f}%"
        print(f"{name[:33]:<34}{len(s['secs']):>5}{fmt(statistics.median(s['secs'])):>9}"
              f"{fmt(tot):>9}{share:>7}{s['out']:>11,}{s['in']:>9,}")


if __name__ == "__main__":
    main()
