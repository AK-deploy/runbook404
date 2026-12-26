"""Check the runbook links in your own rule files.   usage: ci.py FILE...     exit code 1 when a link is dead or its section is missing"""
import sys
from pathlib import Path
from urllib.parse import urldefrag
from runbook404.check import result, verdict
from runbook404.extract import classify, rules
from runbook404.summary import group


def main(files):
    A = [(f, a, u) for f in files for a, u in rules(Path(f).read_text("utf8", "replace"))]; pages = {}; bad = 0
    for f, a, u in A:
        if not u: print(f"{f}: {a}: no runbook link"); continue
        if classify(u) != "check": continue
        p = urldefrag(u)[0]; pages.setdefault(p, None)
        if pages[p] is None: pages[p] = verdict(p)
        r = result(u, pages)
        if group(r) in ("dead", "section missing"): bad += 1; print(f"{f}: {a}: {r}: {u}")
    print(len(A), "alerts,", bad, "broken links"); return bool(bad)


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
