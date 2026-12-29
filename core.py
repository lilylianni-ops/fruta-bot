import random, subprocess, traceback, shutil, datetime as dt
from store import *
import story, video, yt, notify, aiclips, autoviral


def generate(series_id=None):
    e = story.new_episode(series_id)
    if e.get("status") in ("approved", "waiting_approval"):
        return e  # facts_engine ya generó y armó el episodio completo
    if cfg().get("auto_clips"):
        notify.send(f"Episodio {e['n']} [{e.get('series', 'frutas')}] creado: {e['title']} — generando clips y armando solo.")
    else:
        notify.send(f"Episodio {e['n']} listo: {e['title']}\n\nGancho: {e['hook']}\n\n"
                    f"Pega los {len(e['clips'])} prompts de data/episodes/ep{e['n']:03d}/prompts.txt en tus herramientas de video "
                    f"y suelta los clips en data/episodes/ep{e['n']:03d}/clips/")
    return e


def generate_slot():
    """Alterna al azar entre el motor de datos raros (facts_engine) y las novelas de frutas.
    La proporción la marca facts_engine.mix en config.json (0.5 = mitad y mitad)."""
    fc = cfg().get("facts_engine") or {}
    use_facts = fc.get("enabled") and random.random() < float(fc.get("mix", 0.5))
    if use_facts:
        try:
            e = generate_facts()
            check_uploads()
            return e
        except Exception as ex:
            traceback.print_exc()
            notify.send(f"Motor de datos raros fallo ({str(ex)[:200]}); uso el video de frutas de respaldo.")
    story.refresh_trends()
    return generate("frutas")


def generate_facts():
    from facts_engine import engine as FE
    fc = cfg().get("facts_engine") or {}
    avoid = [x.get("title", "") for x in ep_list() if x.get("series") == "weirdfacts"][-60:]
    n = len(ep_list()) + 1
    e = {"n": n, "series": "weirdfacts", "title": "(generando)", "status": "assembling", "narration": [], "made_for_kids": False}
    ep_save(e)
    work = ep_dir(n) / "work"
    try:
        info = FE.make(ep_dir(n) / "final.mp4", work=work, avoid=avoid, workers=fc.get("workers"), use_llm=fc.get("llm", True))
    except Exception as ex:
        e["status"], e["error"] = "error", str(ex)[:400]
        ep_save(e)
        raise
    try:
        story_json = (work / "story.json").read_text(encoding="utf-8")
        (ep_dir(n) / "facts_story.json").write_text(story_json, encoding="utf-8")
    except Exception:
        pass
    shutil.rmtree(work, ignore_errors=True)
    # portada con texto (gancho/titulo) — los videos de datos raros antes subian sin thumbnail
    try:
        d = ep_dir(n)
        frame = d / "thumb_frame.png"
        subprocess.run(["ffmpeg", "-y", "-ss", "0.9", "-i", str(d / "final.mp4"),
                        "-frames:v", "1", str(frame)], check=True, capture_output=True)
        import thumbs
        thumbs.make(frame, d / "thumb.jpg", info.get("hook") or "", info["title"],
                    cfg().get("channel_name", ""))
        frame.unlink(missing_ok=True)
    except Exception as tex:
        print("thumbnail facts fallo:", str(tex)[:160], flush=True)
    e.update(title=info["title"], description=info.get("description") or "", tags=info.get("tags") or [], duration=info["duration"],
             render_seconds=info.get("seconds_total"), status="approved" if cfg().get("auto_approve") else "waiting_approval")
    ep_save(e)
    notify.send(f"Episodio {n} [datos raros] listo: {e['title']} ({int(info['duration'])} s, render {int(info.get('seconds_total', 0))} s).")
    return e


def build(n):
    e = ep_load(n)
    e["status"] = "assembling"
    ep_save(e)
    try:
        if cfg().get("use_autoviral") and autoviral.available():
            path, secs = autoviral.produce(n)
        else:
            path, secs = video.assemble(n)
    except Exception as ex:
        e["status"], e["error"] = "error", str(ex)[:400]
        ep_save(e)
        notify.send(f"Error armando el episodio {n}: {e['error']}")
        return
    e["status"] = "waiting_approval"
    ep_save(e)
    notify.send_video(path, f"Episodio {n}: {e['title']} ({int(secs)} s)\nResponde /ok {n} para subir o /no {n} para descartar.")
    notify.send(f"Episodio {n} armado. Falta tu aprobación (/ok {n} o /no {n}).")
    if cfg().get("auto_approve"):
        approve(n)


def check_clips():
    auto = cfg().get("auto_clips")
    for e in ep_list():
        if e["status"] != "waiting_clips":
            continue
        need = len(e["narration"])
        if auto and len(video.find_clips(e["n"])) < need:
            tries = e.get("clip_attempts", 0)
            try:
                # las 3 primeras veces no se acepta el SVG de respaldo: mejor reintentar que subir arte feo
                aiclips.ensure_clips(e["n"], allow_svg=tries >= 3)
            except Exception as ex:
                e["clip_attempts"] = tries + 1
                ep_save(e)
                if tries in (0, 3, 8):  # avisa pocas veces, no cada 20 min
                    notify.send(f"Clips del episodio {e['n']} pendientes (intento {tries + 1}): {str(ex)[:250]}")
                traceback.print_exc()
                continue
        if len(video.find_clips(e["n"])) >= need:
            build(e["n"])


def approve(n):
    e = ep_load(n)
    if e and e["status"] in ("waiting_approval", "error"):
        e["status"] = "approved"
        ep_save(e)
    check_uploads()


def reject(n):
    e = ep_load(n)
    if e:
        e["status"] = "rejected"
        ep_save(e)


def _blocked():
    """True si YouTube rechazo hace poco por cuota/limite: no se reintenta en cada vuelta (cada intento gasta cuota y minutos)."""
    until = state().get("upload_block_until")
    if until and dt.datetime.utcnow().isoformat(timespec="seconds") < until:
        print(f"[check_uploads] subidas en pausa hasta {until} UTC ({state().get('upload_block_reason')}).", flush=True)
        return True
    return False


def _block(ex):
    now = dt.datetime.utcnow()
    if getattr(ex, "reason", "") == "uploadLimitExceeded":
        until, why = now + dt.timedelta(hours=3), "limite de subidas del canal (ventana de 24 h)"
    else:
        until = now.replace(hour=8, minute=5, second=0, microsecond=0)      # medianoche del Pacifico
        if until <= now:
            until += dt.timedelta(days=1)
        why = "cuota diaria de la API"
    s = state()
    s["upload_block_until"], s["upload_block_reason"] = until.isoformat(timespec="seconds"), getattr(ex, "reason", "quota")
    save_state(s)
    if s.get("quota_notified_until") != s["upload_block_until"]:
        s["quota_notified_until"] = s["upload_block_until"]
        save_state(s)
        notify.send(f"YouTube rechazo la subida: {why}. Los episodios quedan en cola y se reintenta despues de {until.strftime('%H:%M')} UTC.")


def check_uploads():
    c = cfg()
    if _blocked():
        return
    # la promo diaria sube primero cuando hay varios episodios aprobados en cola
    for e in sorted(ep_list(), key=lambda x: x.get("series") != "promo"):
        if e["status"] != "approved":
            continue
        if state()["uploads"].get(today(), 0) >= c["daily_upload_cap"]:
            return
        try:
            vid = yt.upload(ep_dir(e["n"]) / "final.mp4", e, c["upload_privacy"])
            e["status"], e["youtube_id"] = "uploaded", vid
            ep_save(e)
            thumb = ep_dir(e["n"]) / "thumb.jpg"
            if c.get("set_thumbnail") and thumb.exists():
                try:
                    yt.set_thumbnail(vid, thumb)
                except Exception as tex:
                    print("miniatura no aplicada:", str(tex)[:160], flush=True)
            s = state()
            s["uploads"][today()] = s["uploads"].get(today(), 0) + 1
            save_state(s)
            notify.send(f"Subido el episodio {e['n']} ({c['upload_privacy']}): https://youtu.be/{vid}")
        except yt.QuotaExceeded as ex:
            print(f"[check_uploads] YouTube rechazo la subida ({ex.reason}): {str(ex)[:200]}", flush=True)
            _block(ex)
            return
        except Exception as ex:
            tries = e.get("upload_attempts", 0) + 1
            e["upload_attempts"], e["error"] = tries, str(ex)[:400]
            e["status"] = "approved" if tries < 3 else "error"  # reintenta 3 veces antes de rendirse
            ep_save(e)
            notify.send(f"Error subiendo el episodio {e['n']} (intento {tries}/3): {e['error']}")
            traceback.print_exc()
