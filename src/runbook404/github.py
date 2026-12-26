"""Ask GitHub's API for the linked files, 40 at a time, instead of opening each page.   usage: github.py EXTRACT.json PAGES.jsonl
A repository that can't be seen may be private: that is not the same as a dead link, so it gets its own status."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urldefrag
from runbook404.check import GH, anchors


def query(items):
    q = []
    for i, (p, o, r, e) in enumerate(items):
        q.append(f"a{i}: repository(owner: {json.dumps(o)}, name: {json.dumps(r)}) {{ nameWithOwner defaultBranchRef {{ name }} object(expression: {json.dumps(e)}) {{ __typename ... on Blob {{ text }} }} }}")
    return "{ " + " ".join(q) + " }"


def ask(items):
    p = subprocess.run(["gh", "api", "graphql", "-f", "query=" + query(items)], capture_output=True, text=True)
    try: d = json.loads(p.stdout).get("data")
    except ValueError: d = None
    if d is None:
        if len(items) == 1: return []
        m = len(items) // 2; return ask(items[:m]) + ask(items[m:])
    out = []
    for i, (page, o, r, e) in enumerate(items):
        x = d.get(f"a{i}")
        if x is None: out.append({"page": page, "status": "repository not visible", "final": None, "anchors": None}); continue
        b = x["object"]; moved = x["nameWithOwner"].lower() != f"{o}/{r}".lower()
        if b is None: out.append({"page": page, "status": 404, "final": None, "anchors": None, "repo": x["nameWithOwner"], "default": (x["defaultBranchRef"] or {}).get("name")}); continue
        md = re.search(r"\.(md|markdown)$", e, re.I)
        out.append({"page": page, "status": 200, "final": x["nameWithOwner"] if moved else None, "anchors": sorted(anchors(b["text"], True)) if md and b.get("text") else None})
    return out


if __name__ == "__main__":
    P = sorted({urldefrag(u)[0] for u in json.load(open(sys.argv[1]))["urls"]}); done = {json.loads(l)["page"] for l in open(sys.argv[2])} if os.path.exists(sys.argv[2]) else set()
    todo = []
    for p in P:
        m = GH.match(p)
        if m and p not in done: todo.append((p, m[1], m[2], unquote(m[3]) + ":" + unquote(m[4].split("?")[0]).strip("/")))
    print(len(P), "pages,", len(todo), "files on GitHub", flush=True)
    with ThreadPoolExecutor(3) as ex, open(sys.argv[2], "a") as f:
        run = lambda items: [x for r in ex.map(ask, [items[i:i + 40] for i in range(0, len(items), 40)]) for x in r]
        R = {x["page"]: x for x in run(todo)}
        for n in (1, 2, 3):                                        # a branch name can contain slashes: feature/x/docs/a.md
            again = []
            for p, o, r, e in todo:
                b, _, path = e.partition(":"); s = path.split("/")
                if R.get(p, {}).get("status") == 404 and len(s) > n: again.append((p, o, r, "/".join([b] + s[:n]) + ":" + "/".join(s[n:])))
            for x in run(again):
                if x["status"] == 200: R[x["page"]] = x
        f.writelines(json.dumps(x) + "\n" for x in R.values())
