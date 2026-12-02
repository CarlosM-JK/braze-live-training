"""Descarga los próximos webinars de Salesforce y los guarda en data/salesforce_sessions.json.

Lo ejecuta GitHub Actions cada día (.github/workflows/update.yml).

Fuente: los listados públicos de salesforce.com/events/webinars. Cada página de
listado trae, dentro del HTML, un JSON con las tarjetas ("media_items"): título,
descripción, fecha y hora en UTC, duración, estado (Upcoming / On-demand),
enlace de inscripción y etiquetas (productos e industrias).

Se leen tres ediciones de la web y se juntan, quitando duplicados:
  - global (salesforce.com/events/webinars): en inglés, casi siempre en horario de EE. UU.
  - Europa (salesforce.com/eu/events/webinars): en inglés, en horario europeo
    (la edición de Reino Unido, /uk/, repite las mismas sesiones).
  - España (salesforce.com/es/events/webinars): en español.

Solo se guardan las sesiones que aún no han empezado (las «Upcoming»), igual que en Braze.
Si la descarga falla o no devuelve sesiones, el script termina con error y NO
sobrescribe el archivo, así la página sigue mostrando los últimos datos buenos.
"""
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

TZ = "Europe/Madrid"
BASE = "https://www.salesforce.com"
SOURCE = f"{BASE}/events/webinars/"
EDITIONS = [  # (prefijo de la URL, idioma, edición)
    ("", "en", "global"),
    ("eu/", "en", "europa"),
    ("es/", "es", "espana"),
]
MAX_PAGES = 40       # tope de seguridad por edición (12 sesiones por página)
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "salesforce_sessions.json"
UA = {
    "User-Agent": "Mozilla/5.0 (experts-live-training calendar; GitHub Actions)",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def json_after(html: str, key: str):
    """Devuelve el valor JSON que sigue a la primera aparición de "key": en el HTML."""
    i = html.find(f'"{key}":')
    if i < 0:
        return None
    try:
        value, _ = json.JSONDecoder().raw_decode(html[i + len(key) + 3:])
        return value
    except json.JSONDecodeError:
        return None


def filter_labels(html: str) -> dict:
    """Mapa uuid de etiqueta -> ("product" | "industry", nombre), sacado de los filtros de la página."""
    out = {}
    for name, kind in (("products", "product"), ("industries", "industry")):
        i = html.find(f'"name":"{name}","options":')
        if i < 0:
            continue
        try:
            opts, _ = json.JSONDecoder().raw_decode(html[i + len(f'"name":"{name}","options":'):])
        except json.JSONDecodeError:
            continue
        for o in opts:
            if o.get("id") and o.get("label"):
                out[o["id"]] = (kind, o["label"])
    return out


def parse_utc(s: str):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def slug_of(url: str) -> str:
    m = re.search(r"/events/webinars/([^/?#]+)", url or "")
    return m.group(1) if m else (url or "")


def fetch_edition(prefix: str, lang: str, edition: str, now_utc: dt.datetime, madrid) -> list:
    events = []
    for page in range(1, MAX_PAGES + 1):
        url = f"{BASE}/{prefix}events/webinars/?bc=OTH&webinar-type=upcoming&page={page}&perPage=12"
        html = get(url)
        items = json_after(html, "media_items") or []
        labels = filter_labels(html)
        upcoming_here = 0
        for it in items:
            start = parse_utc(it.get("startDate"))
            end = parse_utc(it.get("endDate")) or start
            link = (it.get("link_1") or {}).get("url") or ""
            if not it.get("headline") or not start or not link or it.get("onDemandOnly"):
                continue
            if start <= now_utc:      # ya empezó o es grabación: fuera
                continue
            upcoming_here += 1
            products, industries = [], []
            for tag in ((it.get("taxonomy") or {}).get("tagsManual") or []):
                kind, label = labels.get(tag.get("tagUuid"), (None, tag.get("tagName")))
                if not label:
                    continue
                (industries if kind == "industry" else products).append(label)
            events.append({
                "title": it["headline"].strip(),
                "description": (it.get("description") or "").strip(),
                "start": start.astimezone(madrid).isoformat(timespec="seconds"),
                "end": end.astimezone(madrid).isoformat(timespec="seconds"),
                "duration": it.get("duration"),
                "url": link,
                "lang": lang,
                "edition": edition,
                "products": products,
                "industries": industries,
            })
        print(f"  {edition} página {page}: {len(items)} tarjetas, {upcoming_here} próximas")
        # El listado filtrado trae primero las próximas; al llegar a una página sin
        # ninguna, o a la última, se para.
        if not items or upcoming_here == 0 or len(items) < 12:
            break
    return events


def main() -> int:
    madrid = ZoneInfo(TZ)
    now = dt.datetime.now(madrid)
    now_utc = now.astimezone(dt.timezone.utc)

    all_events, errors = [], []
    for prefix, lang, edition in EDITIONS:
        try:
            all_events += fetch_edition(prefix, lang, edition, now_utc, madrid)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{edition}: {exc}")
            print(f"AVISO: no se pudo leer la edición {edition}: {exc}", file=sys.stderr)

    # Quitar duplicados: misma sesión (mismo slug sin prefijo de país y misma hora).
    seen, events = set(), []
    for ev in all_events:
        key = (slug_of(ev["url"]), ev["start"])
        if key in seen:
            continue
        seen.add(key)
        events.append(ev)
    events.sort(key=lambda e: (e["start"], e["title"]))

    if not events:
        print("ERROR: no se ha encontrado ninguna sesión; no se actualiza el archivo. " + "; ".join(errors),
              file=sys.stderr)
        return 1

    # Solo reescribe si cambian las sesiones (evita commits diarios sin cambios).
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
            if old.get("events") == events:
                print(f"Sin cambios ({len(events)} sesiones).")
                return 0
        except json.JSONDecodeError:
            pass

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "updated": now.isoformat(timespec="seconds"),
        "source": SOURCE,
        "timezone": TZ,
        "count": len(events),
        "events": events,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Actualizado: {len(events)} sesiones de Salesforce.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
