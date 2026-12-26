"""Open every link once, gently, and say what a person on call would get.   usage: check.py EXTRACT.json OUT.jsonl"""
import collections, html, json, os, random, re, ssl, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import unquote, urldefrag, urlsplit

UA = {"User-Agent": "Mozilla/5.0 (compatible; runbook404/0.1; link check)", "Accept": "text/html,*/*"}
GH = re.compile(r"https?://(?:www\.)?github\.com/([^/]+)/([^/]+)/(?:blob|tree)/([^/]+)/(.+)$")
locks = collections.defaultdict(lambda: threading.Semaphore(2))


def fetch(u, tries=2):
    """-> (status or error word, final url, body)"""
    for i in range(tries):
        try:
            with locks[urlsplit(u).hostname]:
                time.sleep(.15)
                r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=12); return r.status, r.url, r.read(4_000_000).decode("utf8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i + 1 < tries: time.sleep(int(e.headers.get("Retry-After") or 5) if str(e.headers.get("Retry-After") or 5).isdigit() else 5); continue
            return e.code, e.url, ""
        except Exception as e:
            r = getattr(e, "reason", e); s = str(r)
            w = "no such host" if "nodename" in s or "Name or service" in s or "getaddrinfo" in s else "certificate" if isinstance(r, ssl.SSLError) else "timeout" if "timed out" in s else "connection failed"
            if i + 1 == tries: return w, u, ""
            time.sleep(1)


def slug(h):
    """GitHub's heading anchor"""
    h = "".join(x if i % 2 else re.sub(r"\*|<[^>]+>", "", x) for i, x in enumerate(h.split("`")))      # <x> inside `code` is text, not a tag
    h = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", h).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\- ]", "", h))


def anchors(body, md):
    if md:
        t = re.sub(r"^(```|~~~).*?^\1", "", body, flags=re.S | re.M); c = collections.Counter(); A = set()
        for h in re.findall(r"^#{1,6}\s+(.+?)\s*#*$", t, re.M) + re.findall(r"^(.+)\n(?:=+|-{3,})$", t, re.M):
            s = slug(h); A.add(s if not c[s] else f"{s}-{c[s]}"); c[s] += 1
        return A | {x.lower() for x in re.findall(r"""(?:id|name)=["']([^"']+)""", body)}
    return {html.unescape(x).lower() for x in re.findall(r"""(?:id|name)=["']?([^"'\s>]+)""", body)}


LOGIN = re.compile(r"/(login|signin|sign_in|sso|oauth2?|saml|users/sign_in|auth)(/|\?|$)|accounts\.google\.com|login\.microsoftonline|okta\.com|atlassian\.com/login|id\.atlassian", re.I)


def verdict(page):
    """page address without #fragment -> result shared by all its fragments"""
    m = GH.match(page); raw = False
    if m and re.search(r"\.(md|markdown|adoc|rst|txt)$", m.group(4).split("?")[0], re.I):
        st, final, body = fetch(f"https://raw.githubusercontent.com/{m[1]}/{m[2]}/{m[3]}/{m[4].split('?')[0]}"); raw = st == 200
        if not raw: st, final, body = fetch(page)                 # renamed repository or default branch: github.com redirects, raw does not always
    else: st, final, body = fetch(page)
    if st == 203: st = 'login page'                                # Azure DevOps answers strangers this way
    if st == 200 and LOGIN.search(final) and not LOGIN.search(page): return {"status": "login page", "final": final, "anchors": None}
    home = st == 200 and urlsplit(page).path.strip("/") != "" and urlsplit(final).path.strip("/") == "" and not raw
    if not raw and st == 200 and urlsplit(final).hostname in ("github.com", "www.github.com") and re.search(r"/(blob|tree)/", final) and re.search(r"\.md$", final): 
        g = GH.match(final); s2, _, b2 = fetch(f"https://raw.githubusercontent.com/{g[1]}/{g[2]}/{g[3]}/{g[4]}")
        if s2 == 200: body, raw = b2, True
    js = st == 200 and not raw and len(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>|\s+", "", body, flags=re.S)) < 400
    return {"status": "redirected to home page" if home else st, "final": final if final != page else None, "anchors": sorted(anchors(body, raw)) if st == 200 and not js and not home else None}


def result(u, pages):
    p, f = urldefrag(u); v = pages[p]
    if v["status"] != 200: return str(v["status"])
    if not f or re.match(r"[/!]|:~:|L\d+", f): return "opens"
    if v["anchors"] is None: return "opens (section not checkable)"
    f = unquote(f).lower()
    return "opens" if f in v["anchors"] or "user-content-" + f in v["anchors"] else "opens, section missing"


if __name__ == "__main__":
    U = json.load(open(sys.argv[1]))["urls"]; P = sorted({urldefrag(u)[0] for u in U}); pages = {}
    if os.path.exists(sys.argv[2]): pages = {d["page"]: d for d in map(json.loads, open(sys.argv[2]))}
    todo = [p for p in P if p not in pages]; random.Random(1).shuffle(todo); print(len(U), "urls", len(P), "pages", len(todo), "to do", flush=True)
    def one(p):
        try: return {"page": p, **verdict(p)}
        except Exception as e: return {"page": p, "status": "error " + type(e).__name__, "final": None, "anchors": None}
    with ThreadPoolExecutor(32) as ex, open(sys.argv[2], "a") as f:
        for d in (x.result() for x in as_completed([ex.submit(one, p) for p in todo])): pages[d["page"]] = d; f.write(json.dumps(d) + "\n"); f.flush()
    c = collections.Counter(result(u, pages) for u in U); print(c.most_common())
