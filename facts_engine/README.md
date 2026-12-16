# Motor "datos raros" (estilo Weird Little Facts)

Genera un Short vertical 1080x1920 de 45-70 s, 100 % gratis:

1. **Guion**: Gemini (misma GEMINI_API_KEY del bot, modelos flash gratis) escribe un JSON con titulo, descripcion, reparto y 15-18 lineas;
   cada linea trae escenario, plano (wide/medium/close), personajes (expresion, pose), objetos, camara, grafico emergente, globo y SFX.
   Si Gemini falla se usa una historia de reserva de `stories/`; si ya se usaron todas, el bot vuelve al video de frutas.
2. **Voz**: edge-tts (es-MX-JorgeNeural, +20 %) con tiempos por palabra (WordBoundary) -> subtitulos de 1-3 palabras exactos.
3. **Arte** (Pillow + numpy, procedural): `characters.py` (monitos con cabeza circular, cuerpo capsula, extremidades negras, 10 expresiones,
   11 poses, pelos/sombreros/ropa), `props.py` (avion, camion, bus, barco, puente, terminal, cinta de equipaje, pinos... con contorno negro),
   `scenes.py` (ice, field, airport, terminal, office, city, sea, road, desert, factory, farm, beach, mountain), `overlay.py` (calendario,
   contador, numero gigante, etiqueta, X roja, check, flecha gigante, barras, corte transversal, emoji, !/?, globos, subtitulos).
4. **Audio**: `audio.py` sintetiza musica de suspenso y SFX (pop, boing, whoosh, clonk, crack, splash...) con numpy.
5. **Render**: `render.py` compone cada plano (camara lineal, cortes cada 1.5-3 s) en paralelo y une con ffmpeg (libx264 + AAC, loudnorm).

Prueba local: `python -m facts_engine.engine --story facts_engine/stories/hielo_lento.json --out sample.mp4`
(con `--llm` escribe un guion nuevo). Activacion en `config.json` -> `facts_engine.enabled`.
