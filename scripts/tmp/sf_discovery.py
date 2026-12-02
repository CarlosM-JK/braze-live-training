"""Diagnóstico temporal 2: estructura de las tarjetas y de los filtros (se borrará)."""
import re, urllib.request, json
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", "replace")
h = get("https://www.salesforce.com/events/webinars/")
i = h.find('"startDate":"')
print("CARD JSON BEFORE:\n", h[i-2500:i+900])
j = h.find('{"id":"upcoming"')
print("\nFILTER CONFIG:\n", h[j-3000:j+600])
for k in ["filterQueryParam","queryParam","query_param","paramName","\"param\"","totalResults","total_results","\"total\""]:
    for m in list(re.finditer(re.escape(k), h))[:2]:
        print(f"\nKEY {k}:", h[m.start()-200:m.start()+300])
