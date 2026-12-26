"""Alerts that popular projects ship today: does each runbook link lead somewhere?   usage: upstream.py > upstream.json"""
import json, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urldefrag
from runbook404.check import result, verdict
from runbook404.extract import classify, rules

SETS = {  # project -> (repository, which files)
    "kube-prometheus": ("prometheus-operator/kube-prometheus", r"^manifests/.*prometheusRule\.yaml$"),
    "Mimir": ("grafana/mimir", r"^operations/mimir-mixin-compiled/alerts\.yaml$"),
    "Loki": ("grafana/loki", r"^production/loki-mixin-compiled/alerts\.yaml$"),
    "Tempo": ("grafana/tempo", r"^operations/tempo-mixin-compiled/alerts\.yaml$"),
    "Thanos": ("thanos-io/thanos", r"^examples/alerts/alerts\.yaml$"),
    "OpenShift monitoring": ("openshift/cluster-monitoring-operator", r"^assets/.*prometheus-rule.*\.yaml$"),
    "Rook": ("rook/rook", r"^deploy/charts/rook-ceph-cluster/prometheus/.*rules.*\.yaml$"),
}


def gh(path): return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout)


def main():
    out = {}
    for name, (repo, pat) in SETS.items():
        b = gh(f"repos/{repo}")["default_branch"]; c = gh(f"repos/{repo}/commits/{b}")["sha"]
        T = [t["path"] for t in gh(f"repos/{repo}/git/trees/{c}?recursive=1")["tree"] if re.search(pat, t["path"])]
        A = [x for p in T for x in rules(urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/{c}/{p}", timeout=30).read().decode())]
        U = {u for _, u in A if u and classify(u) == "check"}; P = sorted({urldefrag(u)[0] for u in U})
        with ThreadPoolExecutor(4) as ex: pages = dict(zip(P, ex.map(verdict, P)))
        R = {u: result(u, pages) for u in U}; names = sorted({(a, u, R.get(u)) for a, u in A}, key=str)
        out[name] = {"repo": repo, "commit": c, "files": T, "alerts": len({a for a, *_ in names}), "without a link": sorted({a for a, u, _ in names if not u}), "bad": [n for n in names if n[2] and n[2] != "opens"], "ok": len({a for a, u, r in names if r == "opens"}), "not checked": [n for n in names if n[1] and not n[2]][:5]}
        print(name, out[name]["alerts"], "alerts,", out[name]["ok"], "ok,", len(out[name]["bad"]), "bad,", len(out[name]["without a link"]), "no link", file=sys.stderr, flush=True)
    print(json.dumps(out, indent=1))


if __name__ == "__main__": main()
