"""Prueba sin red: genera un episodio de cada serie de datos con un 'Gemini' simulado y verifica prompts, voz, hashtags y descripcion.
Usa una carpeta temporal (no toca data/). python3 tests/test_story_mock.py"""
import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
tmp = Path(tempfile.mkdtemp())
import store
store.DATA = tmp; store.EPS = tmp / "episodes"; store.EPS.mkdir()
import series, variety
series.HISTORY = tmp / "history.json"; variety.HISTORY = tmp / "history.json"
import story, prompts, yt

N = 20
TITLES = ["Pip hizo su torre 20 CM más ALTA… a propósito 🏗️", "El pingüino que contó 300 pasos 🐧", "Inventó una lámpara de 7 ruedas 💡", "Luna cruzó 9 planetas en un día 🚀", "Una cometa de papel contra el viento 🪁"]
CNT = [0]
def fake(prompt, system=None, search=False, as_json=False):
    try:
        names = [c["name"] for c in json.loads(prompt.split("\n")[0])["reparto_de_esta_historia"]]
    except Exception:
        names = ["Pip"]
    clips = [{"prompt": f"Pip holds a red ruler near a tall tower, scene {i}", "props": ["a red ruler"], "action": "pointing at the tower",
              "keywords": ["regla"], "callout": "15 CM" if i % 2 == 0 else "", "camera": "medium full-body shot", "setting": "sunny desert canyon",
              "who": [names[0]], "speaker": names[0] if i % 4 == 1 else "", "location": "workshop" if i < 8 else "park", "beat": "impact" if i == N - 1 else "action"} for i in range(N)]
    return json.dumps({"title": TITLES[CNT.__setitem__(0, CNT[0] + 1) or CNT[0] % 5], "hook": "Pip hizo su torre veinte centímetros más alta, a propósito.",
        "narration": ["Pip hizo su torre veinte centímetros más alta, a propósito."] + [f"Línea {i} con una regla roja en la mano." for i in range(1, N)],
        "resolucion": "La torre más alta era la única que no se hundía, por eso lo hizo a propósito.", "fact": "El hielo flota porque al congelarse el agua ocupa más espacio y es menos densa que el agua líquida.", "verificacion": "Enciclopedia Británica",
        "emojis": ["🏗️"] * N, "cast": [{"name": "Pip", "look_en": "a cute simple cartoon character with a big round head, dot eyes, egg-shaped body, stick legs and a yellow hard hat"}],
        "clips": clips, "summary": "x", "question": "¿Quién gana?", "description": "Una historia con dato real.", "tags": ["torres", "datos"]}, ensure_ascii=False)
story._gen = fake
story.trends_text = lambda: "(sin tendencias)"

for sid in ["datos_raros", "animales_curiosos", "inventos_locos", "espacio_curioso"]:
    e = story.new_episode(sid)
    assert e["series"] == sid and len(e["clips_short"]) == N and len(e["callouts"]) == N
    assert e["voice"] == series.get(sid)["voice"] and e["neg_short"]
    d = yt.make_description(e)
    assert "dato es real" in d and series.get(sid)["hashtags"] in d, d
    tg = yt.make_tags(e)
    assert "novela de frutas" not in tg and "shorts" in tg, tg
    print(sid, "|", e["voice"], "|", e["title"], "|", e["topic"][:50])
print(e["clips_short"][0]); print(e["clips"][0][:300])
h = series.load()
assert len([u for u in h["used"]]) == 4 and all(u.get("topic_id") for u in h["used"])
# datos con medicina se rechazan
calls = []
def fake2(prompt, *a, **k):
    calls.append(1)
    d = json.loads(fake(prompt))
    if len(calls) == 1:
        d["fact"] = "Este tratamiento cura la tos de forma natural, tomando una dosis diaria."
    else:
        d["title"] = "Un hilo azul de 12 metros 🧵"
    return json.dumps(d, ensure_ascii=False)
story._gen = fake2
e = story.new_episode("datos_raros")
assert len(calls) == 2, "debe rechazar el primer intento por consejo medico"
assert 1 <= len(e["cast"]) <= 4 and all(c.get("voice") for c in e["cast"]) and any(e["speakers"]) and e["scenes"][0].get("location")
print("OK mock; reintento por regla de seguridad:", len(calls), "| reparto:", [c["name"] for c in e["cast"]])
