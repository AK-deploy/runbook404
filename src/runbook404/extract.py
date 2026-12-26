"""Alert rules and their runbook links from YAML text. Works on text, so Helm and Jinja templates can be read too.
usage: extract.py INDEX.jsonl FILES OUT.json"""
import collections, ipaddress, json, re, sys
from pathlib import Path
from urllib.parse import urlsplit

ALERT = re.compile(r"^(\s*)(?:- )?\s*[\"']?alert[\"']?:\s*[\"']?([^\"'\n#]+?)[\"']?\s*(?:#.*)?$")
LINK = re.compile(r"[\"']?runbook(?:_?url)?[\"']?:\s*(.*)$", re.I)
PLACE = re.compile(r"example\.(com|org|net|io)|your|<|>|localhost|TODO|changeme|company\.|\bacme\b|placeholder|my-?(org|company|wiki)|\.example\b|mycompany|xxx|foo\.bar", re.I)


def classify(u):
    """-> absent / template / not a url / placeholder / private / check"""
    if not u or u in ("null", "~", "''", '""', "TBD", "N/A", "none"): return "empty"
    if re.search(r"\{\{|\{%|\$\{|\$[A-Za-z(]|%\(|\}\}", u): return "template"
    if not re.match(r"https?://[^\s/]+", u): return "not a url"
    if PLACE.search(u): return "placeholder"
    try: h = urlsplit(u).hostname or ""
    except ValueError: return "not a url"
    try: return "private" if not ipaddress.ip_address(h).is_global else "check"
    except ValueError: pass
    if "." not in h or h.endswith((".local", ".internal", ".lan", ".corp", ".intra", ".home", ".svc", ".test", ".localdomain", ".invalid", ".home.arpa")): return "private"
    return "check"


def rules(text):
    """-> [(alert name, runbook value or None)]"""
    out = []; cur = None; ind = 0; L = text.splitlines()
    for i, l in enumerate(L):
        if (m := ALERT.match(l)): cur = [m.group(2).strip(), None]; out.append(cur); continue
        if cur and (m := LINK.search(l)) and not l.lstrip().startswith("#") and cur[1] is None:
            v = m.group(1).strip()
            if re.fullmatch(r"[>|][-+]?", v) and i + 1 < len(L): v = L[i + 1].strip()
            v = re.sub(r"\s+#.*$", "", v).strip().strip("\"'").strip()
            if re.match(r"https?://", v) and "{{" not in v and "{%" not in v: v = re.split(r"[\"'\s\\]", v)[0].rstrip(",;}")   # rules inside JSON or code
            cur[1] = v
    return [tuple(x) for x in out]


if __name__ == "__main__":
    rows = [json.loads(l) for l in open(sys.argv[1])]; F = []; U = collections.defaultdict(lambda: {"repos": set(), "alerts": set(), "n": 0}); st = collections.Counter(); seen = {}
    for r in rows:
        p = Path(sys.argv[2]) / r["sha"]
        if not p.exists(): continue
        if r["sha"] not in seen: seen[r["sha"]] = rules(p.read_text("utf8", "replace"))
        R = seen[r["sha"]]
        if not R: continue
        F.append({"repo": r["repo"], "path": r["path"], "sha": r["sha"], "rules": len(R), "links": [(a, u, classify(u)) for a, u in R if u is not None]})
        for a, u in R:
            k = "no link" if u is None else classify(u); st[k] += 1
            if k == "check": U[u]["repos"].add(r["repo"]); U[u]["alerts"].add(a); U[u]["n"] += 1
    json.dump({"files": F, "urls": {u: {"n": v["n"], "repos": sorted(v["repos"]), "alerts": sorted(v["alerts"])[:5]} for u, v in U.items()}}, open(sys.argv[3], "w"))
    H = collections.Counter(urlsplit(u).hostname for u in U)
    print(len(F), "files", len({f["repo"] for f in F}), "repos", st, len(U), "urls", H.most_common(25))
