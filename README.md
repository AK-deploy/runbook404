# runbook404

Check that the runbook links in Prometheus alert rules lead somewhere.

Reads the alert name and `runbook_url` from rule files, opens every link, and looks for the section named after the `#` too. Links that contain a template, an example address or a private address are left out. A page behind a login, or a repository that can't be seen, counts as "cannot tell", not as broken.

```
PYTHONPATH=src python3 src/runbook404/ci.py rules/*.yaml      # exit code 1 when a link is dead or its section is missing

# the study
PYTHONPATH=src python3 src/runbook404/extract.py INDEX.jsonl FILES results/raw/extract.json
PYTHONPATH=src python3 src/runbook404/github.py results/raw/extract.json results/raw/pages.jsonl     # needs gh
PYTHONPATH=src python3 src/runbook404/check.py results/raw/extract.json results/raw/pages.jsonl
PYTHONPATH=src python3 src/runbook404/summary.py results/raw/extract.json results/raw/pages.jsonl
PYTHONPATH=src python3 src/runbook404/upstream.py > results/upstream.json
```

Results: [results/RESULTS.md](results/RESULTS.md). Tests: `PYTHONPATH=src python3 -m pytest tests`.

MIT licence.
