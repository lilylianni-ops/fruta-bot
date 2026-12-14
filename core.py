import traceback
from store import *
import story, video, yt, notify, aiclips, autoviral


def generate(series_id=None):
    e = story.new_episode(series_id)
    if cfg().get("auto_clips"):
        notify.send(f"Episodio {e['n']} [{e.get('series', 'frutas')}] creado: {e['title']} — generando clips y armando solo.")
    else:
        notify.send(f"Episodio {e['n']} listo: {e['title']}\n\nGancho: {e['hook']}\n\n"
                    f"Pega los {len(e['clips'])} prompts de data/episodes/ep{e['n']:03d}/prompts.txt en tus herramientas de video "
                    f"y suelta los clips en data/episodes/ep{e['n']:03d}/clips/")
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


def check_uploads():
    c = cfg()
    for e in ep_list():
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
            print(f"[check_uploads] YouTube rechazo la subida (cuota/limite): {str(ex)[:200]}", flush=True)
            # sin cuota de API: se queda "approved" y se reintenta cuando se reinicie (medianoche del Pacifico)
            if state().get("quota_notified") != today():
                s = state(); s["quota_notified"] = today(); save_state(s)
                notify.send("Cuota diaria de la API de YouTube agotada; los episodios aprobados quedan en cola para manana.")
            return
        except Exception as ex:
            tries = e.get("upload_attempts", 0) + 1
            e["upload_attempts"], e["error"] = tries, str(ex)[:400]
            e["status"] = "approved" if tries < 3 else "error"  # reintenta 3 veces antes de rendirse
            ep_save(e)
            notify.send(f"Error subiendo el episodio {e['n']} (intento {tries}/3): {e['error']}")
            traceback.print_exc()
