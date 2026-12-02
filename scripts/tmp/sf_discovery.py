"""Prueba temporal del robot de Salesforce (se borrará)."""
import json, subprocess, sys, collections
r = subprocess.run([sys.executable, "scripts/fetch_sessions_salesforce.py"], capture_output=True, text=True)
print(r.stdout[-4000:]); print("STDERR:", r.stderr[-2000:])
d = json.load(open("data/salesforce_sessions.json"))
ev = d["events"]
print("TOTAL", len(ev), collections.Counter(e["edition"] for e in ev))
print("RANGO", ev[0]["start"], "->", ev[-1]["start"])
def es_ok(e):
    import datetime as dt
    s = dt.datetime.fromisoformat(e["start"])
    return s.weekday() < 5 and (8*60+30) <= s.hour*60+s.minute <= 20*60
print("HORARIO ES", sum(es_ok(e) for e in ev))
print("PRODUCTS", collections.Counter(p for e in ev for p in e["products"]).most_common(40))
print("INDUSTRIES", collections.Counter(p for e in ev for p in e["industries"]).most_common(20))
for e in ev[:6] + [x for x in ev if x["edition"] != "global"][:6]:
    print(json.dumps({k: e[k] for k in ("title","start","duration","edition","lang","products","industries","url")}, ensure_ascii=False))
