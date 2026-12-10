# Fábrica de reels ilustrados

Hace reels verticales (1080×1920, ~25 s) con el estilo de "truco curioso ilustrado": voz en off, ilustraciones cálidas que cambian cada 2 segundos, subtítulos palabra por palabra con la palabra clave en una caja y un loop al final.

```
guion.json ──► voz.mp3 + tiempos por palabra ──► escenas animadas + subtítulos ──► reel.mp4
  (vos)          (edge-tts, gratis)                (Playwright + ffmpeg)
```

## Cómo se usa

```bash
pip install edge-tts                                   # una vez
python3 video-factory/reel.py voz     video-factory/proyectos/lead-scoring/guion.json
python3 video-factory/reel.py preview video-factory/proyectos/lead-scoring/guion.json   # hoja de revisión
python3 video-factory/reel.py render  video-factory/proyectos/lead-scoring/guion.json   # reel.mp4
```

En tu PC también necesitás `ffmpeg`, Node y Playwright (`npm i -g playwright && npx playwright install chromium`).

Para un reel nuevo: copiá `proyectos/lead-scoring/`, cambiá el `guion.json`, poné tus imágenes en `img/` y corré los tres comandos. Con Claude Code abierto en el repo, alcanza con pedir "haceme un reel sobre X": la skill `reel-ilustrado` tiene todo el método.

## La fórmula del guion (7 bloques)

1. **Gancho con acción concreta**: algo físico y específico en menos de 3 segundos.
2. **Enemigo o secreto**: quién no te lo dice y por qué.
3. **Nombre técnico**: le da autoridad.
4. **Mecanismo**: cómo funciona, bien visual.
5. **Promesa**: el resultado concreto.
6. **Contraste**: "lo usan los grandes y casi nadie lo sabe".
7. **CTA + loop**: "seguime" sobre la misma imagen del principio.

Todo lo que digas tiene que ser verdad. Tu marca vende confianza.

## Herramientas (diciembre 2026)

Los precios salen de blogs y comparativas, en su mayoría escritas por los mismos vendedores. Confirmalos en la web oficial antes de pagar.

| Paso | Gratis / lo que ya tenés | Pago (si querés subir calidad) |
|---|---|---|
| Guion | Claude (este repo + skill) | — |
| Imágenes | Canva IA (tu cuenta, tiene cuota), ChatGPT, Gemini (Nano Banana) | Midjourney; GPT Image y Nano Banana Pro son los más consistentes manteniendo estilo y personajes |
| Animar imágenes | Movimiento de cámara de este motor (zoom/paneo) | Kling 3.0 (~USD 0,08–0,17/seg, el mejor en precio-calidad según comparativas), Veo 3.1, Seedance, Hailuo; o todos juntos en Higgsfield (desde ~USD 15/mes) |
| Voz | edge-tts `es-AR-TomasNeural` (gratis, este motor), tu propia voz | ElevenLabs (plan gratis de ~10 mil caracteres/mes), Fish Audio (8 mil créditos gratis/mes) |
| Subtítulos animados | Este motor, CapCut (gratis) | Submagic (~USD 15–19/mes), OpusClip |
| Todo en uno | — | Higgsfield Faceless Studio (genera escenas, voz, música y subtítulos desde un tema) |
| Automatizar | Este motor + n8n | Plantillas de n8n con Creatomate/Shotstack + ElevenLabs |

Fuentes: [Higgsfield, image-to-video 2026](https://higgsfield.ai/blog/best-image-to-video-ai-generators-2026) · [WaveSpeed, comparativa de modelos de video](https://www.wavespeed.ai/blog/posts/best-ai-video-generator-2026/) · [Higgsfield, faceless 2026](https://higgsfield.ai/blog/ai-video-generators-faceless-youtube-2026) · [Smallest.ai, alternativas a ElevenLabs](https://smallest.ai/blog/free-elevenlabs-alternatives-for-2026-what-is-actually-free) · [Dupple, alternativas a ElevenLabs](https://dupple.com/learn/elevenlabs-alternatives) · [img.ly, benchmark de consistencia](https://img.ly/ai-benchmarks/findings/consistency/) · [Typito, alternativas a Submagic](https://typito.com/blog/submagic-alternative-submagic-ai-review/) · [n8n, plantilla de videos faceless](https://n8n.io/workflows/6014-create-faceless-videos-with-gemini-elevenlabs-leonardo-ai-and-shotstack/) · [Creatomate + n8n](https://creatomate.com/blog/how-to-auto-generate-faceless-shorts-with-chatgpt-and-n8n)
