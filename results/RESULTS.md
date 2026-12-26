# Results

Public files with alert rules from GitHub code search, links opened on 27 December 2026.

32,860 files, 6,105 repositories, 26,449 different links that can be opened (6 hung and are not counted).

- **kube-prometheus, main branch (54a46583): 126 alerts, 27 lead to a 404.** At least one of these 27 links is in 465 of the repositories.
- Thanos (2c2b49a5): 48 alerts, all open the runbook page, none finds its section. Mimir (d129ab14): 105 alerts, 11 without a section. Tempo (50f02aa9): 32 alerts, all fine. Details in `upstream.json`.
- 782 links are used by five or more repositories. 30 go to hosts that can't be reached. Of the other 752, 149 open without the section and 50 are a 404: 26%.
- 1,038 repositories link to runbooks in the same repository. 191 (18%) have at least one link to a missing file or section, 116 to a missing file.

7,039 links go to hosts that don't exist in public DNS. They can be internal, or an address that was made up. No claim is based on them.

Checked by hand: the 38 shared links with a missing section outside kubernetes-mixin and Thanos, 24 of the repositories with a broken link of their own, and 30 dead links opened again as web pages (all 404). This found three mistakes in the checker (branch names with a slash, `<x>` inside code in a heading, quotes after the link). They are fixed, each has a test or a second lookup, and the numbers above are from after the fix.

What it can't show: whether a page that opens is any use.
