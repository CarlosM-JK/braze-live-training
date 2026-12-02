"""Diagnóstico temporal 3 (se borrará)."""
import re, urllib.request, json
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", "replace")
def items(h):
    i = h.find('"media_items":[')
    if i < 0: return []
    dec = json.JSONDecoder()
    arr, _ = dec.raw_decode(h[i+len('"media_items":'):])
    return arr
h = get("https://www.salesforce.com/events/webinars/")
arr = items(h)
it = arr[0]
it.pop("image", None)
print("CARD0:", json.dumps(it, ensure_ascii=False)[:2500])
j = h.find('"name":"webinar-type"'); print("\nTYPE FILTER:", h[j-100:j+500])
m = re.search(r'"totalCount"\s*:\s*\d+|"total[A-Za-z]*"\s*:\s*\d+', h); print("\nTOTAL:", m and m.group(0))
for q in ["webinar-type=upcoming", "webinar-type%5B%5D=upcoming", "type=upcoming", "status=upcoming"]:
    u = f"https://www.salesforce.com/events/webinars/?bc=OTH&{q}"
    a = items(get(u))
    print(f"\nQ {q}: n={len(a)} badges={[x.get('badge') for x in a]} pages={sorted(set(re.findall(r'page=(\\d+)', get(u))))[-3:]}")
for loc in ["eu/", "uk/", "es/"]:
    a = items(get(f"https://www.salesforce.com/{loc}events/webinars/?bc=OTH&webinar-type=upcoming"))
    print(f"\nLOC {loc}: n={len(a)} badges={[x.get('badge') for x in a]} first={a[0].get('headline') if a else None} keys={list(a[0].keys()) if a else None}")
