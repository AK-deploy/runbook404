"""usage: summary.py EXTRACT.json PAGES.jsonl > summary.json"""
import collections, json, re, sys
from urllib.parse import urldefrag, urlsplit
from runbook404.check import GH, result

DEAD = {"404", "410", "no such host", "redirected to home page"}


def group(r):
    if r.startswith("opens"): return "section missing" if "missing" in r else "opens"
    return "dead" if r in DEAD else "cannot tell"


def main(a, b):
    d = json.load(open(a)); pages = {p["page"]: p for p in map(json.loads, open(b))}; U = {u: result(u, pages) for u in d["urls"] if urldefrag(u)[0] in pages}
    n = lambda c: dict(c.most_common()); per = collections.defaultdict(lambda: collections.Counter()); seen = set(); al = collections.Counter(); own = collections.Counter(); kinds = collections.Counter(); rule = collections.Counter(); R = set()
    for f in d["files"]:
        R.add(f["repo"]); 
        for name, u, k in f["links"]:
            if (f["repo"], name, u) in seen: continue
            seen.add((f["repo"], name, u)); kinds[k] += 1
            if u not in U or k != "check": continue
            g = group(U[u]); al[g] += 1; per[f["repo"]][g] += 1; m = GH.match(u)
            if m and f"{m[1]}/{m[2]}".lower() == f["repo"].lower(): own[g] += 1
    wide = sorted(((len(v["repos"]), u, U[u]) for u, v in d["urls"].items() if u in U and len(v["repos"]) >= 5), reverse=True)
    return {"files": len(d["files"]), "repos": len(R), "alerts with a link, once per repository": sum(kinds.values()), "kind of link": n(kinds), "checked": len(U), "missing pages": len(d["urls"]) - len(U),
            "urls": n(collections.Counter(map(group, U.values()))), "urls in detail": n(collections.Counter(U.values())), "alerts": n(al), "alerts pointing into their own repository": n(own),
            "repos checked": len(per), "repos with a dead link": sum(bool(c["dead"]) for c in per.values()), "repos with a dead link or missing section": sum(bool(c["dead"] or c["section missing"]) for c in per.values()), "repos where every link is dead": sum(set(c) == {"dead"} for c in per.values()),
            "used by 5+ repositories": {"urls": len(wide), "result": n(collections.Counter(group(r) for *_, r in wide)), "not opening": [w for w in wide if group(w[2]) != "opens"][:80]}}


if __name__ == "__main__": print(json.dumps(main(*sys.argv[1:3]), indent=1))
