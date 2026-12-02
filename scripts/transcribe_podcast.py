"""Transcribe un pódcast de release con Whisper (faster-whisper) y guarda los segmentos con tiempos.

Uso: python scripts/transcribe_podcast.py AAAA-MM-DD
Lee assets/podcasts/release-AAAA-MM-DD.m4a y escribe data/podcasts/transcripcion-AAAA-MM-DD.json
con {"date", "model", "duration", "segments": [{"start", "end", "text"}]} (tiempos en segundos).
La transcripción sirve para marcar los capítulos del episodio (los pone la tarea programada de Claude
«Capítulos de pódcast» en data/podcasts.json).
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

from faster_whisper import WhisperModel

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL = "small"


def main(date: str) -> int:
    audio = ROOT / "assets" / "podcasts" / f"release-{date}.m4a"
    out = ROOT / "data" / "podcasts" / f"transcripcion-{date}.json"
    if not audio.exists():
        print(f"No existe {audio}", file=sys.stderr)
        return 1
    # Se decodifica con ffmpeg (audio mono a 16 kHz) para no depender de la librería de audio de Whisper.
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(audio), "-f", "s16le",
                          "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    samples = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(MODEL, device="cpu", compute_type="int8")
    segments, info = model.transcribe(samples, language="es", beam_size=1, vad_filter=True)
    segs = [{"start": round(s.start, 1), "end": round(s.end, 1), "text": s.text.strip()} for s in segments]
    out.write_text(json.dumps({"date": date, "model": f"faster-whisper {MODEL}", "duration": round(info.duration, 1),
                               "segments": segs}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{date}: {len(segs)} segmentos, {info.duration:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
