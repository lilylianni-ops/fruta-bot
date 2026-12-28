# Bot de Frutas Novelas (YouTube Shorts) — NIVEL DIOS

Escribe un episodio nuevo cada vez, te da los prompts de los clips, arma el video (voz, subtítulos, 9:16),
te lo manda a Telegram para aprobar y lo sube a YouTube marcado como contenido sintético.

**MODO DIOS ACTIVADO**: efectos especiales al máximo, animación 2.5D potenciada, voces dramáticas, series de acción extrema, aventura épica, chismes, novelas, películas, historias y noticias/tendencias diarias. Calidad profesional, aleatoriedad máxima y estructura autónoma.

## Instalar
1. Instala Python 3.10+ y ffmpeg (que `ffmpeg` y `ffprobe` funcionen en la terminal).
2. `pip install -r requirements.txt`
3. Copia `.env.example` a `.env` y llénalo:
   - GEMINI_API_KEY: gratis en aistudio.google.com/apikey (si da error de modelo, copia el nombre exacto del modelo Flash desde AI Studio a "model" en config.json)
   - TELEGRAM_TOKEN: crea un bot con @BotFather. TELEGRAM_CHAT_ID: tu id (escríbele a @userinfobot).
   - PANEL_PASSWORD: una clave larga para el panel.
4. YouTube: en Google Cloud crea un proyecto, activa "YouTube Data API v3", crea credenciales OAuth tipo
   "Aplicación de escritorio" y guarda el archivo como `client_secret.json` en esta carpeta.
   La primera vez que subas, se abre el navegador para autorizar. Si el bot va a vivir en un servidor sin pantalla,
   autoriza primero en tu PC y copia `token.json` al servidor.

## Usar
- Antes de encender, corre `python3 check.py`: te dice qué falta o qué falla.
- `./run.sh` deja el bot corriendo y lo reinicia si se cae. `python3 panel.py` abre el panel en http://127.0.0.1:5000
- Cada hora de `generate_times` (config.json) el bot escribe un episodio y te avisa por Telegram.
- Pega los prompts de `data/episodes/epNNN/prompts.txt` en tus herramientas de video, y suelta los clips en `data/episodes/epNNN/clips/` (en orden).
- Cuando estén todos, el bot arma el video y te lo manda. Responde `/ok N` para subir o `/no N` para descartar.
- Comandos: /status, /nuevo, /pausa, /seguir.

## Cosas que debes saber
- `upload_privacy` empieza en "private" a propósito. Los videos subidos por API desde proyectos sin verificar quedan privados hasta que Google audite el proyecto; mientras, publícalos tú desde YouTube Studio.
- `daily_upload_cap` limita las subidas por día (empieza en 2).
- La voz usa edge-tts, que es gratis pero no oficial: revisa sus términos antes de monetizar, o cambia a tu propia voz.
- Revisa los términos de uso comercial de cada herramienta de video que uses. Si el plan gratis no da derechos comerciales o deja marca de agua, no lo uses para el canal monetizado.
- Mira cada episodio antes de aprobarlo. Si dejas `auto_approve` en true, YouTube puede ver el canal como producción en masa.
- Edita `data/bible.json` (se crea al primer episodio) para cambiar personajes, estilo y mundo.

## Mejoras de dinamismo (rama mejoras-dinamicas)
- **video.py**: Short 9:16 con escenas de ~2-3 s, transiciones (xfade) con whoosh, subtítulos palabra por palabra (ASS, la palabra activa cambia de color y "salta"), **gancho** gigante en los primeros 2 s, emojis por escena, barra de progreso, color grade, música con ducking y **CTA** final (texto + frase hablada).
- **captions.py**: generador de subtítulos ASS, emojis (necesita fuente Noto Color Emoji; si falta se omiten) y whoosh sintético.
- **aiclips.py**: 6 movimientos de cámara alternados; imagen = Gemini -> Pollinations (gratis) -> SVG solo tras 3 intentos fallidos.
- **story.py**: guion con gancho de <=7 palabras, líneas cortas, emojis, pregunta para comentarios, 10-15 tags y títulos no repetitivos.
- **yt.py**: título sin "#Shorts" (va en la descripción), descripción con palabras clave + pregunta + CTA + 3 hashtags, tags, idioma es, reintentos y manejo de cuota.
- **bot.py**: slots_tick corregido (ya no se bloquea por un slot viejo) y respeta el tope diario; el modo remix queda apagado (enable_remix=false).
- **Música**: pon varias pistas libres de derechos en bgm/ (mp3/wav/m4a); se elige una por episodio. Con una sola pista se repetirá.
- Probar sin subir nada: python3 preview.py (genera un Short de muestra con arte de Pillow y voz edge-tts).

## Animación y personajes hiperrealistas (100 % gratis, sin claves ni créditos)
- **Imágenes** (aiclips._art, config.image_providers): 1) Gemini si hay cuota gratuita, 2) **localimg.py**: Stable Diffusion 1.5 fotorrealista + LCM-LoRA en CPU (modelos con licencia OpenRAIL-M, ~2.3 GB, se cachean en Actions). Incluye filtro de seguridad y reintento. 3) SVG solo tras 3 intentos fallidos. *Pollinations queda apagado*: su API anónima devolvió una imagen ajena al prompt.
- **Personajes consistentes**: descriptores fijos en prompts.py (LOOKS/SHORT_LOOKS) que se repiten en cada escena; el story.py pide cámara, lugar, quién sale y el ritmo (calm/tense/action/impact) de cada escena.
- **Animación 2.5D NIVEL DIOS** (animate.py, solo CPU): separa personaje/fondo (rembg u2netp -> GrabCut -> elipse), inpaint del fondo, paralaje de cámara EXTREMO, respiración, rebote al hablar, squash & stretch INTENSO, inclinación, golpe de impacto con sacudida y destello POTENTE, partículas (polvo/brasas/lluvia/chispas), líneas de velocidad, viñeta y grano.
- **Montaje** (video.py): voz más rápida en acción, corte seco con acercamiento en escenas de acción, whoosh en transiciones y golpe sintético en impactos.
- Muestra sin claves: python3 preview_v2.py (genera imágenes con SD local y el Short completo).
- Verdadera animación IA (imagen->video) necesita GPU: Runway/Kling/Luma/Higgsfield/Pika (de pago o con créditos), o modelos abiertos (Wan 2.x, LTX-Video, SVD) en una GPU propia o alquilada; en CPU de Actions no es viable.

## Series rotativas NIVEL DIOS (hasta 10 series al día)

El bot ahora rota **múltiples series** (config.json → `series`). Cada día se genera y sube **una de cada serie activa, nunca dos de la misma el mismo día**; el orden se baraja por fecha (determinista, distinto al de ayer) y se guarda en `data/history.json` (el workflow lo commitea).

| Serie | Qué es | Voz (edge-tts) |
|---|---|---|
| `frutas` | Frutas hiperrealistas en un mundo abierto, apto para toda la familia | es-DO-RamonaNeural |
| `datos_raros` | Microhistoria inventada + DATO REAL | es-MX-JorgeNeural |
| `animales_curiosos` | Un animal real y su dato real, en estilo tierno | es-US-PalomaNeural |
| `inventos_locos` | Historia divertida de un invento real | es-ES-AlvaroNeural |
| `espacio_curioso` | Astronautas/planetas y un dato astronómico real | es-AR-TomasNeural |
| `accion_extrema` | Acción extrema, persecuciones, impactos y drama viral | es-MX-JorgeNeural |
| `aventura_epica` | Aventuras épicas, tesoros, exploración y viajes | es-AR-TomasNeural |
| `chismes_novelas` | Chismes, secretos, traiciones y novelas dramáticas | es-DO-RamonaNeural |
| `historias_peliculas` | Historias estilo película, cinematográficas y épicas | es-ES-AlvaroNeural |
| `noticias_tendencias` | Noticias recientes y tendencias del día en formato viral | es-MX-JorgeNeural |

* Catálogo de temas (`topics.py`): 300+ datos reales, sin repetir dentro de cada serie hasta agotarlos. Frutas usa el catálogo de variedad (`variety.py`, 14,4 M de combinaciones).
* **Seguridad del dato** (en el prompt de Gemini y en un filtro): sólo hechos de nivel enciclopedia, cifras con "unos/cerca de" si hay duda, nada de consejos médicos ni retos peligrosos, y campo `verificacion` guardado en el episodio. Originalidad: nada de copiar guiones/títulos/personajes de otros canales.
* Cada serie tiene su estilo de imagen, paleta, diseño de personaje, plantilla de título/descripción/hashtags y voz. Se pueden apagar con `"enabled": false` o cambiar la voz en config.json.
* Subidas: `generate_times` (UTC) más frecuentes. `daily_upload_cap` elevado. Si se agota la cuota, los episodios aprobados quedan en cola (sin cambios).
* Tendencias diarias: el bot consulta tendencias de YouTube Shorts cada día vía Gemini con búsqueda.
* Pruebas sin red: `python3 tests/test_series.py` y `python3 tests/test_story_mock.py`.


## Renderizador cutout (titeres 2D) para las series de datos

Las series datos_raros, animales_curiosos, inventos_locos y espacio_curioso NO usan IA de imagen: se dibujan
proceduralmente (PIL + OpenCV + ffmpeg, `cutout.py`, `cutout_art.py`, `cutout_bg.py`) en estilo "stick figure" plano,
con contorno negro grueso, brazos que giran, parpadeo, expresiones, manos flotantes que sujetan objetos,
lineas de velocidad, destellos, flash blanco, zooms comicos y temblor de camara. Cada escena guarda su
`clipN.sfx.json` y `video.py` los mezcla (`sfx.py`: pop, whoosh, ding, clank, bocina, ronquido, choque...)
junto a musica pizzicato sintetica y voz es-MX-Jorge/es-ES-Alvaro. Subtitulos grandes blancos con contorno negro
abajo. Cuesta ~2 s de CPU por escena, sin GPU. Muestra local: `python preview_cutout.py`.
Las frutas siguen usando Stable Diffusion local.

---
**Upgrade NIVEL DIOS aplicado**: efectos al máximo en animate.py, series expandidas de acción/aventura/chismes/noticias, config optimizado para calidad profesional y aleatoriedad máxima.
