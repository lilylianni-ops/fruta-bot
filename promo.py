"""Sexto video diario: promocion de bots de WhatsApp para negocios. Mismo canal, aparte de las 5 series.
Gancho fijo, ejemplo concreto distinto cada dia (pool + Gemini opcional), diseño/colores/voz que rotan, QR de WhatsApp al final."""
import json, random, re, datetime as dt, time
from pathlib import Path
from store import *

PHONE = "+1 (562) 327-3313"
PHONE_SPOKEN = "más uno, cinco seis dos, tres dos siete, tres tres uno tres"
WA_LINK = "https://wa.me/15623273313"
HOOK = "Imagínate tener un empleado trabajando las 24 horas por ti. Hoy tienes la solución."
CORE = "Creo todo tipo de bots para negocios y tiendas, en automático."
TAGLINE = "Un bot que trabaja por ti, en automático."
HIST = DATA / "promo_history.json"
ASSETS = ROOT / "assets"

PALETTES = [
    dict(name="cobalto", bg1="#0a1a5c", bg2="#1f5fe0", accent="#3df5c0", accent2="#ffe14d"),
    dict(name="violeta", bg1="#1c0a4a", bg2="#8a2be2", accent="#ff5fd2", accent2="#7dfcff"),
    dict(name="esmeralda", bg1="#03352b", bg2="#12a37a", accent="#ffd23d", accent2="#b6ffd9"),
    dict(name="atardecer", bg1="#3b0a3f", bg2="#ff5e62", accent="#ffd166", accent2="#9bf6ff"),
    dict(name="oceano", bg1="#012a4a", bg2="#0a9396", accent="#ffb703", accent2="#caf0f8"),
    dict(name="rubi", bg1="#3d0a1a", bg2="#d62246", accent="#ffe66d", accent2="#7ae7ff"),
    dict(name="medianoche", bg1="#0b1026", bg2="#2a3a8f", accent="#00f5a0", accent2="#f9ff6b"),
    dict(name="naranja", bg1="#4a1a00", bg2="#ff7b00", accent="#00e5ff", accent2="#fff3b0"),
    dict(name="menta", bg1="#06494d", bg2="#2fd1b0", accent="#ff4d8d", accent2="#fff48a"),
    dict(name="lava", bg1="#1a0b2e", bg2="#b5179e", accent="#4cc9f0", accent2="#ffd60a"),
]
BGS = ["grid", "rays", "bokeh"]
VOICES = ["es-MX-JorgeNeural", "es-ES-AlvaroNeural", "es-CO-GonzaloNeural", "es-AR-TomasNeural", "es-US-AlonsoNeural", "es-MX-DaliaNeural", "es-ES-ElviraNeural", "es-CO-SalomeNeural"]
MUSIC = ["funk", "disco", "chip", "marimba", "march"]
TITLES = ["Bot de WhatsApp para {b}: atiende solo 24/7 🤖", "Tu {b} vendiendo 24 horas con un bot 🤖", "Así atiende un bot a tu {b} en automático 📲",
          "Un bot trabajando por tu {b} mientras duermes 🤖", "Bot automático para {b}: más clientes sin esfuerzo 🚀", "Crea tu bot de WhatsApp para {b} 📲"]

# id, emoji, negocio, situacion, c1, b1, c2, b2, que hace el bot, emoji resultado, texto resultado, beneficio
EX = [
 ("pizza", "🍕", "pizzería", "una pizzería recibe pedidos a las dos de la madrugada.", "Hola, quiero una pizza grande", "¡Claro! 🍕 ¿Pepperoni, queso o mixta?", "Pepperoni, por favor", "Listo ✅ Total $14. Llega en 30 min", "El bot muestra el menú, toma el pedido y confirma el precio.", "🍕", "Pedido #124 confirmado", "Tú duermes y el negocio sigue vendiendo."),
 ("barberia", "💈", "barbería", "una barbería llena de citas sin que el barbero conteste el teléfono.", "¿Tienen cita para hoy?", "Hola 💈 Hay 4:00 pm y 6:30 pm", "A las 6:30 pm", "¡Agendado! Te aviso una hora antes ✅", "El bot revisa la agenda, reserva la hora y manda el recordatorio.", "📅", "Cita agendada 6:30 pm", "Cero citas perdidas y cero llamadas."),
 ("ropa", "👗", "tienda de ropa", "una tienda de ropa responde tallas y precios a cualquier hora.", "¿Tienen este vestido en talla M?", "¡Sí! 👗 Talla M disponible: $25", "¿Hacen envíos?", "Claro 🚚 Envío gratis en compras de $40", "El bot revisa el inventario y contesta tallas, colores y precios.", "🛍️", "Venta confirmada $25", "Tus clientes reciben respuesta en segundos."),
 ("flores", "💐", "floristería", "una floristería recibe encargos para San Valentín.", "Quiero un ramo de rosas", "¡Hermoso! 💐 ¿12 o 24 rosas?", "12 rosas, entrega mañana", "Listo ✅ Ramo $30. ¿A qué dirección?", "El bot toma el encargo, la fecha y la dirección de entrega.", "💐", "Ramo reservado", "Ninguna fecha especial se te escapa."),
 ("dentista", "🦷", "clínica dental", "un dentista agenda limpiezas sin interrumpir la consulta.", "Necesito una limpieza dental", "¡Con gusto! 🦷 ¿Mañana 10:00 o 11:30?", "Mañana a las 10:00", "Confirmado ✅ Te recordaré mañana", "El bot agenda, confirma y recuerda cada cita.", "📅", "Cita confirmada 10:00", "Menos plantones y la agenda siempre llena."),
 ("restaurante", "🍽️", "restaurante", "un restaurante recibe reservas mientras la cocina trabaja.", "Mesa para 4 el sábado", "¡Claro! 🍽️ ¿A las 7:00 u 8:30 pm?", "A las 8:30 pm", "Reservado ✅ Mesa para 4, sábado 8:30", "El bot revisa mesas libres y confirma la reserva.", "🍽️", "Mesa para 4 reservada", "El mesero atiende y el bot reserva."),
 ("taller", "🔧", "taller mecánico", "un taller mecánico cotiza cambios de aceite desde el celular.", "¿Cuánto cuesta cambiar el aceite?", "🔧 Aceite sintético: $45 todo incluido", "¿Pueden hoy?", "Sí ✅ Te esperamos a las 3:00 pm", "El bot da la cotización y agenda la hora del servicio.", "🔧", "Servicio agendado 3 pm", "Cotizas al instante sin soltar la herramienta."),
 ("gym", "🏋️", "gimnasio", "un gimnasio explica membresías y cierra inscripciones.", "¿Cuánto cuesta la membresía?", "💪 Mensual $30 · Trimestral $75", "Quiero la trimestral", "¡Genial! Te mando el link de pago ✅", "El bot explica los planes y envía el link de pago.", "🏋️", "Nuevo miembro inscrito", "Cada mensaje es un socio más."),
 ("salon", "💅", "salón de belleza", "un salón de belleza agenda uñas y peinados sin parar.", "Quiero hacerme las uñas", "💅 ¿Acrílicas o en gel?", "En gel, el viernes", "Agendado ✅ Viernes 2:00 pm", "El bot muestra servicios, precios y reserva la hora.", "💅", "Viernes 2:00 pm agendado", "Tú te enfocas en el trabajo bonito."),
 ("panaderia", "🥖", "panadería", "una panadería recibe pedidos para el día siguiente.", "Quiero 2 docenas de pan", "🥖 ¿Pan de agua o pan dulce?", "Pan de agua, para las 7 am", "Anotado ✅ Mañana 7:00 am, $12", "El bot anota la cantidad, la hora y el total.", "🥖", "Pedido para las 7 am", "Amaneces con los pedidos ya organizados."),
 ("celulares", "📱", "tienda de celulares", "una tienda de celulares responde precios y catálogo.", "¿Qué celulares tienen hoy?", "📱 Tenemos 3 modelos desde $149", "Me interesa el de $199", "Disponible ✅ ¿Lo apartamos?", "El bot envía el catálogo con fotos y aparta el equipo.", "📱", "Equipo apartado", "Vende mientras tú atiendes el mostrador."),
 ("ferreteria", "🔩", "ferretería", "una ferretería consulta inventario sin mirar los estantes.", "¿Tienen cemento y varilla?", "🔩 Cemento: 40 sacos · Varilla: sí", "Quiero 10 sacos", "Apartados ✅ Total $85, pasa por ellos", "El bot revisa el inventario y aparta los productos.", "📦", "10 sacos apartados", "Sin llamadas ni preguntas repetidas."),
 ("veterinaria", "🐶", "veterinaria", "una veterinaria agenda vacunas y recuerda las fechas.", "Mi perro necesita vacunas", "🐶 ¿Mañana a las 9 o a las 11?", "A las 9, por favor", "Listo ✅ Te recuerdo la cita mañana", "El bot agenda la vacuna y avisa antes de la cita.", "💉", "Vacuna agendada", "Las mascotas felices y tú tranquilo."),
 ("idiomas", "🎓", "academia de idiomas", "una academia de inglés recibe inscripciones sin personal extra.", "Quiero clases de inglés", "🎓 ¿Mañana, tarde o noche?", "En la noche", "Inscrito ✅ Empiezas el lunes 7 pm", "El bot explica los horarios y registra al alumno.", "🎓", "Alumno inscrito", "Más alumnos sin contratar a nadie."),
 ("inmobiliaria", "🏠", "inmobiliaria", "una inmobiliaria muestra casas y agenda visitas.", "Busco casa de 3 cuartos", "🏠 Tengo 3 casas desde $950/mes", "Quiero ver la segunda", "Visita agendada ✅ Sábado 11:00 am", "El bot filtra por presupuesto y agenda las visitas.", "🔑", "Visita agendada", "Solo hablas con clientes que sí van."),
 ("viajes", "✈️", "agencia de viajes", "una agencia de viajes cotiza paquetes en segundos.", "¿Cuánto cuesta ir a Cancún?", "✈️ 5 días todo incluido: $799", "Somos 2 personas", "Total $1,598 ✅ ¿Reservamos?", "El bot calcula el paquete según las personas y fechas.", "🌴", "Paquete cotizado", "Cotizaciones listas antes del café."),
 ("joyeria", "💍", "joyería", "una joyería envía catálogo y precios sin perder ventas.", "¿Tienen anillos de plata?", "💍 Sí, desde $35. Te envío fotos", "El de la foto 2", "Apartado ✅ Pasa a recogerlo hoy", "El bot manda fotos, precios y aparta la pieza.", "💍", "Anillo apartado", "Cada consulta termina en venta."),
 ("zapatos", "👟", "tienda de zapatos", "una tienda de zapatos confirma tallas al instante.", "¿Tienen tenis talla 9?", "👟 Sí, 3 modelos en talla 9", "Quiero los blancos", "Apartados ✅ $55, los esperamos", "El bot revisa tallas por modelo y los aparta.", "👟", "Tenis apartados", "Respuesta inmediata, venta segura."),
 ("heladeria", "🍦", "heladería", "una heladería recibe pedidos para fiestas.", "Quiero 3 litros de helado", "🍦 ¿Vainilla, fresa o chocolate?", "Fresa y chocolate", "Anotado ✅ 3 litros: $21", "El bot toma sabores, cantidades y total.", "🍦", "Pedido de 3 litros", "Las fiestas llegan solas a tu negocio."),
 ("cafeteria", "☕", "cafetería", "una cafetería recibe pedidos para recoger antes de llegar.", "Un latte grande para llevar", "☕ ¡Va! ¿Con leche normal o avena?", "Con avena, paso en 10 min", "Listo ✅ $4.50, estará caliente", "El bot toma el pedido y avisa cuando está listo.", "☕", "Latte listo en 10 min", "Cero filas y clientes felices."),
 ("lavanderia", "🧺", "lavandería", "una lavandería agenda recogidas a domicilio.", "¿Pueden recoger mi ropa?", "🧺 Claro, ¿a qué hora pasamos?", "Mañana a las 5 pm", "Agendado ✅ Pasamos mañana 5:00 pm", "El bot agenda la recogida y manda el recordatorio.", "🧺", "Recogida agendada", "Cada ruta organizada por el bot."),
 ("foto", "📷", "fotógrafo", "un fotógrafo cobra reservas de sesiones sin contestar a mano.", "¿Cuánto cuesta una sesión?", "📷 Sesión de 1 hora: $80", "Quiero el domingo", "Reservado ✅ Domingo 10 am. Anticipo $20", "El bot da el precio, reserva la fecha y pide el anticipo.", "📷", "Sesión reservada", "Tu agenda llena mientras tomas fotos."),
 ("taxi", "🚕", "servicio de transporte", "un servicio de transporte recibe viajes a cualquier hora.", "Necesito un taxi al aeropuerto", "🚕 ¿Desde qué dirección sales?", "Calle 5 #120, a las 6 am", "Confirmado ✅ Te recoge Luis a las 6:00", "El bot toma la dirección, la hora y asigna el viaje.", "🚕", "Viaje asignado 6:00 am", "Ningún viaje se pierde de madrugada."),
 ("online", "📦", "tienda en línea", "una tienda en línea contesta dónde está cada pedido.", "¿Dónde está mi pedido?", "📦 Tu pedido #5821 ya va en camino", "¿Cuándo llega?", "Mañana entre 10 am y 2 pm ✅", "El bot consulta el envío y avisa el estado del pedido.", "📦", "Pedido en camino", "Menos preguntas repetidas para ti."),
 ("hotel", "🏨", "hotel pequeño", "un hotel pequeño responde disponibilidad y precios.", "¿Hay cuarto para 2 noches?", "🏨 Sí, doble: $60 por noche", "Reservo el viernes", "Reservado ✅ Total $120, 2 noches", "El bot revisa fechas libres y reserva la habitación.", "🛏️", "Habitación reservada", "Reservas mientras recepción descansa."),
 ("spa", "🧖", "spa", "un spa vende paquetes de masajes por WhatsApp.", "¿Tienen masajes relajantes?", "🧖 Sí: 60 min por $50", "Quiero uno el sábado", "Agendado ✅ Sábado 4:00 pm", "El bot muestra paquetes y reserva el horario.", "🧖", "Masaje reservado", "Relajas a tus clientes y a ti."),
 ("libros", "📚", "librería", "una librería avisa si tiene el libro que buscan.", "¿Tienen 'El Principito'?", "📚 Sí, quedan 3 a $12", "Aparta uno", "Apartado ✅ Hasta las 7 pm", "El bot consulta el stock y aparta el libro.", "📚", "Libro apartado", "Clientes que llegan con la compra lista."),
 ("jugueteria", "🧸", "juguetería", "una juguetería manda el catálogo en Navidad.", "Busco regalo para niña de 5 años", "🧸 Te sugiero 3 opciones desde $15", "Me gusta la segunda", "Perfecto ✅ Envuelta para regalo", "El bot recomienda por edad y presupuesto.", "🎁", "Regalo listo", "Vendes más en tu temporada alta."),
 ("carniceria", "🥩", "carnicería", "una carnicería recibe pedidos de fin de semana.", "Quiero 5 libras de costilla", "🥩 ¡Listo! ¿A qué hora pasas?", "El sábado a las 10", "Anotado ✅ 5 lb: $30, sábado 10 am", "El bot anota el corte, el peso y la hora de entrega.", "🥩", "Pedido para el sábado", "Sin papelitos ni olvidos."),
 ("mascotas", "🐾", "tienda de mascotas", "una tienda de mascotas manda promociones y toma pedidos.", "¿Tienen alimento para gatos?", "🐾 Sí, bolsa de 8 kg: $32", "Quiero 2 bolsas", "Listo ✅ Total $64, entrega hoy", "El bot ofrece promos y toma el pedido con entrega.", "🐱", "2 bolsas apartadas", "Tus clientes recompran sin esfuerzo."),
 ("baile", "💃", "academia de baile", "una academia de baile inscribe alumnos nuevos.", "¿Tienen clases de salsa?", "💃 Sí: lunes y miércoles 7 pm", "Quiero inscribirme", "Inscrita ✅ Primera clase gratis", "El bot explica horarios y registra la inscripción.", "💃", "Alumna inscrita", "Aula llena sin perseguir a nadie."),
 ("unas", "✨", "estudio de uñas", "un estudio de uñas confirma citas y manda recordatorios.", "¿Tienen espacio el jueves?", "✨ Jueves 12:00 o 4:00 pm", "A las 4:00 pm", "Agendado ✅ Te recuerdo ese día", "El bot ofrece horarios libres y recuerda la cita.", "✨", "Jueves 4:00 pm agendado", "Menos cancelaciones de última hora."),
 ("eventos", "🎉", "salón de fiestas", "un salón de fiestas cotiza eventos sin llamadas.", "¿Cuánto cuesta para 50 personas?", "🎉 Para 50 personas: $450", "¿Está libre el 20?", "Sí ✅ Aparta con $100 de anticipo", "El bot cotiza por personas, revisa fechas y aparta.", "🎉", "Fecha apartada", "Cada fecha del calendario cuenta."),
 ("optica", "👓", "óptica", "una óptica explica precios de lentes y agenda examen.", "¿Cuánto cuestan los lentes?", "👓 Desde $59 con examen gratis", "Agenda el examen", "Listo ✅ Martes 5:00 pm", "El bot da precios y agenda el examen de la vista.", "👓", "Examen agendado", "Más gente entrando a tu tienda."),
 ("tacos", "🌮", "taquería", "una taquería recibe pedidos para la noche.", "Quiero 10 tacos al pastor", "🌮 ¿Con todo o sin cebolla?", "Con todo, para llevar", "Anotado ✅ 10 tacos: $15", "El bot toma el pedido, los extras y el total.", "🌮", "10 tacos en preparación", "El fin de semana no se te junta el chat."),
]


def _ex_dict(t):
    k = ("id", "emoji", "biz", "sit", "c1", "b1", "c2", "b2", "does", "result_emoji", "result_text", "benefit")
    d = dict(zip(k, t))
    d["chat"] = [["c", d.pop("c1")], ["b", d.pop("b1")], ["c", d.pop("c2")], ["b", d.pop("b2")]]
    return d


def _valid_ex(d):
    try:
        ch = d["chat"]
        ok = len(ch) == 4 and all(w in ("c", "b") and 2 < len(t) <= 48 for w, t in ch) and [w for w, _ in ch] == ["c", "b", "c", "b"]
        ok = ok and all(isinstance(d.get(k), str) and 2 < len(d[k]) <= 90 for k in ("biz", "sit", "does", "result_text", "benefit"))
        ok = ok and d.get("emoji") and d.get("result_emoji") and len(d["emoji"]) <= 8 and len(d["result_emoji"]) <= 8
        return bool(ok)
    except Exception:
        return False


def _gemini_example(avoid):
    import story
    p = ("Inventa UN ejemplo para un video corto en español sobre un bot de WhatsApp para negocios. Debe ser un negocio/tienda concreto y sencillo, "
         "pensado para principiantes, distinto de estos: " + ", ".join(avoid[-40:]) + ". Devuelve SOLO JSON con: "
         '{"id":"slug","emoji":"1 emoji del negocio","biz":"negocio en minúsculas (ej. panadería)","sit":"situación en una frase corta que empiece con un/una (ej. una panadería recibe pedidos para mañana.)",'
         '"chat":[["c","mensaje del cliente ≤40 car."],["b","respuesta del bot ≤44 car. con un emoji"],["c","segundo mensaje del cliente ≤40"],["b","confirmación del bot ≤44"]],'
         '"does":"qué hace el bot en una frase ≤90 car.","result_emoji":"1 emoji","result_text":"resultado ≤28 car. (ej. Pedido #124 confirmado)","benefit":"beneficio para el dueño en una frase ≤80 car."}')
    d = story._json(story._gen(p, as_json=True))
    d["id"] = re.sub(r"[^a-z0-9_]", "", str(d.get("id", "x")).lower())[:20] or "gem"
    for k in ("sit", "does", "benefit"):
        d[k] = str(d.get(k, "")).strip()
    d["biz"] = str(d.get("biz", "")).strip().lower()
    if not _valid_ex(d) or len(d["result_text"]) > 30:
        raise ValueError("ejemplo de Gemini no valido")
    return d


def history():
    h = jload(HIST, {})
    h.setdefault("used", [])
    return h


def pick_example(h, rnd, use_gemini):
    used = [u.get("id") for u in h["used"]]
    avoid = [u.get("biz", "") for u in h["used"]] + [_ex_dict(t)["biz"] for t in EX]
    if use_gemini and rnd.random() < 0.5:
        try:
            d = _gemini_example(avoid)
            if d["id"] not in used and d["biz"] not in [u.get("biz") for u in h["used"]]:
                d["src"] = "gemini"
                return d
        except Exception as ex:
            print("[promo] Gemini no disponible, uso el pool local:", str(ex)[:100], flush=True)
    pool = [_ex_dict(t) for t in EX]
    fresh = [d for d in pool if d["id"] not in used]
    if not fresh:                                   # pool agotado: reutiliza el que lleva mas tiempo sin salir
        order = {u: i for i, u in enumerate(used)}
        fresh = sorted(pool, key=lambda d: order.get(d["id"], -1))[:8]
    d = rnd.choice(fresh)
    d["src"] = "pool"
    return d


def pick_design(h, rnd):
    recent = [u.get("pal") for u in h["used"][-4:]]
    pal = rnd.choice([p for p in PALETTES if p["name"] not in recent] or PALETTES)
    lastbg = h["used"][-1].get("bg") if h["used"] else None
    bg = rnd.choice([b for b in BGS if b != lastbg] or BGS)
    lastv = [u.get("voice") for u in h["used"][-3:]]
    voice = rnd.choice([v for v in VOICES if v not in lastv] or VOICES)
    return pal, bg, voice


def make_description(e):
    p = e["promo"]
    return (f"{p['copy']}\n\n📲 Escríbeme por WhatsApp: {PHONE}\n👉 {WA_LINK}\n\n"
            "#bots #chatbot #whatsappbusiness #automatizacion #negocios #emprendedores #shorts")


def make_tags(e):
    ex = e["promo"]["ex"]
    return ["bots para negocios", "bot de whatsapp", "chatbot", "automatización", "whatsapp business", "bot para tienda", f"bot para {ex['biz']}",
            "asistente automático", "emprendedores", "negocios", "atención al cliente automática", "shorts"]


# ---------------- QR de WhatsApp
def decode_qr(img):
    """Texto del QR (OpenCV) o ''. Prueba tambien a escala 2x y en gris."""
    import cv2
    det = cv2.QRCodeDetector()
    for im in (img, cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)):
        try:
            t, _, _ = det.detectAndDecode(im)
            if t:
                return t
        except Exception:
            pass
    try:
        from pyzbar import pyzbar
        r = pyzbar.decode(img)
        if r:
            return r[0].data.decode()
    except Exception:
        pass
    return ""


def qr_png():
    """assets/whatsapp_qr.png: recorte del QR real del usuario (assets/whatsapp_qr_user.*) si decodifica al numero correcto; si no, QR generado."""
    import cv2, numpy as np
    ASSETS.mkdir(exist_ok=True)
    out = ASSETS / "whatsapp_qr.png"
    users = sorted(ASSETS.glob("whatsapp_qr_user.*"))
    src_mark = ASSETS / "whatsapp_qr.src"
    want = users[0].name + str(users[0].stat().st_size) if users else "generated"
    if out.exists() and src_mark.exists() and src_mark.read_text() == want:
        return out
    done = False
    if users:
        try:
            im = cv2.imread(str(users[0]))
            det = cv2.QRCodeDetector()
            txt, pts, _ = det.detectAndDecode(im)
            if pts is None:
                _, pts = det.detect(im)
            if pts is not None:
                p = pts.reshape(-1, 2)
                x0, y0, x1, y1 = p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()
                m = int((x1 - x0) * 0.12)
                crop = im[max(0, int(y0) - m):int(y1) + m, max(0, int(x0) - m):int(x1) + m]
                crop = cv2.resize(crop, (720, 720), interpolation=cv2.INTER_CUBIC)
                t2 = decode_qr(crop)
                print(f"[promo] QR del usuario: decodifica a {t2!r}", flush=True)
                if "15623273313" in t2.replace("+", "").replace(" ", ""):
                    cv2.imwrite(str(out), crop); done = True
                else:
                    print("[promo] el QR del usuario no apunta al numero esperado: uso el QR generado", flush=True)
        except Exception as ex:
            print("[promo] no pude recortar el QR del usuario:", str(ex)[:100], flush=True)
    if not done:
        q = cv2.QRCodeEncoder.create().encode(WA_LINK)
        q = cv2.resize(q, None, fx=16, fy=16, interpolation=cv2.INTER_NEAREST)
        q = cv2.copyMakeBorder(q, 64, 64, 64, 64, cv2.BORDER_CONSTANT, value=255)
        cv2.imwrite(str(out), q)
    src_mark.write_text(want if done else "generated")
    return out


# ---------------- episodio
def next_version(h):
    import promo_copy as PC
    last = h.get("last_ver")
    return PC.ORDER[(PC.ORDER.index(last) + 1) % len(PC.ORDER)] if last in PC.ORDER else PC.ORDER[len(h["used"]) % len(PC.ORDER)]


def new_episode(ver=None):
    import copy as _copy
    import promo_copy as PC
    c = cfg(); pc = c.get("promo") or {}
    h = history()
    day = today()
    rnd = random.Random(f"promo-{day}-{len(h['used'])}-{time.time_ns()}")
    ver = ver or next_version(h)
    V = PC.VERSIONS[ver]
    if V["niche"]:
        ex = {**PC.NICHE[V["niche"]], "chat": [], "src": "niche"}
    else:
        ex = pick_example(h, rnd, bool(pc.get("gemini", True)))
    pal, bg, voice = pick_design(h, rnd)
    if V["voices"]:
        voice = V["voices"][len(h["used"]) % len(V["voices"])]
    bd = PC.beats_for(ver, ex)
    n = len(ep_list()) + 1
    seed = rnd.randint(1, 10**6)
    segs, narration, tts, seg_min = [], [], [], []
    for sg in V["segs"]:
        s = _copy.deepcopy(sg)
        cap = s["cap"]
        s["tts"] = s.get("tts") or cap.replace("'", "")
        if s["vis"] == "chat":
            if s.get("beats"):
                s["bd"] = [{"label": PC.BEAT_LABELS[b], "msgs": bd[b], "notif": bd["notif"] if b == "handoff" else None} for b in s["beats"]]
            else:
                s["bd"] = [{"label": s.get("label", ""), "msgs": s["chat"], "notif": None}]
            seg_min.append(round(sum(PC.beat_len(b["msgs"]) for b in s["bd"]), 2))
        else:
            seg_min.append(0)
        segs.append(s); narration.append(cap); tts.append(s["tts"])
    segs.append({"cap": "", "tts": PC.ENDING_TTS, "vis": "cta"}); narration.append("Escríbeme ya por WhatsApp. " + PHONE); tts.append(PC.ENDING_TTS); seg_min.append(0)
    e = {
        "n": n, "series": "promo", "title": V["title"][:70], "hook": "", "narration": narration, "tts": tts, "beats": ["action"] * len(narration),
        "combo": {"series": "promo", "music": rnd.choice(MUSIC), "seed": seed}, "seed": seed, "voice": voice, "voice_rate": "+25%", "tts_rate": "+25%",
        "seg_pad": 0.1, "min_scene": 1.4, "seg_min": seg_min, "min_last": 7.5, "no_captions": True,
        "renderer": "cutout", "cap_y": 1600, "caption_plain": True, "cta_text": "", "keywords": [[] for _ in narration], "callouts": ["" for _ in narration],
        "made_for_kids": False, "tags": [], "summary": f"Promo {ver}: {ex['biz']}",
        "promo": {"ver": ver, "copy": V["copy"], "ex": ex, "pal": pal, "bg": bg, "flip": rnd.choice([-1, 1]), "seed": seed, "segs": segs},
        "status": "waiting_clips", "created": dt.datetime.now().isoformat(timespec="seconds"),
    }
    e["description"] = make_description(e)
    e["tags"] = make_tags(e)
    ep_save(e)
    (ep_dir(n) / "clips").mkdir(exist_ok=True)
    h["used"].append({"day": day, "id": ex["id"], "biz": ex["biz"], "ver": ver, "pal": pal["name"], "bg": bg, "voice": voice, "n": n})
    h["used"] = h["used"][-120:]
    h["last_ver"] = ver
    jsave(HIST, h)
    print(f"[promo] episodio {n}: version {ver} | {e['title']} | ejemplo={ex['id']} ({ex['src']}) paleta={pal['name']} fondo={bg} voz={voice}", flush=True)
    return e


def render_clips(n, e, d, clips_dir, have):
    """Renderiza las escenas con duracion = voz real (TTS en cache). Misma formula de duracion que video.render_episode."""
    import video, promo_render
    c = cfg()
    need = len(e["narration"])
    XF = video.XF
    Ls, words = [], []
    for i in range(need):
        vo, ra, pi, _ = video.line_voice(e, i, c, "action")
        mp3 = d / f"a{i + 1}.mp3"
        words.append(video.tts_cached((e.get("tts") or e["narration"])[i], vo, ra, pi, mp3))
        L = max(video._dur(mp3) + float(e.get("seg_pad", 0.28)), float(e.get("min_scene", 1.8)), float((e.get("seg_min") or [0] * need)[i]))
        if i == need - 1:
            L = max(L, float(e.get("min_last", 0)))
        Ls.append(L)
    qr = qr_png()
    made = 0
    for i in range(have, need):
        t0 = time.time()
        promo_render.render_scene(e, i, words[i], Ls[i], sum(Ls[:i]), clips_dir / f"clip{i + 1}.mp4", qr, aoff=0.0 if i == 0 else XF / 2)
        made += 1
        print(f"clip {i + 1}/{need} listo (promo {e['promo']['segs'][i]['vis']}, {Ls[i]:.1f}s, {time.time() - t0:.0f}s)", flush=True)
    print(f"[promo] duracion total ~{sum(Ls):.1f}s", flush=True)
    return made
