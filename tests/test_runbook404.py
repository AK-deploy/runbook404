from runbook404.extract import classify, rules
from runbook404.check import anchors, result, slug


def test_rules():
    t = """groups:\n- name: a\n  rules:\n  - alert: Up\n    expr: up == 0\n    annotations:\n      runbook_url: https://x.org/a#b  # note\n  - alert: "Down"\n    expr: 1\n  - alert: Long\n    annotations:\n      runbook_url: >-\n        https://x.org/long\n"""
    assert rules(t) == [("Up", "https://x.org/a#b"), ("Down", None), ("Long", "https://x.org/long")]


def test_template_rules():
    assert rules("- alert: {{ .N }}\n  annotations:\n    runbook_url: {{ .Values.u }}/kubernetes/x\n")[0][1].endswith("/kubernetes/x")
    assert rules("- alert: A\n  # runbook_url: https://x.org\n") == [("A", None)]


def test_classify():
    for u, k in (("https://a.org/{{ $labels.x }}", "template"), ("", "empty"), ("see wiki", "not a url"), ("https://wiki.example.com/x", "placeholder"), ("http://10.0.0.1/x", "private"), ("http://wiki/x", "private"), ("https://a.internal/x", "private"), ("https://runbooks.prometheus-operator.dev/x", "check")): assert classify(u) == k, u


def test_slug_and_anchors():
    assert slug("Alert Name: \"KubePodCrashLooping\"") == "alert-name-kubepodcrashlooping"
    assert anchors("# A b\n## A b\n```\n# no\n```\n<a name=\"Zed\"></a>\n", True) == {"a-b", "a-b-1", "zed"}
    assert anchors('<h2 id="x-y">', False) == {"x-y"}


def test_mistakes_found_by_hand():
    assert slug("ScaledObject READY False or TARGETS `<unknown>`") == "scaledobject-ready-false-or-targets-unknown" and slug("A <b>c</b>") == "a-c"
    assert rules("- alert: A\n  runbook_url: 'https://x.org/a#b',\n") == [("A", "https://x.org/a#b")]
    assert rules('- alert: A\n  annotations: { runbook_url: "https://x.org/a#b" }\n') == [("A", "https://x.org/a#b")]
    P = {"p": {"status": 200, "anchors": ["a"]}}; assert result("p#L12", P) == "opens" and result("p#LatencyHigh", P) == "opens, section missing"


def test_result():
    P = {"p": {"status": 200, "anchors": ["a"]}, "q": {"status": 404, "anchors": None}, "r": {"status": 200, "anchors": None}}
    assert [result(u, P) for u in ("p", "p#a", "p#A", "p#z", "q#a", "r#a")] == ["opens", "opens", "opens", "opens, section missing", "404", "opens (section not checkable)"]
