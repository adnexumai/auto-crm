#!/usr/bin/env python3
"""Fabrica de reels ilustrados: guion.json -> voz + subtitulos palabra por palabra + escenas animadas -> reel.mp4

Uso:
  python3 video-factory/reel.py voz     proyectos/mi-reel/guion.json   # genera voz.mp3 + timeline.json
  python3 video-factory/reel.py render  proyectos/mi-reel/guion.json   # renderiza reel.mp4 (usa timeline.json)
  python3 video-factory/reel.py todo    proyectos/mi-reel/guion.json   # las dos cosas
  python3 video-factory/reel.py preview proyectos/mi-reel/guion.json   # hoja de contacto (1 frame/seg) para revisar

Formato del texto de cada escena:
  *palabra*  -> palabra clave (negrita con caja de color)
  emojis     -> se muestran pegados a la palabra siguiente, la voz no los lee
"""
import asyncio, difflib, json, os, re, ssl, subprocess, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30
EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]+")


# ---------- guion ----------

def load(guion_path):
    g = json.loads(Path(guion_path).read_text(encoding="utf-8"))
    base = Path(guion_path).resolve().parent
    out = base / "build"
    out.mkdir(exist_ok=True)
    return g, base, out


def tokenize(text):
    """Devuelve palabras para mostrar: {text, key, emoji, brk} (brk = corta grupo despues)."""
    words, pending_emoji, in_key = [], "", False
    for raw in text.split():
        emojis = "".join(EMOJI_RE.findall(raw))
        rest = EMOJI_RE.sub("", raw)
        if not rest:
            pending_emoji += emojis
            continue
        opens, closes = rest.startswith("*"), rest.rstrip(".,!?;:").endswith("*") or rest.endswith("*")
        key = in_key or opens
        clean = rest.replace("*", "")
        # span: palabras clave de varias palabras (*lead scoring*) no se parten entre subtitulos
        span_open = key and not closes
        words.append({"text": clean, "key": key, "emoji": pending_emoji + emojis,
                      "brk": bool(re.search(r"[.,!?;:]$", clean)) and not span_open, "hold": span_open})
        in_key = span_open
        pending_emoji = ""
    return words


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


# ---------- voz ----------

async def _tts(text, voice, rate, mp3_path):
    import edge_tts
    import edge_tts.communicate as comm
    ca = os.environ.get("SSL_CERT_FILE") or ("/root/.ccr/ca-bundle.crt" if Path("/root/.ccr/ca-bundle.crt").exists() else None)
    if ca:
        comm.SSL_CTX = ssl.create_default_context(cafile=ca)
    c = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    bounds = []
    with open(mp3_path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                bounds.append({"t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7, "w": ch["text"]})
    return bounds


def audio_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def cmd_voz(guion_path):
    g, base, out = load(guion_path)
    scenes = g["escenas"]
    per_scene = [tokenize(s["texto"]) for s in scenes]
    allw = [w for ws in per_scene for w in ws]
    spoken = " ".join(EMOJI_RE.sub("", s["texto"]).replace("*", "") for s in scenes)
    spoken = re.sub(r"\s+", " ", spoken).strip()
    mp3 = out / "voz.mp3"
    if g.get("audio_propio"):  # voz grabada por vos: se alinea igual con tiempos estimados
        raise SystemExit("audio_propio todavia no soportado: usa la voz sintetica o reemplaza voz.mp3 a mano")
    bounds = asyncio.run(_tts(spoken, g.get("voz", "es-AR-TomasNeural"), g.get("velocidad", "+8%"), mp3))
    dur = audio_duration(mp3)

    # alinear palabras mostradas con las que devolvio el TTS
    a = [norm(w["text"]) for w in allw]
    b = [norm(x["w"]) for x in bounds]
    times = [None] * len(allw)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            bb = bounds[blk.b + k]
            times[blk.a + k] = (bb["t"], bb["t"] + bb["d"])
    # interpolar las que no matchearon
    for i in range(len(times)):
        if times[i] is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), dur)
            gap = [j for j in range(i, len(times)) if times[j] is None]
            n = len(gap) if gap else 1
            step = (nxt - prev) / (n + 1)
            for k, j in enumerate(gap):
                times[j] = (prev + step * (k + 1), prev + step * (k + 1) + step * 0.8)
    for w, (s, e) in zip(allw, times):
        w["start"], w["end"] = round(s, 3), round(e, 3)

    # grupos de subtitulos (max 3 palabras, corta en puntuacion y en cambio de escena)
    maxw = g.get("palabras_por_grupo", 3)
    groups, cur, idx = [], [], 0
    for si, ws in enumerate(per_scene):
        for w in ws:
            # antes de abrir una frase clave de varias palabras, cortar si no entra entera
            if w["hold"] and not (cur and cur[-1]["hold"]) and cur:
                span = 1
                for nxt in ws[ws.index(w) + 1:]:
                    span += 1
                    if not nxt["hold"]:
                        break
                if len(cur) + span > maxw:
                    groups.append(cur); cur = []
            cur.append(w)
            if not w["hold"] and (len(cur) >= maxw or w["brk"]):
                groups.append(cur); cur = []
        if cur:
            groups.append(cur); cur = []
    for i, gr in enumerate(groups):
        gr_start = gr[0]["start"] - 0.05
        gr_end = groups[i + 1][0]["start"] - 0.05 if i + 1 < len(groups) else dur + 0.4
        groups[i] = {"start": max(0, round(gr_start, 3)), "end": round(gr_end, 3), "words": gr}

    # escenas: arrancan con su primera palabra
    tail = g.get("cola_segundos", 0.35)
    total = round(dur + tail, 3)
    starts, k = [], 0
    for ws in per_scene:
        starts.append(0.0 if k == 0 else max(0.0, allw[k]["start"] - 0.08))
        k += len(ws)
    tl_scenes = []
    for i, s in enumerate(scenes):
        end = starts[i + 1] if i + 1 < len(scenes) else total
        tl_scenes.append({"start": round(starts[i], 3), "end": round(end, 3), "media": s["imagen"],
                          "move": s.get("movimiento", "zoom-in"), "labels": s.get("etiquetas", []),
                          "number": s.get("numero"), "pulses": s.get("pulsos", []), "pop": s.get("pop", True),
                          "capY": s.get("subtitulos_y")})
    tl = {"fps": FPS, "duration": total, "audio_duration": dur, "scenes": tl_scenes, "groups": groups}
    (out / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    unmatched = sum(1 for x in a if x not in b)
    print(f"voz.mp3 {dur:.2f}s | {len(allw)} palabras ({unmatched} sin match exacto) | {len(groups)} grupos | {len(scenes)} escenas")
    for i, s in enumerate(tl_scenes):
        print(f"  escena {i+1:02d}  {s['start']:6.2f} -> {s['end']:6.2f}  ({s['end']-s['start']:.2f}s)  {Path(s['media']).name}")


# ---------- render ----------

def prepare_media(tl, base, out):
    for i, s in enumerate(tl["scenes"]):
        p = (base / s["media"]).resolve()
        if not p.exists():
            raise SystemExit(f"Falta el archivo de la escena {i+1}: {p}")
        if p.suffix.lower() in (".mp4", ".mov", ".webm"):
            fdir = out / f"frames_{i:02d}"
            fdir.mkdir(exist_ok=True)
            if not any(fdir.iterdir()):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-vf", f"fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                                "-q:v", "3", str(fdir / "%04d.jpg")], check=True)
            s["frames"] = [f.as_uri() for f in sorted(fdir.glob("*.jpg"))]
        s["media"] = p.as_uri()


def make_whoosh(out):
    w = out / "whoosh.wav"
    if not w.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.4:c=pink:a=0.6",
                        "-af", "highpass=f=500,lowpass=f=4000,afade=t=in:d=0.15,afade=t=out:st=0.15:d=0.25,volume=0.22",
                        str(w)], check=True)
    return w


def mix_audio(g, tl, base, out):
    inputs, filters, labels = ["-i", str(out / "voz.mp3")], [], ["[0:a]"]
    n = 1
    if g.get("sfx", True):
        w = make_whoosh(out)
        for s in tl["scenes"][1:]:
            ms = int(s["start"] * 1000)
            inputs += ["-i", str(w)]
            filters.append(f"[{n}:a]adelay={ms}|{ms}[s{n}]"); labels.append(f"[s{n}]"); n += 1
    if g.get("musica"):
        inputs += ["-stream_loop", "-1", "-i", str((base / g["musica"]).resolve())]
        vol = g.get("volumen_musica", 0.12)
        filters.append(f"[{n}:a]volume={vol},afade=t=out:st={tl['duration']-0.6}:d=0.6[m]"); labels.append("[m]"); n += 1
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{tl['duration']}[a]")
    mixed = out / "audio.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", str(mixed)], check=True)
    return mixed


def render_to(tl, out, times, ffmpeg_args):
    """Renderiza los frames con Playwright (Node) y los pasa por pipe a ffmpeg."""
    html = (HERE / "escena.html").read_text(encoding="utf-8")
    html = html.replace("<script>", "<script>const TL = " + json.dumps(tl, ensure_ascii=False) + ";\n", 1)
    page_path = out / "_escena.html"
    page_path.write_text(html, encoding="utf-8")
    times_path = out / "_tiempos.json"
    times_path.write_text(json.dumps([round(t, 4) for t in times]))
    node = subprocess.Popen(["node", str(HERE / "render.cjs"), str(page_path), str(times_path)], stdout=subprocess.PIPE)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", *ffmpeg_args], stdin=node.stdout)
    node.stdout.close()
    if node.wait() != 0 or ff.wait() != 0:
        raise SystemExit("El render fallo (ver errores arriba)")


def cmd_render(guion_path):
    g, base, out = load(guion_path)
    tl_path = out / "timeline.json"
    if not tl_path.exists():
        raise SystemExit("Primero corre: reel.py voz " + guion_path)
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    prepare_media(tl, base, out)
    audio = mix_audio(g, tl, base, out)
    nframes = int(round(tl["duration"] * FPS))
    final = base / (g.get("salida") or "reel.mp4")
    render_to(tl, out, [i / FPS for i in range(nframes)],
              ["-framerate", str(FPS), "-i", "-", "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-t", f"{tl['duration']:.3f}", "-movflags", "+faststart", str(final)])
    print(f"Listo: {final}  ({tl['duration']:.1f}s, {nframes} frames)")


def cmd_preview(guion_path):
    g, base, out = load(guion_path)
    tl = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
    prepare_media(tl, base, out)
    times = [t + 0.5 for t in range(int(tl["duration"]))]
    cols = 6
    rows = (len(times) + cols - 1) // cols
    sheet = base / "preview.jpg"
    render_to(tl, out, times, ["-framerate", "1", "-i", "-", "-vf", f"scale=270:-1,tile={cols}x{rows}",
                               "-frames:v", "1", "-update", "1", str(sheet)])
    print(f"Preview: {sheet}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("voz", "render", "todo", "preview"):
        print(__doc__); sys.exit(1)
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd in ("voz", "todo"):
        cmd_voz(path)
    if cmd in ("render", "todo"):
        cmd_render(path)
    if cmd == "preview":
        cmd_preview(path)
