import os, re, time, threading, datetime as dt, traceback
from pathlib import Path
from store import *
import time as _time
import core, notify, story, autoviral
_T0 = _time.time()

os.environ.setdefault("GH_ACTIONS", os.environ.get("GITHUB_ACTIONS", ""))

_YT_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:youtube\.com|youtu\.be)/\S+")
_URL_RE = re.compile(r"https?://[^\s]+")


def _card(title, sub="", pct=0):
    notify.card(title, sub, pct)


def _process_src(src, topic):
    try:
        if os.getenv("GH_ACTIONS"):
            import ghremix, yt
            _card("EDITANDO VIDEO", topic or "en la nube", 2)

            def _prog(msg, pct):
                _card(msg.upper()[:38], topic or "", pct)

            out = ghremix.edit_video(src, topic=topic, progress=_prog)
            _card("VIDEO LISTO", "enviando resultado", 97)
            notify.send_video(out, "Video editado: voz nueva, subtítulos, música y anti-copyright.")
            _card("SUBIENDO A YOUTUBE", "", 98)
            try:
                vid = yt.upload(out, {
                    "title": (topic or "Short editado")[:90],
                    "description": "Video editado con ayuda de IA.\n#Shorts",
                    "tags": [],
                }, cfg().get("upload_privacy", "private"))
                notify.send(f"Subido a YouTube: https://youtu.be/{vid}")
                _card("COMPLETADO", f"youtu.be/{vid}", 100)
            except Exception as e2:
                notify.send(f"Editado, pero falló la subida a YouTube: {str(e2)[:200]}")
                _card("EDICION LISTA", "fallo la subida a YouTube", 100)
        else:
            _card("EDITANDO VIDEO", "servidor local", 2)
            out = autoviral.remix_video(src, topic=topic)
            notify.send_video(out, "Listo: marca de agua eliminada, voz nueva, subtítulos y música.")
            _card("COMPLETADO", "video entregado", 100)
    except Exception as ex:
        traceback.print_exc()
        notify.send(f"Error editando el video: {str(ex)[:300]}")
        _card("ERROR", str(ex)[:50], 0)


def _remix_file(msg):
    media = msg.get("video") or msg.get("document") or {}
    file_id = media.get("file_id")
    if not file_id:
        return
    try:
        d = Path("data/remix")
        d.mkdir(parents=True, exist_ok=True)
        src = d / f"src_{int(time.time())}.mp4"
        notify.download_file(file_id, src)
    except Exception as ex:
        if "too big" in str(ex).lower() or "file is too" in str(ex).lower():
            notify.send("Ese video pesa más de 20MB (límite de Telegram). "
                        "Comprímelo primero o usa un Short más corto.")
        else:
            traceback.print_exc()
            notify.send(f"Error editando el video: {str(ex)[:300]}")
        return
    try:
        topic = (msg.get("caption") or "").strip()
        if not topic:
            notify.send("Detectando el tema del video...")
            try:
                topic = autoviral.describe_video(src)
                notify.send(f"Tema detectado: {topic}")
            except Exception as ex:
                notify.send(f"No pude analizar el video ({str(ex)[:120]}), uso tema genérico.")
                topic = ""
        _process_src(src, topic)
    except Exception as ex:
        traceback.print_exc()
        notify.send(f"Error editando el video: {str(ex)[:300]}")


def _direct_download(url, base):
    """Descarga directa para URLs que yt-dlp no soporta (archivos .mp4, etc.)."""
    import requests
    r = requests.get(url, stream=True, timeout=60,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    ctype = (r.headers.get("Content-Type") or "").lower()
    path = url.split("?")[0]
    ext = ".mp4"
    low = path.lower()
    for e in (".mp4", ".mkv", ".webm", ".mov", ".avi"):
        if low.endswith(e):
            ext = e
            break
    else:
        if "webm" in ctype:
            ext = ".webm"
        elif "quicktime" in ctype or "mov" in ctype:
            ext = ".mov"
    out = base.with_suffix(ext)
    with open(out, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    return out


def _remix_url(text):
    m = _URL_RE.search(text)
    if m:
        url = m.group(0).rstrip(".,;)")
    else:
        ym = _YT_RE.search(text)
        if not ym:
            return
        url = "https://" + ym.group(0)
    try:
        import yt_dlp
        d = Path("data/remix")
        d.mkdir(parents=True, exist_ok=True)
        base = d / f"yt_{int(time.time())}"
        is_yt = bool(_YT_RE.search(url))
        # Normalizar links de Google Drive a formato de descarga directa
        dm = re.search(r"drive\.google\.com/file/d/([\w-]+)", url) or \
             re.search(r"drive\.google\.com/open\?id=([\w-]+)", url)
        if dm:
            url = f"https://drive.google.com/uc?export=download&id={dm.group(1)}"
            is_yt = False
        where = "YouTube" if is_yt else "enlace"
        _card("DESCARGANDO VIDEO", f"desde {where}", 1)
        opts = {
            "format": "bv*+ba/b" if is_yt else "best[ext=mp4]/best",
            "merge_output_format": "mp4",
            "outtmpl": str(base) + ".%(ext)s",
            "quiet": True,
            "no_warnings": True,
            "js_runtimes": {"node": {}},
        }
        if is_yt:
            opts["extractor_args"] = {
                "youtube": {
                    "player_client": ["tv", "android_vr", "ios", "mweb", "web_safari"],
                }
            }
        ck = os.environ.get("YT_COOKIES", "cookies.txt")
        if is_yt and Path(ck).exists():
            opts["cookiefile"] = ck
            notify.send("Usando sesion de YouTube para descargar...")
        last_err = None
        info = None
        for attempt in range(2):
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                last_err = None
                break
            except Exception as ex:
                last_err = ex
                if attempt == 0:
                    notify.send("Reintentando descarga...")
                    time.sleep(15)
        src = None
        if last_err is None:
            for f in sorted(d.glob(f"{base.name}.*")):
                if f.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov"):
                    src = f
        if (not src or not src.exists()) and last_err is not None and not is_yt:
            # yt-dlp no pudo: intentar descarga HTTP directa del archivo
            try:
                notify.send("yt-dlp fallo, intento descarga directa...")
                src = _direct_download(url, base)
                last_err = None
            except Exception as ex2:
                last_err = ex2
        if not src or not src.exists():
            if last_err:
                raise last_err
            cands = sorted(d.glob("yt_*.mp4"), key=lambda p: p.stat().st_mtime)
            src = cands[-1] if cands else None
        if not src:
            raise RuntimeError("la descarga no produjo archivo")
        topic = ((info or {}).get("title") or "").strip() or msg_caption(text)
        notify.send(f"Descargado: {src.name} — analizando y editando...")
        _process_src(src, topic)
    except Exception as ex:
        traceback.print_exc()
        msg = str(ex)[:300]
        if "not a bot" in msg.lower():
            msg += " — YouTube está bloqueando la sesión; hay que re-exportar cookies.txt y actualizar el secret YT_COOKIES."
        if "401" in msg or "403" in msg or "Unauthorized" in msg or "Forbidden" in msg:
            msg += " — Si es Google Drive, activa 'Cualquier persona con el enlace' en Compartir."
        notify.send(f"Error con el video del enlace: {msg}")


def msg_caption(text):
    """Texto que no es la URL se usa como tema/caption opcional."""
    return _URL_RE.sub("", text).strip()


def slots_tick():
    s, c = state(), cfg()
    if s["paused"]:
        print("[slots_tick] Bot en pausa.", flush=True)
        return
    now = dt.datetime.now()
    done = s["slots"].setdefault(today(), [])
    print(f"[slots_tick] hora={now.strftime('%H:%M')} slots_hoy={done} generate_times={c['generate_times']}", flush=True)
    for slot in c["generate_times"]:
        h, m = map(int, slot.split(":"))
        diff = (now - now.replace(hour=h, minute=m, second=0, microsecond=0)).total_seconds() / 60
        if diff < 0 or slot in done:
            continue
        done.append(slot)
        save_state(s)
        if diff > 120:
            # slot vencido hace mucho (p. ej. el runner estuvo caido): se marca y se sigue con el siguiente slot
            print(f"[slots_tick] Slot {slot} fuera de ventana (diff={diff:.1f}m > 120m).", flush=True)
            continue
        if state()["uploads"].get(today(), 0) >= c.get("daily_upload_cap", 5):
            print("[slots_tick] Tope diario alcanzado, no se genera.", flush=True)
            return
        queued = [e for e in ep_list() if e.get("status") in ("approved", "waiting_approval")]
        if len(queued) >= 3:
            print(f"[slots_tick] Hay {len(queued)} episodios esperando subida; no se genera otro (ahorra minutos).", flush=True)
            return
        import series as _series
        if cfg().get("one_per_series_per_day", True) and _series.next_series() is None:
            print("[slots_tick] Ya salio hoy un video de cada serie; no se genera otro.", flush=True)
            return
        print(f"[slots_tick] Activando slot={slot} diff={diff:.1f}m serie={_series.next_series()}", flush=True)
        print("[slots_tick] Refrescando tendencias...", flush=True)
        story.refresh_trends()
        print("[slots_tick] Llamando a core.generate()...", flush=True)
        core.generate()
        print("[slots_tick] core.generate() terminado.", flush=True)
        return


FORCE_FLAG = DATA / "force_upload"


def _uploaded_ids():
    return {e["n"] for e in ep_list() if e.get("status") == "uploaded" and e.get("youtube_id")}


def force_tick():
    """Prueba unica: si existe data/force_upload y no hay ningun episodio en curso, genera uno ahora (sin esperar slot)."""
    if not FORCE_FLAG.exists():
        return
    pend = [e for e in ep_list() if e.get("status") in ("waiting_clips", "assembling", "waiting_approval", "approved")]
    if pend:
        print(f"[force] Ya hay {len(pend)} episodio(s) en curso/en cola; se intenta subir el primero.", flush=True)
        return
    print("[force] Generando un episodio ahora (data/force_upload).", flush=True)
    core.generate()


def handle_commands():
    s = state()
    for u in notify.updates(s["offset"]):
        s = state()
        s["offset"] = u["update_id"] + 1
        proc = s.setdefault("processed", [])
        if u["update_id"] in proc:
            save_state(s)
            continue
        proc.append(u["update_id"])
        s["processed"] = proc[-500:]
        save_state(s)
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id")) != os.getenv("TELEGRAM_CHAT_ID"):
            continue
        gh = bool(os.getenv("GH_ACTIONS"))
        remix_on = bool(cfg().get("enable_remix", False))
        if (msg.get("video") or msg.get("document") or _URL_RE.search(msg.get("text") or "")) and not remix_on:
            notify.send("El modo remix (editar videos de otros) está desactivado: pone enable_remix=true en config.json "
                        "solo para videos tuyos o con permiso. Los comandos /ok /no /nuevo /pausa /seguir /status siguen activos.")
            continue
        if msg.get("video") or msg.get("document"):
            if gh:
                _remix_file(msg)
            else:
                threading.Thread(target=_remix_file, args=(msg,), daemon=True).start()
            continue
        parts = (msg.get("text") or "").split()
        if not parts:
            continue
        if _URL_RE.search(msg["text"]) or _YT_RE.search(msg["text"]):
            if gh:
                _remix_url(msg["text"])
            else:
                threading.Thread(target=_remix_url, args=(msg["text"],), daemon=True).start()
            continue
        cmd, arg = parts[0].lower(), (int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None)
        print(f"[cmd] Recibido comando: {cmd} arg={arg}", flush=True)
        if cmd == "/ok" and arg:
            core.approve(arg)
        elif cmd == "/no" and arg:
            core.reject(arg)
            notify.send(f"Episodio {arg} descartado.")
        elif cmd == "/nuevo":
            core.generate()
        elif cmd == "/pausa":
            s = state(); s["paused"] = True; save_state(s); notify.send("Bot en pausa.")
        elif cmd == "/seguir":
            s = state(); s["paused"] = False; save_state(s); notify.send("Bot activo.")
        elif cmd == "/status":
            eps = ep_list()
            notify.send(f"Episodios: {len(eps)}. Subidos hoy: {state()['uploads'].get(today(), 0)}/{cfg()['daily_upload_cap']}. "
                        f"Pausa: {state()['paused']}.")


def promo_tick():
    """Sexto video diario (promocion de bots de WhatsApp) a las 16:00 UTC (12:00 hora de RD). Aparte de las 5 series; mismas pausas y tope."""
    s, c = state(), cfg()
    pc = c.get("promo") or {}
    if not pc.get("enabled", True) or s["paused"]:
        return
    now = dt.datetime.now()
    h, m = map(int, str(pc.get("time", "16:00")).split(":"))
    diff = (now - now.replace(hour=h, minute=m, second=0, microsecond=0)).total_seconds() / 60
    done = s.setdefault("promo_days", [])
    if diff < 0 or today() in done:
        return
    # ventana hasta casi fin del dia (antes 240 min: si la cadena caia 4 h, la promo del dia se perdia)
    if diff > float(pc.get("window_min", 470)):
        done.append(today()); save_state(s)
        print(f"[promo_tick] Ventana vencida (diff={diff:.0f}m): se omite hoy.", flush=True)
        return
    if s["uploads"].get(today(), 0) >= c.get("daily_upload_cap", 6) or any(e.get("series") == "promo" and e.get("status") in ("waiting_clips", "assembling", "waiting_approval", "approved") for e in ep_list()):
        print("[promo_tick] Tope diario o promo ya en cola; no se genera.", flush=True)
        done.append(today()); save_state(s)
        return
    import promo
    print(f"[promo_tick] Generando el video promocional de hoy (diff={diff:.0f}m)...", flush=True)
    e = promo.new_episode()
    done.append(today()); save_state(s)
    print(f"[promo_tick] Episodio {e['n']} creado.", flush=True)


def plates_tick():
    """Con el tiempo que sobra de la vuelta, construye la biblioteca de fondos fotorrealistas (82+ lugares), poco a poco."""
    import plates
    wanted = []
    for e in ep_list():
        if e.get("status") == "waiting_clips":
            wanted += [(s_ or {}).get("location") for s_ in (e.get("scenes") or [])]
    deadline = min(_T0 + 1500, _time.time() + 900)
    if _time.time() < deadline:
        plates.tick(deadline, wanted)


def main():
    if not os.getenv("GH_ACTIONS"):
        notify.send("Bot de Frutas Novelas encendido.")
    print("[main] Bot de Frutas Novelas iniciado.", flush=True)
    if os.getenv("GH_ACTIONS"):
        # En GitHub: una pasada y salir. Comandos de Telegram primero
        # (el cron externo nos despierta cada pocos min).
        before = _uploaded_ids()
        for step in (handle_commands, core.check_uploads, force_tick, promo_tick, slots_tick, core.check_clips, plates_tick):
            try:
                step()
            except Exception as ex:
                traceback.print_exc()
                notify.send(f"Error en {step.__name__}: {str(ex)[:300]}")
        if FORCE_FLAG.exists():
            new = _uploaded_ids() - before
            if new:
                for e in ep_list():
                    if e["n"] in new:
                        print(f"[force] SUBIDO: https://youtu.be/{e['youtube_id']} | {e.get('title')}", flush=True)
                FORCE_FLAG.unlink()
                print("[force] Bandera data/force_upload consumida.", flush=True)
        return
    while True:
        print(f"[loop] hora={dt.datetime.now().strftime('%H:%M:%S')} hoy={today()}", flush=True)
        for step in (promo_tick, slots_tick, core.check_clips, core.check_uploads, handle_commands):
            print(f"[paso] Iniciando {step.__name__}", flush=True)
            try:
                step()
                print(f"[paso] Finalizado {step.__name__}", flush=True)
            except Exception as ex:
                traceback.print_exc()
                notify.send(f"Error en {step.__name__}: {str(ex)[:300]}")
        print("[loop] Durmiendo 20s...", flush=True)
        time.sleep(20)


if __name__ == "__main__":
    main()
