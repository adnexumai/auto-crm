---
name: reel-ilustrado
description: Fabricar reels verticales estilo "truco curioso ilustrado" (voz en off, ilustraciones 2D calidas, subtitulos palabra por palabra con palabra clave en caja, loop final) para Instagram/TikTok/Shorts. Usar cuando el usuario pida hacer un reel, video corto, guion viral, video faceless, o "un video como el de viralis".
---

# Reel ilustrado: guion -> imagenes -> voz -> render

Fabrica: `video-factory/` (en la raiz del repo). Un proyecto = una carpeta con `guion.json` + `img/`.

## 1. Guion (la parte que mas importa)

Estructura de 7 bloques, 70-80 palabras, ~25 s. Una escena por frase (12-15 escenas, cambio cada 1,5-2,5 s).

| Bloque | Funcion | Ejemplo |
|---|---|---|
| Gancho con accion concreta | algo fisico, raro y especifico en <3 s | "Un cubito entre el dedo gordo y el segundo, 3 segundos" |
| Enemigo / secreto | quien no te lo dice y por que | "Esto los vendedores no lo hacen nunca, porque..." |
| Nombre tecnico | da autoridad | "Se llama lead scoring" |
| Mecanismo | como funciona, visual | "a cada cliente le pones un puntaje..." |
| Promesa | resultado concreto | "dejas de perseguir a quien no va a comprar" |
| Autoridad / contraste | grandes lo usan, casi nadie lo sabe | "Lo usan las empresas grandes y casi ningun negocio local" |
| CTA + loop | "Si queres mas trucos asi, seguime" sobre la imagen de la escena 1 | |

Reglas:
- Afirmaciones verdaderas. Nada de datos inventados ni promesas de salud/dinero falsas: la marca del usuario vende confianza.
- Espanol rioplatense (vos), frases cortas, una idea por escena.
- Marcar 1 palabra clave por escena con `*asteriscos*` (frases de varias palabras: `*lead scoring:*`). 3-4 emojis en todo el guion, pegados a la palabra.
- La ultima escena reusa la imagen 1 con `"movimiento": "zoom-out"` y `"pop": false`; la escena 1 lleva `"pop": false`. Asi el loop no se nota.

## 2. Imagenes

Un prompt de estilo FIJO (`estilo_imagen` en el guion) que se agrega al final del prompt de cada escena. Base:
"Semi-realistic 2D digital illustration, vertical 9:16, warm brown and amber palette, soft painterly shading, subtle paper texture, strong dark vignette, moody warm desk-lamp lighting, empty dark space in the upper third. No text, no letters, no numbers, no logos."
El tercio superior vacio es para los subtitulos.

Con Canva conectado (MCP):
1. `generate-image` (aspectRatio PORTRAIT_9_16) por escena, en paralelo. El resultado inline es solo una miniatura de 112 px: NO sirve.
2. Para bajar en resolucion completa: poner los assets en paginas de un diseno 1080x1920 y exportar JPG (`export-design`, width 1080, height 1920) y bajar con curl a `img/NN.jpg`.
   - Camino barato: `copy-design` de un diseno 1080x1920 existente -> `read-design` con `open_transaction` -> `edit-design` `add_page` (1080x1920) por escena -> `insert_fill` (top 0, left 0, 1080x1920) con cada asset -> mostrar preview al usuario y pedir aprobacion -> `commit` -> exportar.
   - `create-design` por imagen gasta cuota de generacion de disenos y se corta rapido (quota_exceeded). Evitarlo.
Sin Canva: el usuario genera las imagenes en ChatGPT/Gemini/Midjourney con los mismos prompts y las deja en `img/`.
Opcional: cualquier escena puede ser un `.mp4` (clip de imagen-a-video de Kling/Veo/Seedance/Hailuo); el render lo usa tal cual.

## 3. Voz + tiempos

```bash
pip install edge-tts            # una vez
python3 video-factory/reel.py voz video-factory/proyectos/<nombre>/guion.json
```
Voz gratis `es-AR-TomasNeural` (o `es-AR-ElenaNeural`). Ritmo viral medido en reels exitosos: ~220 palabras/min, voz masculina expresiva (~130 Hz) -> `velocidad` "+20%" a "+25%". Alternativas gratis mas parecidas al narrador viral tipico: `es-GQ-JavierNeural`, `es-ES-AlvaroNeural`, `es-MX-JorgeNeural`. Para mas expresividad: ElevenLabs (voz de la biblioteca o clon de la voz PROPIA del usuario; nunca clonar la voz de otro creador). Genera `build/voz.mp3` + `build/timeline.json` (tiempos por palabra, grupos de subtitulos, inicio de cada escena). Revisar que diga "0 sin match exacto" o pocos.
En este contenedor el proxy necesita `SSL_CERT_FILE=/root/.ccr/ca-bundle.crt` (reel.py lo detecta solo).

## 4. Revisar y renderizar

```bash
python3 video-factory/reel.py preview <guion.json>   # preview.jpg: 1 frame por segundo, revisar SIEMPRE con Read
python3 video-factory/reel.py render  <guion.json>   # reel.mp4 1080x1920 30fps, ~1 min
```
Render = Playwright (Node, `render.cjs`) sobre `escena.html` + ffmpeg. Requiere node con `playwright` y ffmpeg.

Que revisar en el preview: subtitulos legibles y no tapan la accion; palabra clave en caja; etiquetas/pulsos en el lugar correcto; ninguna imagen con texto basura; la ultima escena igual a la primera.

## Campos de escena (guion.json)

- `texto` (obligatorio), `imagen` (obligatorio, relativo al guion; .jpg/.png/.mp4)
- `movimiento`: zoom-in | zoom-out | paneo-arriba | paneo-abajo | paneo-izq | paneo-der | quieto
- `etiquetas`: `[{"texto": "LEAD SCORING", "x": 0.5, "y": 0.62}]` (rotulo chico tipo "NERVIO PERONEO")
- `numero`: `{"texto": "1450", "x": 0.3, "y": 0.85}` (numero grande que cuenta hacia arriba)
- `pulsos`: `[[x, y]]` brillo rojo que late (dolor, punto caliente)
- `pop`: false para quitar el micro-zoom de corte
- `subtitulos_y`: posicion vertical (px, default 330) si el subtitulo tapa algo importante de esa escena
Globales: `voz`, `velocidad`, `sfx` (whoosh en cada corte), `musica` (archivo), `volumen_musica`, `palabras_por_grupo`, `salida`.
