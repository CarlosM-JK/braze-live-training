"""Marca los capítulos de los pódcast de release con NotebookLM.

Uso:
  python scripts/podcast_chapters.py              # episodios con transcripción y sin capítulos
  python scripts/podcast_chapters.py --prueba F…  # solo imprime los capítulos de esas fechas, no guarda

Forma parte del flujo del pódcast en el robot (.github/workflows/update.yml):
generar el audio (podcast_release.py) → transcribirlo (transcribe_podcast.py) → capítulos (este script).

Para cada episodio:
1. Convierte la transcripción (data/podcasts/transcripcion-AAAA-MM-DD.json) en texto con tiempos «[m:ss] …».
2. La sube como fuente al mismo cuaderno de NotebookLM del episodio (campo "notebook" de data/podcasts.json).
3. Pregunta a NotebookLM, solo sobre esa fuente, dónde empieza cada bloque y con qué clave.
4. Valida la respuesta (claves permitidas, orden, tiempos dentro del audio, intro en 0:00, 5-9 capítulos,
   cada clave una vez, ≥ 30 s entre capítulos). Si no la supera, el episodio se queda sin capítulos
   y se reintenta en la siguiente ejecución.
Los capítulos se guardan en data/podcasts.json → "chapters": [{"t": segundo, "key": clave}].
Requiere la sesión de NotebookLM ya configurada (ver el paso del pódcast en el workflow).
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "data" / "podcasts.json"
TRANS = ROOT / "data" / "podcasts"
KEYS = ["intro", "datos", "ia", "shopify", "orquestacion", "canales", "partners", "sdk", "cierre"]

PREGUNTA = """La fuente «Transcripción con tiempos» es la transcripción de un pódcast sobre una release de Braze.
Cada línea empieza por el minuto y segundo en que se dice, entre corchetes: [m:ss].
Divide el pódcast en capítulos según los bloques temáticos que tratan los presentadores, en el orden en que aparecen.
Usa SOLO estas claves (cada una como máximo una vez):
- intro: bienvenida y titulares (siempre el primer capítulo, en 0:00)
- datos: datos, ingesta, CDI, data warehouse, atributos, reporting, analítica
- ia: BrazeAI, Operator, agentes, Decisioning Studio, MCP
- shopify: bloque dedicado sobre todo a Shopify
- orquestacion: Canvas, priorización, alertas, Connected Content, horas silenciosas
- canales: email, push, SMS, WhatsApp, in-app, banners, landing pages
- partners: integraciones y alianzas con terceros
- sdk: actualizaciones de SDK
- cierre: resumen final, reflexión y despedida
El inicio de cada capítulo es la línea donde empieza el bloque (normalmente la frase de transición, como
«pasamos a…», «entramos en…», «hablemos de…»), no una mención suelta del tema dentro de los titulares iniciales.
Entre 5 y 9 capítulos. Responde SOLO con un array JSON, sin texto antes ni después, con este formato exacto:
[{"inicio": "0:00", "clave": "intro"}, {"inicio": "2:06", "clave": "datos"}]"""


def nlm(*args, timeout=600):
    r = subprocess.run(["notebooklm", *args, "--json"], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"notebooklm {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[-400:]}")
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"raw": r.stdout}


def find(obj, keys):
    if isinstance(obj, dict):
        for k in keys:
            if isinstance(obj.get(k), str) and obj[k]:
                return obj[k]
        for v in obj.values():
            f = find(v, keys)
            if f:
                return f
    if isinstance(obj, list):
        for v in obj:
            f = find(v, keys)
            if f:
                return f
    return None


def texto_con_tiempos(tr: dict) -> str:
    """Agrupa los segmentos en líneas de ~8 s: «[m:ss] texto» (más corto = tiempos más precisos)."""
    lines, cur, buf = [], None, []
    for s in tr["segments"]:
        if cur is None:
            cur = s["start"]
        buf.append(s["text"])
        if s["end"] - cur >= 8:
            lines.append(f"[{int(cur)//60}:{int(cur)%60:02d}] " + " ".join(buf))
            cur, buf = None, []
    if buf:
        lines.append(f"[{int(cur)//60}:{int(cur)%60:02d}] " + " ".join(buf))
    return "\n".join(lines)


def a_segundos(v) -> int:
    if isinstance(v, (int, float)):
        return int(v)
    m = re.match(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s*$", str(v))
    if not m:
        raise ValueError(f"tiempo no válido: {v}")
    h, mm, ss = int(m.group(1) or 0), int(m.group(2)), int(m.group(3))
    return h * 3600 + mm * 60 + ss


def validar(raw: str, duracion: float):
    m = re.search(r"\[\s*\{.*\}\s*\]", raw, re.S)
    if not m:
        raise ValueError("la respuesta no contiene un array JSON")
    arr = json.loads(m.group(0))
    ch = [{"t": a_segundos(x.get("inicio")), "key": str(x.get("clave", "")).strip().lower()} for x in arr]
    ch.sort(key=lambda c: c["t"])
    keys = [c["key"] for c in ch]
    if any(k not in KEYS for k in keys):
        raise ValueError(f"claves no permitidas: {keys}")
    if len(set(keys)) != len(keys):
        raise ValueError(f"claves repetidas: {keys}")
    if not ch or ch[0]["t"] != 0 or ch[0]["key"] != "intro":
        raise ValueError("el primer capítulo no es intro en 0:00")
    if not 5 <= len(ch) <= 9:
        raise ValueError(f"{len(ch)} capítulos (deben ser 5-9)")
    if ch[-1]["t"] >= duracion:
        raise ValueError("hay capítulos fuera de la duración del audio")
    if any(b["t"] - a["t"] < 30 for a, b in zip(ch, ch[1:])):
        raise ValueError("capítulos demasiado juntos (< 30 s)")
    return ch


def capitulos(fecha: str, entry: dict):
    tr = json.loads((TRANS / f"transcripcion-{fecha}.json").read_text(encoding="utf-8"))
    nb = entry["notebook"]
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / f"transcripcion-{fecha}.txt"
        f.write_text(texto_con_tiempos(tr), encoding="utf-8")
        src = find(nlm("source", "add", str(f), "--type", "file", "--title", "Transcripción con tiempos",
                       "-n", nb), ("source_id", "id"))
    nlm("source", "wait", src, "-n", nb, "--timeout", "300")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as q:
        q.write(PREGUNTA)
    ans = nlm("ask", "--prompt-file", q.name, "-n", nb, "-s", src, "--new", "--timeout", "180", timeout=400)
    raw = find(ans, ("answer", "text", "response", "raw")) or json.dumps(ans, ensure_ascii=False)
    return validar(raw, tr.get("duration") or tr["segments"][-1]["end"]), raw


def main(argv):
    prueba = "--prueba" in argv
    fechas = [a for a in argv if re.match(r"^\d{4}-\d{2}-\d{2}$", a)]
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    pods = index["podcasts"]
    if not fechas:
        fechas = [k for k, v in pods.items()
                  if "chapters" not in v and (TRANS / f"transcripcion-{k}.json").exists()]
    if not fechas:
        print("No hay pódcast pendientes de capítulos.")
        return 0
    errores = 0
    for fecha in sorted(fechas, reverse=True):
        try:
            ch, raw = capitulos(fecha, pods[fecha])
            print(f"{fecha}: " + " | ".join(f'{c["t"]//60}:{c["t"]%60:02d} {c["key"]}' for c in ch))
            if prueba:
                print("   respuesta:", raw[:600].replace("\n", " "))
            else:
                pods[fecha]["chapters"] = ch
        except Exception as e:  # noqa: BLE001
            errores += 1
            print(f"{fecha}: sin capítulos esta vez ({e})")
            if prueba and getattr(e, "__traceback__", None):
                import traceback; traceback.print_exc()
    if not prueba:
        INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if errores and errores == len(fechas) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
