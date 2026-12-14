"""Guiones del video promocional: 6 versiones (A-F) con el texto EXACTO del usuario, una por dia en rotacion.
cap = texto en pantalla (ortografia del usuario, sin emojis); tts = version fonetica para la voz; em = emojis solo en pantalla.
Los chats del telefono muestran las 6 funciones de la plantilla en orden: menu, precios (imagen), pedido, pago y resumen, ubicacion y horario, atencion humana."""

SUBTITLE = "Así responde tu bot solo, 24/7"
BEAT_LABELS = {"menu": "1 · Saluda y muestra el menú", "prices": "2 · Manda la lista de precios", "order": "3 · Toma el pedido", "pay": "4 · Pago y resumen del pedido",
               "location": "5 · Da ubicación y horario", "handoff": "6 · Pasa con una persona y te avisa"}

NICHE = {
    "D": dict(id="colmado", emoji="🏪", biz="colmado", name="Colmado La Esquina", result_emoji="🧾", result_text="Pedido organizado"),
    "E": dict(id="ropa_tenis", emoji="👟", biz="tienda de ropa y tenis", name="Tienda Moda Fresca", result_emoji="📦", result_text="Datos de envío listos"),
    "F": dict(id="delivery", emoji="🍔", biz="comida y delivery", name="Burger Express", result_emoji="🍳", result_text="Pedido listo para cocina"),
}

SUMMARY_PAY = "¡Listo! 🙌\nPedido: {item}\nDirección: 📍 ubicación\nPago: {pay}"
HANDOFF = [("c", "4"), ("b", "En breve te atiende una persona 🙌")]


def beats_for(key, ex):
    """Mensajes (quien, texto) de cada funcion, adaptados al negocio. Marcadores: @pic:titulo|fila|precio;... y @map:direccion|horario"""
    name = (ex.get("name") or ex["biz"][:1].upper() + ex["biz"][1:])
    if key == "D":
        return dict(
            menu=[("b", "¡Qué lo qué! 👋 Bienvenido a Colmado La Esquina"), ("b", "1 🛒 Ver lo que hay / Precios\n2 🛵 Hacer un pedido pa' delivery\n3 📍 Ubicación y horario\n4 👤 Hablar con una persona")],
            prices=[("c", "1"), ("b", "@pic:🏷️ PRECIOS|Refresco 2L|RD$85;Botellón|RD$60;Huevos|RD$180")],
            order=[("c", "2"), ("b", "¡Duro! Escríbeme qué vas a llevar"), ("c", "2 botellones de agua, 1 cartón de huevos, 1 refresco 2L")],
            pay=[("b", "Anotao' 👍 mándame tu nombre, sector y referencia"), ("c", "📍 Ubicación enviada"), ("b", "¿Pago? 💵 Efectivo / 🏦 Transferencia"),
                 ("b", SUMMARY_PAY.format(item="agua, huevos y refresco", pay="💵 Efectivo"))],
            location=[("c", "3"), ("b", "@map:Calle Duarte #12|Todos los días · 7 am a 11 pm")],
            handoff=HANDOFF, notif=(name, "🔔 Un cliente quiere hablar con una persona"))
    if key == "E":
        return dict(
            menu=[("b", "¡Hola! 👋 Bienvenido a Tienda Moda Fresca"), ("b", "1 👟 Ver modelos y precios\n2 🛍️ Hacer un pedido\n3 📍 Ubicación y horario\n4 👤 Hablar con una persona")],
            prices=[("c", "1"), ("b", "@pic:👟 FOTOS Y PRECIOS|Tenis blancos|$55;Vestido|$25;Gorra|$12")],
            order=[("c", "Quiero los tenis blancos"), ("b", "Genial 👟 ¿Qué talla? 7, 8, 9 o 10"), ("c", "Talla 9")],
            pay=[("b", "Anotado ✅ mándame tu nombre, sector y 📍 ubicación para el envío"), ("c", "📍 Ubicación enviada"), ("b", "¿Pago? 💵 Efectivo / 🏦 Transferencia"),
                 ("b", SUMMARY_PAY.format(item="tenis blancos, talla 9", pay="🏦 Transferencia"))],
            location=[("c", "3"), ("b", "@map:Av. Central #45|Lun a Sáb · 9 am a 8 pm")],
            handoff=HANDOFF, notif=(name, "🔔 Un cliente quiere hablar con una persona"))
    if key == "F":
        return dict(
            menu=[("b", "¡Hola! 👋 Bienvenido a Burger Express"), ("b", "1 🍔 Ver menú y precios\n2 🛵 Hacer un pedido pa' delivery\n3 📍 Ubicación y horario\n4 👤 Hablar con una persona")],
            prices=[("c", "1"), ("b", "@pic:🍔 MENÚ|Burger|$6;Papitas|$3;Malteada|$4")],
            order=[("c", "2"), ("b", "¡Dale! 🍔 Escríbeme qué vas a pedir"), ("c", "1 burger y papitas")],
            pay=[("b", "Anotado ✅ ¿Me compartes tu nombre y tu 📍 ubicación?"), ("c", "📍 Ubicación enviada"), ("b", "¿Pago? 💵 Efectivo / 🏦 Transferencia"),
                 ("b", SUMMARY_PAY.format(item="burger y papitas", pay="💵 Efectivo") + "\nYa pasa a cocina 🍳")],
            location=[("c", "3"), ("b", "@map:Av. Libertad #8|Todos los días · 11 am a 11 pm")],
            handoff=HANDOFF, notif=(name, "🔔 Un cliente quiere hablar con una persona"))
    # A-C: negocio generico del dia (ex del pool)
    ch = ex["chat"]
    ask = "¿Cuánto cuesta?" if key == "B" else "1"
    return dict(
        menu=[("b", f"¡Hola! 👋 Bienvenido a {name}"), ("b", "1 💲 Ver precios\n2 🛒 Hacer un pedido\n3 📍 Ubicación y horario\n4 👤 Hablar con una persona")],
        prices=[("c", ask), ("b", "@pic:💲 PRECIOS|Opción A|$10;Opción B|$15;Opción C|$20")],
        order=[("c", ch[0][1]), ("b", ch[1][1]), ("b", "Anotado 👍 mándame tu nombre, sector y 📍 ubicación")],
        pay=[("c", "📍 Ubicación enviada"), ("b", "¿Pago? 💵 Efectivo / 🏦 Transferencia"), ("b", SUMMARY_PAY.format(item=ex["result_text"].lower(), pay="💵 Efectivo"))],
        location=[("c", "3"), ("b", "@map:Av. Principal #25|Lun a Sáb · 9 am a 7 pm")],
        handoff=HANDOFF, notif=(name, "🔔 Un cliente quiere hablar contigo"))


# vis: emoji | robot | clock | logo | chat (con beats o chat fijo)
VERSIONS = {
 "A": dict(title="¿Pierdes clientes por responder tarde? Mira esto 📲", niche=None, voices=None, segs=[
    dict(cap="¿Tienes tienda o negocio y se te van clientes por responder tarde?", em=["📲"], vis="emoji"),
    dict(cap="Yo te armo un asistente que responde precios, toma pedidos y atiende a tus clientes 24/7,", tts="Yo te armo un asistente que responde precios, toma pedidos y atiende a tus clientes veinticuatro siete,", vis="chat", beats=["menu", "prices", "order", "pay"]),
    dict(cap="incluso mientras duermes o estás ocupado.", em=["🌙"], vis="chat", beats=["location"]),
    dict(cap="Tú solo cobras y entregas.", em=["💰"], vis="chat", beats=["handoff"]),
    dict(cap="Escríbeme 'BOT' y te muestro cómo funciona.", tts="Escríbeme, bot, y te muestro cómo funciona.", em=["💬"], vis="logo"),
 ], copy="¿Tienes tienda o negocio y se te van clientes por responder tarde? 📲\nYo te armo un asistente que responde precios, toma pedidos y atiende a tus clientes 24/7, incluso mientras duermes o estás ocupado.\nTú solo cobras y entregas.\nEscríbeme 'BOT' y te muestro cómo funciona."),
 "B": dict(title="Un empleado que nunca se cansa: tu bot de WhatsApp 🤖", niche=None, voices=None, segs=[
    dict(cap="Imagina tener un empleado que nunca se cansa, nunca se va a almorzar", em=["🤖", "💼"], vis="robot"),
    dict(cap="y responde al instante cuando alguien pregunta '¿Cuánto cuesta?' o '¿Tienen disponible?'.", tts="y responde al instante cuando alguien pregunta: ¿Cuánto cuesta? o: ¿Tienen disponible?", vis="chat", beats=["menu", "prices"]),
    dict(cap="Eso es lo que hago para negocios y tiendas:", em=["🏪"], vis="emoji"),
    dict(cap="les pongo un sistema automático que atiende clientes, organiza información y les ahorra horas de trabajo todos los días.", vis="chat", beats=["order", "pay", "location", "handoff"]),
    dict(cap="Sin enredos y hecho a la medida de tu negocio.", em=["🎯", "✅"], vis="emoji"),
    dict(cap="¿Quieres ver uno en acción?", em=["👀"], vis="logo"),
 ], copy="Imagina tener un empleado que nunca se cansa, nunca se va a almorzar y responde al instante cuando alguien pregunta '¿Cuánto cuesta?' o '¿Tienen disponible?'. 🤖💼\nEso es lo que hago para negocios y tiendas: les pongo un sistema automático que atiende clientes, organiza información y les ahorra horas de trabajo todos los días.\nSin enredos y hecho a la medida de tu negocio.\n¿Quieres ver uno en acción?"),
 "C": dict(title="¿Ventas perdidas por el chat lleno? Piloto automático 👀", niche=None, voices=None, segs=[
    dict(cap="¿Cuántas ventas has perdido hoy por tener el chat lleno o por no poder contestar rápido?", em=["👀"], vis="emoji"),
    dict(cap="Yo le pongo piloto automático a tu negocio:", em=["✈️", "🤖"], vis="robot"),
    dict(cap="un asistente virtual que contesta preguntas, guía al cliente y te deja los pedidos listos.", vis="chat", beats=["menu", "prices", "order", "pay", "location", "handoff"]),
    dict(cap="Menos estrés para ti, más ventas para tu tienda.", em=["😌", "📈"], vis="emoji"),
    dict(cap="Mándame un mensaje y te digo cómo montarlo.", em=["💬"], vis="logo"),
 ], copy="¿Cuántas ventas has perdido hoy por tener el chat lleno o por no poder contestar rápido? 👀\nYo le pongo piloto automático a tu negocio: un asistente virtual que contesta preguntas, guía al cliente y te deja los pedidos listos.\nMenos estrés para ti, más ventas para tu tienda.\nMándame un mensaje y te digo cómo montarlo."),
 "D": dict(title="Asistente de WhatsApp para colmados y supercolmados 🏪", niche="D", voices=["es-DO-EmilioNeural", "es-DO-RamonaNeural"], segs=[
    dict(cap="¿El teléfono del colmado no para de sonar y se te enredan los pedidos cuando hay mucha gente en el mostrador?", em=["📞", "📝"], vis="emoji"),
    dict(cap="Yo te monto un asistente automático por WhatsApp que coge el pedido del cliente, le dice lo que hay, le suma la cuenta", vis="chat", beats=["menu", "prices", "order"]),
    dict(cap="y te lo manda to' organizao' pa' que el delivery nada más tenga que salir a entregar.", tts="y te lo manda todo organizao, pa que el delivery nada más tenga que salir a entregar.", em=["🛵"], vis="chat", beats=["pay", "location", "handoff"]),
    dict(cap="Sin dejar clientes esperando y sin perder ventas en hora pico.", em=["⏱️", "💸"], vis="emoji"),
    dict(cap="Escríbeme 'COLMADO' y te enseño cómo brega.", tts="Escríbeme, colmado, y te enseño cómo brega.", em=["🏪"], vis="logo"),
 ], copy="Colmados y Supercolmados 🏪: ¿El teléfono del colmado no para de sonar y se te enredan los pedidos cuando hay mucha gente en el mostrador? 📞📝\nYo te monto un asistente automático por WhatsApp que coge el pedido del cliente, le dice lo que hay, le suma la cuenta y te lo manda to' organizao' pa' que el delivery nada más tenga que salir a entregar.\nSin dejar clientes esperando y sin perder ventas en hora pico.\nEscríbeme 'COLMADO' y te enseño cómo brega."),
 "E": dict(title="Bot de WhatsApp para tiendas de ropa y tenis 👟👗", niche="E", voices=["es-DO-RamonaNeural", "es-DO-EmilioNeural"], segs=[
    dict(cap="¿Cuántas veces te escriben '¿Precio?' o '¿Tienen talla M?' y cuando vienes a contestar ya compraron en otro lao'?", tts="¿Cuántas veces te escriben: precio? o: ¿Tienen talla eme? y cuando vienes a contestar, ya compraron en otro lao?", vis="chat",
         chat=[("c", "¿Precio?"), ("c", "¿Tienen talla M?"), ("c", "Mejor lo compro en otra tienda")], label="Sin bot: nadie contesta a tiempo"),
    dict(cap="Yo le pongo un asistente automático a tu tienda que responde al segundo, manda fotos,", vis="chat", beats=["menu", "prices"]),
    dict(cap="dice los tamaños disponibles y toma los datos del envío 24/7,", tts="dice los tamaños disponibles y toma los datos del envío veinticuatro siete,", vis="chat", beats=["order", "pay"]),
    dict(cap="aunque tú estés durmiendo o atendiendo en el local.", em=["🌙"], vis="chat", beats=["location", "handoff"]),
    dict(cap="Menos tiempo pegao' del celular y más ventas cerradas.", tts="Menos tiempo pegao del celular y más ventas cerradas.", em=["📱", "✅"], vis="emoji"),
    dict(cap="Tírame un DM y te muestro uno funcionando.", tts="Tírame un de eme y te muestro uno funcionando.", em=["👟", "👗"], vis="logo"),
 ], copy="Tiendas de ropa, tenis y accesorios 👟👗: ¿Cuántas veces te escriben '¿Precio?' o '¿Tienen talla M?' y cuando vienes a contestar ya compraron en otro lao'? 👀🛍️\nYo le pongo un asistente automático a tu tienda que responde al segundo, manda fotos, dice los tamaños disponibles y toma los datos del envío 24/7, aunque tú estés durmiendo o atendiendo en el local.\nMenos tiempo pegao' del celular y más ventas cerradas.\nTírame un DM y te muestro uno funcionando."),
 "F": dict(title="Bot de WhatsApp para delivery y comida 🍔🛵", niche="F", voices=["es-DO-EmilioNeural", "es-DO-RamonaNeural"], segs=[
    dict(cap="Cuando la gente tiene hambre no espera: si tardas en mandar el menú o contestar, piden en otro lao'.", tts="Cuando la gente tiene hambre no espera: si tardas en mandar el menú o contestar, piden en otro lao.", em=["🍔", "⏱️"], vis="emoji"),
    dict(cap="Yo te armo un sistema automático que manda el menú al instante, coge la orden completa, pide la ubicación", vis="chat", beats=["menu", "prices", "order"]),
    dict(cap="y deja el pedido listo pa' cocina sin que tengas que estar respondiendo uno por uno.", tts="y deja el pedido listo pa cocina sin que tengas que estar respondiendo uno por uno.", em=["🍳"], vis="chat", beats=["pay", "location", "handoff"]),
    dict(cap="Más rápido, cero confusión con las órdenes y más delivery saliendo.", em=["🛵", "✅"], vis="emoji"),
    dict(cap="Escríbeme 'DELIVERY' y te hago una prueba.", tts="Escríbeme, delivery, y te hago una prueba.", em=["🍔"], vis="logo"),
 ], copy="Comida y delivery 🍔🛵: Cuando la gente tiene hambre no espera: si tardas en mandar el menú o contestar, piden en otro lao'. 🍔⏱️\nYo te armo un sistema automático que manda el menú al instante, coge la orden completa, pide la ubicación y deja el pedido listo pa' cocina sin que tengas que estar respondiendo uno por uno.\nMás rápido, cero confusión con las órdenes y más delivery saliendo.\nEscríbeme 'DELIVERY' y te hago una prueba."),
}
ORDER = ["A", "B", "C", "D", "E", "F"]
ENDING_TTS = "Escríbeme ya por WhatsApp. Más uno, cinco seis dos, tres dos siete, tres tres uno tres."


def beat_len(msgs):
    """Segundos que dura un 'corte' del chat: tiempo para leer cada globo (rapido pero legible)."""
    big = any(("\n" in t) or t.startswith("@") for _, t in msgs)
    return round(1.3 + 0.45 * len(msgs) + (0.3 if big else 0), 2)
