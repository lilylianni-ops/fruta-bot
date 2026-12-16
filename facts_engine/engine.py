"""Motor 'datos raros' estilo Weird Little Facts: guion JSON -> voz con tiempos -> planos 2.5D -> mp4 vertical 1080x1920.
Uso: python -m facts_engine.engine --story facts_engine/stories/hielo_lento.json --out sample.mp4"""
import json, time, argparse, shutil
from pathlib import Path
from . import tts, audio, render, script


def make(out_mp4, story=None, work=None, avoid=(), workers=None, use_llm=True):
    t0 = time.time()
    out_mp4 = Path(out_mp4).resolve()
    work = Path(work or out_mp4.with_suffix("")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    if story is None:
        try:
            story = script.write_story(avoid) if use_llm else script.fallback_story(avoid)
        except Exception as e:
            print("[facts] Gemini fallo, uso historia de reserva:", e, flush=True)
            story = script.fallback_story(avoid)
    else:
        story = script.validate(story)
    (work / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    wav, timeline, total = tts.synth_lines([l["text"] for l in story["lines"]], work / "tts")
    words = [w for tl in timeline for w in tl["words"]]
    shots, events = render.plan(story, timeline)
    env = audio.envelope(wav, render.FPS)
    env = env / max(1e-6, float(env.max()))
    mixed = audio.mix(wav, total, events, work / "mix.wav", seed=story.get("seed", 0))
    t1 = time.time()
    render.render_video(story, shots, env * 0.25, words, total, mixed, out_mp4, work, workers)
    info = {"path": str(out_mp4), "title": story.get("title"), "description": story.get("description"), "tags": story.get("tags"),
            "duration": round(total, 2), "shots": len(shots), "seconds_total": round(time.time() - t0, 1), "seconds_render": round(time.time() - t1, 1)}
    print("[facts]", json.dumps(info, ensure_ascii=False), flush=True)
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--story"); ap.add_argument("--out", default="facts_sample.mp4"); ap.add_argument("--workers", type=int)
    ap.add_argument("--llm", action="store_true")
    a = ap.parse_args()
    st = json.loads(Path(a.story).read_text()) if a.story else None
    make(a.out, st, workers=a.workers, use_llm=a.llm)
