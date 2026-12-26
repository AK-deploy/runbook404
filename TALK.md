# Proposed for GrafanaCON 2027 (New York, 27-29 April 2027), Lightning talk, 10 minutes

Speakers: Asish Kumar, Akash Kumar. Projects: Prometheus, Mimir. Level: Beginner

## Title
The Runbook Link in Your Alert Is a 404

## Abstract (max 400 words)
It's 3 in the morning, your phone rings, and the alert is called KubeNodePressure. There's a runbook link in it. You click. Page not found.

That's not a made up example. The alert comes with kube-prometheus, which a lot of us run. We opened the runbook link of every alert it ships today: 126 alerts, and 27 of them lead to a page that doesn't exist. Nobody did anything stupid here. The link is built from the name of the alert, so when somebody adds or renames an alert, a link appears by itself. The page doesn't.

We wanted to see how far this goes, so we read 32,860 public files with alert rules and opened the runbook links in them, about 26,000 different ones. Some links go to private places and we can't judge those. But many can be judged. Of the links that five or more projects share, more than one in four don't take you to what they promise. Sometimes the page is gone. More often the page opens, but the section about your alert was renamed or was never there, so you land at the top of a long document and start scrolling. And of the projects that keep runbooks next to their own alerts, almost one in five links to a file or a section that isn't there.

In ten minutes we'll show the three ways a runbook link breaks, with real alerts you probably have in your cluster right now. Then we'll show how to check yours: a small script that reads your rule files, opens every link, looks for the section too, and fails the build when something is missing. It takes a few minutes to add, and it's much nicer to find out on a Tuesday afternoon.

## What will the audience take away?
1. Runbook links break without anybody noticing, because they are generated and nobody clicks them until something is on fire.
2. A page that opens is not enough. The section has to be there too.
3. A check for your own alert rules that you can put in CI the same day.
