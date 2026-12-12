#!/usr/bin/env python3
"""Survey every branch that is ahead of the base branch, read-only.

Usage: survey.py REPO [--base origin/main] [--no-fetch] [--pairs N] [--json OUT]

It never writes to the repo, except `git fetch --prune` (skip with --no-fetch).
Output: a markdown report on stdout; with --json, the full data to OUT.

Columns, for each leaf (a branch tip that no other branch contains):
  ahead     commits on the leaf that the base lacks
  real      of those, commits whose patch the base lacks (git cherry '+')
  own       commits that no other leaf carries
  files     files changed since the merge base
  vs-base   'clean', or the files a merge into the base would conflict on
  worktree  the worktree that has it checked out, and 'dirty' if it has
            uncommitted changes

It also lists every open and draft pull request (through `gh`, when the repo
has a GitHub remote), with where its head branch stands: a leaf, subsumed by
a leaf, already in the base, or missing; and the PR it is stacked on, when its
base is another PR's head branch.
"""
import argparse, json, os, subprocess, sys
from itertools import combinations


def git(repo, *args, ok=(0,)):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if p.returncode not in ok:
        sys.exit(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.returncode, p.stdout


def out(repo, *args):
    return git(repo, *args)[1]


def merge_conflicts(repo, a, b):
    """Files a merge of a and b would conflict on; [] when it merges clean."""
    rc, o = git(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages",
                a, b, ok=(0, 1))
    return [] if rc == 0 else [l for l in o.splitlines()[1:] if l]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--pairs", type=int, default=40,
                    help="test leaf-vs-leaf conflicts when there are at most N leaves")
    ap.add_argument("--json")
    a = ap.parse_args()
    repo, base = os.path.abspath(a.repo), a.base
    remote = base.split("/")[0] if "/" in base else "origin"

    if not a.no_fetch:
        # Only the base's own remote: other remotes (a cluster mirror, say) may
        # need a login, and their branches are not candidates for this base.
        git(repo, "fetch", "--prune", "--quiet", remote)
    base_sha = out(repo, "rev-parse", base).strip()

    # Branch names grouped by tip. A local branch and its origin copy with the
    # same tip collapse into one entry.
    refs = out(repo, "for-each-ref", "refs/heads", f"refs/remotes/{remote}",
               "--format=%(refname:short)\t%(objectname)\t%(committerdate:short)"
               "\t%(authorname)\t%(subject)")
    tips = {}
    for line in refs.splitlines():
        name, sha, date, author, subj = (line.split("\t") + [""] * 5)[:5]
        if name.endswith("/HEAD") or name == base or "/" not in name and name == "origin":
            continue
        t = tips.setdefault(sha, {"sha": sha, "names": [], "date": date,
                                  "author": author, "subject": subj})
        t["names"].append(name)

    # Commits each tip has that the base lacks.
    merged, ahead = [], {}
    for sha, t in tips.items():
        commits = out(repo, "rev-list", f"{base_sha}..{sha}").split()
        if commits:
            t["commits"] = set(commits)
            ahead[sha] = t
        else:
            merged.append(t)

    # A tip that another tip contains is subsumed: merging the container brings it.
    contained_in = {}
    for sha in ahead:
        for other, t in ahead.items():
            if other != sha and sha in t["commits"]:
                contained_in.setdefault(sha, []).append(other)
    leaves = {s: t for s, t in ahead.items() if s not in contained_in}

    # Worktrees, and whether each has uncommitted changes.
    wt, cur = {}, {}
    for line in out(repo, "worktree", "list", "--porcelain").splitlines() + [""]:
        if not line:
            if cur.get("branch"):
                wt[cur["branch"]] = cur
            cur = {}
        elif line.startswith("worktree "):
            cur["path"] = line[9:]
        elif line.startswith("branch refs/heads/"):
            cur["branch"] = line[18:]
        elif line.startswith("prunable"):
            cur["prunable"] = True

    def worktree_of(t):
        for n in t["names"]:
            w = wt.get(n)
            if w:
                if w.get("prunable") or not os.path.isdir(w["path"]):
                    return {"path": w["path"], "state": "missing"}
                rc, st = git(w["path"], "status", "--porcelain", ok=(0, 128))
                return {"path": w["path"], "state": "dirty" if st.strip() else "clean"}
        return None

    for sha, t in leaves.items():
        others = set().union(*(o["commits"] for s, o in leaves.items() if s != sha))
        t["ahead"] = len(t["commits"])
        t["own"] = len(t["commits"] - others)
        cherry = out(repo, "cherry", base_sha, sha).split("\n")
        t["real"] = sum(1 for l in cherry if l.startswith("+"))
        mb = out(repo, "merge-base", base_sha, sha).strip()
        t["behind"] = int(out(repo, "rev-list", "--count", f"{mb}..{base_sha}"))
        t["files"] = [l for l in out(repo, "diff", "--name-only", mb, sha).splitlines() if l]
        t["conflicts_base"] = merge_conflicts(repo, base_sha, sha)
        t["worktree"] = worktree_of(t)
        t["subsumes"] = sorted(n for s, o in ahead.items()
                               if sha in contained_in.get(s, []) for n in o["names"])

    # Leaf-vs-leaf: only leaves that merge clean into the base. A leaf that
    # already conflicts with the base needs rework first, and its pairs are noise.
    clean = [s for s, t in leaves.items() if not t["conflicts_base"]]
    pair_conflicts = []
    if len(clean) <= a.pairs:
        for x, y in combinations(clean, 2):
            c = merge_conflicts(repo, x, y)
            if c:
                pair_conflicts.append({"a": leaves[x]["names"][0],
                                       "b": leaves[y]["names"][0], "files": c})

    # Open and draft pull requests, read through gh. Skipped when gh fails.
    prs = []
    p = subprocess.run(["gh", "pr", "list", "--state", "open", "--limit", "500", "--json",
                        "number,title,isDraft,headRefName,baseRefName,isCrossRepository,updatedAt"],
                       cwd=repo, capture_output=True, text=True)
    pr_note = None if p.returncode == 0 else f"gh pr list failed: {p.stderr.strip()[:200]}"
    if p.returncode == 0:
        name2sha = {n: sha for sha, t in tips.items() for n in t["names"]}
        leaf_of = {}
        for s_, t in leaves.items():
            for n in t["names"]:
                leaf_of[n] = t["names"][0]
        head2pr = {}
        raw = json.loads(p.stdout)
        for pr in raw:
            head2pr.setdefault(pr["headRefName"], pr["number"])
        for pr in raw:
            h = pr["headRefName"]
            sha = None if pr["isCrossRepository"] else (name2sha.get(f"origin/{h}") or name2sha.get(h))
            if pr["isCrossRepository"]:
                where = "fork"
            elif sha is None:
                where = "branch missing"
            elif sha in leaves:
                where = "leaf"
            elif sha in contained_in:
                where = "subsumed by " + ahead[contained_in[sha][0]]["names"][0]
            else:
                where = "in base"
            stacked = head2pr.get(pr["baseRefName"]) if pr["baseRefName"] != base.split("/")[-1] else None
            prs.append({**pr, "where": where, "stacked_on": stacked})

    # Markdown report.
    order = sorted(leaves.values(), key=lambda t: t["date"], reverse=True)
    print(f"# Branch survey of {repo}\n")
    print(f"Base: {base} at {base_sha[:10]}. Tips ahead of base: {len(ahead)}. "
          f"Leaves: {len(leaves)}. Subsumed: {len(contained_in)}. "
          f"Tips with nothing to merge: {len(merged)}.\n")
    print("| leaf | date | ahead | real | own | behind | files | vs-base | worktree | subsumes |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for t in order:
        cb = "clean" if not t["conflicts_base"] else f"CONFLICT ({len(t['conflicts_base'])}): " + ", ".join(t["conflicts_base"][:3])
        w = t["worktree"]
        ws = "-" if not w else f"{w['state']}: {w['path']}"
        print(f"| {', '.join(t['names'])} | {t['date']} | {t['ahead']} | {t['real']} | "
              f"{t['own']} | {t['behind']} | {len(t['files'])} | {cb} | {ws} | "
              f"{len(t['subsumes'])} |")
    hot = {}
    for t in leaves.values():
        for f in t["conflicts_base"]:
            hot[f] = hot.get(f, 0) + 1
    if hot:
        print("\n## Files that conflict with the base, by number of leaves\n")
        for f, n in sorted(hot.items(), key=lambda x: -x[1])[:15]:
            print(f"- {n}  {f}")
    print("\n## Conflicts between leaves that merge clean into the base\n")
    if len(clean) > a.pairs:
        print(f"Not tested: {len(clean)} clean leaves > --pairs {a.pairs}.")
    elif pair_conflicts:
        for p in pair_conflicts:
            print(f"- {p['a']} x {p['b']}: {', '.join(p['files'][:5])}")
    else:
        print("None.")

    print("\n## Open pull requests\n")
    if pr_note:
        print(pr_note)
    elif not prs:
        print("None.")
    else:
        print("| PR | draft | head | base | head branch | updated | title |")
        print("|---|---|---|---|---|---|---|")
        for pr in sorted(prs, key=lambda x: x["number"]):
            base_s = pr["baseRefName"] + (f" (on #{pr['stacked_on']})" if pr["stacked_on"] else "")
            print(f"| #{pr['number']} | {'yes' if pr['isDraft'] else 'no'} | {pr['headRefName']} | "
                  f"{base_s} | {pr['where']} | {pr['updatedAt'][:10]} | {pr['title'][:60]} |")

    if a.json:
        for t in list(ahead.values()):
            t["commits"] = sorted(t["commits"])
        with open(a.json, "w") as f:
            json.dump({"repo": repo, "base": base, "base_sha": base_sha,
                       "leaves": order, "pair_conflicts": pair_conflicts,
                       "subsumed": {ahead[s]["names"][0]: [ahead[o]["names"][0] for o in c]
                                    for s, c in contained_in.items()},
                       "merged": [t["names"] for t in merged], "prs": prs}, f, indent=1, default=list)


if __name__ == "__main__":
    main()
