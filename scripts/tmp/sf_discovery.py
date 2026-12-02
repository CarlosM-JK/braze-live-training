"""Diagnóstico temporal: cómo publica Salesforce sus webinars (se borrará)."""
import re, urllib.request, pathlib, json
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
OUT = pathlib.Path("sfdiag"); OUT.mkdir(exist_ok=True)
def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", "ERR"), str(e)
DATE = re.compile(r"(\d{1,2}\s+(?:de\s+)?[A-Za-zéá]+\.?\s+(?:de\s+)?20\d\d[^<]{0,60}(?:UTC|GMT|CET|CEST|BST|PT|ET)[^<]{0,30})|([A-Z][a-z]{2,8}\.? \d{1,2},? 20\d\d[^<]{0,60})")
def report(name, url):
    st, html = get(url)
    (OUT / f"{name}.html").write_text(html)
    print(f"\n===== {name} {url} status={st} len={len(html)}")
    links = sorted(set(re.findall(r'href="([^"]*/events/webinars/[^"#?]+/?)', html)))
    print("webinar links:", len(links), links[:5])
    for m in list(DATE.finditer(html))[:6]:
        print("DATE:", re.sub(r"\s+", " ", m.group(0))[:140])
    for kw in ["Upcoming", "Próximamente", "On-demand", "data-event", "data-start", "startDate", "start_date", "eventDate", "timezone", "__NEXT_DATA__", "wp-json", "graphql", "api/", "perPage", "type="]:
        i = html.find(kw)
        if i >= 0:
            print(f"KW {kw!r} x{html.count(kw)}:", re.sub(r"\s+", " ", html[max(0,i-150):i+200]))
    srcs = re.findall(r'<script[^>]+src="([^"]+)"', html)
    print("scripts:", len(srcs), [s for s in srcs if "sfdc" in s or "webinar" in s or "event" in s][:12])
    return html
for name, url in [
    ("global", "https://www.salesforce.com/events/webinars/"),
    ("global_p2", "https://www.salesforce.com/events/webinars/?bc=OTH&page=2&perPage=12"),
    ("eu", "https://www.salesforce.com/eu/events/webinars/"),
    ("uk", "https://www.salesforce.com/uk/events/webinars/"),
    ("es", "https://www.salesforce.com/es/events/webinars/"),
    ("detail", "https://www.salesforce.com/events/webinars/5-steps-to-design-ai-agents-that-deliver-true-business-value/"),
]:
    report(name, url)
