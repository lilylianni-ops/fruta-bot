import re, time
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from store import ROOT, cfg

# Con este scope solo se puede subir. Para miniaturas (thumbnails.set), listas o comentarios hay que
# re-autorizar con "https://www.googleapis.com/auth/youtube" y regenerar el secret TOKEN_JSON.
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

BASE_TAGS = ["shorts", "novela de frutas", "frutas novelas", "chisme", "colmado", "humor dominicano",
             "animación", "comedia", "novela corta", "republica dominicana"]


class QuotaExceeded(RuntimeError):
    pass


def service():
    tok, creds = ROOT / "token.json", None
    if tok.exists():
        creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file(str(ROOT / "client_secret.json"), SCOPES).run_local_server(port=0)
        tok.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def make_title(e):
    """Titulo <=70 chars, sin '#'. El #Shorts va en la descripcion, no ocupa espacio del titulo."""
    t = re.sub(r"\s+", " ", (e.get("title") or "").replace("#", "")).strip()
    return t[:70].rstrip()


def make_description(e):
    c = cfg()
    parts = []
    hook = (e.get("hook") or "").strip()
    desc = (e.get("description") or "").strip()
    if hook:
        parts.append(hook)
    if desc:
        parts.append(desc)
    if e.get("fact"):
        parts.append("La historia es inventada, pero el dato es real: " + str(e["fact"]).strip())
    if e.get("question"):
        parts.append(f"💬 {e['question']} ¡Cuéntamelo en los comentarios!")
    parts.append(f"🍉 Capítulo {e.get('n', '')} de {c.get('channel_name', 'Frutas Novelas')}: la novela de frutas más chismosa del colmado dominicano. "
                 "Suscríbete y activa la campanita 🔔 para ver el próximo capítulo.")
    parts.append("Contenido creado con ayuda de IA.")
    parts.append("#Shorts #FrutasNovelas #NovelaDeFrutas")
    return "\n\n".join(parts)[:4900]


def make_tags(e):
    tags, seen, total = [], set(), 0
    for t in list(e.get("tags", [])) + list(cfg().get("base_tags", BASE_TAGS)):
        t = str(t).strip().lstrip("#")
        if not t or t.lower() in seen:
            continue
        if total + len(t) + 1 > 450:  # limite de YouTube: 500 caracteres en total
            break
        seen.add(t.lower())
        tags.append(t)
        total += len(t) + 1
    return tags


def _is_quota(ex):
    return isinstance(ex, HttpError) and ("quotaExceeded" in str(ex) or "uploadLimitExceeded" in str(ex))


def upload(path, e, privacy):
    body = {
        "snippet": {"title": make_title(e), "description": make_description(e), "tags": make_tags(e),
                    "categoryId": "24", "defaultLanguage": "es", "defaultAudioLanguage": "es"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    yt = service()
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4"))
    resp, tries = None, 0
    while resp is None:
        try:
            _, resp = req.next_chunk()
        except HttpError as ex:
            if _is_quota(ex):
                raise QuotaExceeded(str(ex)[:200])
            if ex.resp.status in (500, 502, 503, 504) and tries < 5:
                tries += 1
                time.sleep(2 ** tries)
                continue
            raise
    return resp["id"]


def set_thumbnail(video_id, jpg):
    """Opcional: requiere el scope 'youtube' (ver arriba). Si falla no pasa nada."""
    yt = service()
    yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(jpg), mimetype="image/jpeg")).execute()
