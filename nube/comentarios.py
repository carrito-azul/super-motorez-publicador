"""Vigilante de comentarios de Instagram de Super Motorez, en la nube (cada ~7,5 min, comentarios.yml).
Contesta los sencillos con respuestas de su tono; lo demas (preguntas, datos, correcciones, criticas, negocios) se deja
sin contestar para el creador. Pedido el 27 dic 2026, copiando el vigilante de Caminos Divinos.

- Sin respuestas genericas ni repetidas: cada categoria tiene decenas de frases (muchas se arman combinando una
  apertura y un cierre) y nunca se elige una que la cuenta ya haya usado en los ultimos comentarios.
- Lo gracioso se contesta con humor; los comentarios de solo emoji se contestan con el mismo emoji.
- No guarda estado: un comentario esta atendido si ya tiene respuesta de la cuenta.
- Solo comentarios principales: nunca contesta dentro de un hilo (evita el "gracias" / "de nada" sin fin).
- El repositorio es PUBLICO: nunca se imprime quien escribio ni que dijo, solo cuentas.
- SOLO_PRUEBA=1: no publica nada.
"""
import json, os, random, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

YO = "super_motorez"
DIAS = 7             # no se contestan comentarios mas viejos
MAX_POR_VUELTA = 15  # tope por vuelta, para no parecer spam (el fan numero 1 no cuenta)
PRUEBA = os.environ.get("SOLO_PRUEBA") == "1"
AQUI = os.path.dirname(os.path.abspath(__file__))
SEGUIDORES = [0]  # se rellena en main con los seguidores reales
VIP = {"tomcra223"}  # fan numero 1: casi siempre comenta "pole", "videaso", "p2", "ya somos 800"...

# Para el creador: negocio, insultos, temas delicados, datos y quejas del video
NO_AUTO = re.compile(r"precio|cu[aá]nto|cobra|vend[eoi]|compra|colabora|promo|publicidad|negocio|contrat|link|enlace|whatsapp|"
                     r"mentira|fals[oa]|fake|error|equivocad|incorrect|corrig|copiad|rob[oa]ste|robas|plagio|"
                     r"basura|asco|\bodio|idiota|est[uú]pid|mierda|puto|pendej|malo\b|aburrid|p[eé]simo|horrible|fraude|"
                     r"muri[oó]|muerte|falleci|accidente|hospital|suicid|violaci|abus|amenaz|"
                     r"\bia\b|inteligencia artificial|robot|voz (de )?(ia|rob)|sonido|audio|no se escucha|no se entiende|"
                     r"llor[oó]n|sobrevalor|tramp|mediocre|in[uú]til|fracas|vendid|payas", re.I)
# Correcciones y reparos: para el creador, salvo que sea un elogio o un "presente" de los de siempre
REPARO = re.compile(r"\bno (es|era|fue|son|eran|hay|tiene|tienen|sabes|dices)\b|en realidad|realmente|en verdad|pero\b|aunque|"
                    r"sin embargo|ojo\b|nunca|jam[aá]s", re.I)
LETRAS = re.compile(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]")
RISA = re.compile(r"(ja){2,}|jsj|ajj|(je){2,}|\bxd+\b|😂|🤣|😆|se quiere convertir|\bmosquito|\bfigo\b|\bdebe ser el agua|\bsonny\b", re.I)
TRISTE = re.compile(r"😢|😭|💔|🥺|\btriste|llor[oé]|lloro|duele|me pas[oó]|me proyect", re.I)
POLE = re.compile(r"\bpole\b|\bp[123]\b|podio|primero|primera|presente|fan n[uú]mero|desde el pr[ií]ncipio|lleg[uéeo]+ tarde|me demor", re.I)
ELOGIO = re.compile(r"videaso|v[ií]deo?aso|cine\b|crack|genial|buen[ií]simo|excelente|incre[ií]ble|sigue as[ií]|siguen as[ií]|"
                    r"tremendo|brutal|\btop\b|felicit|bien hecho|buen video|buen trabajo|me gust|me encant|qu[eé] bueno|"
                    r"el mejor|grande|leyenda|\bgoat\b|cabra|bárbaro|barbaro|espectacular|perfect|arte\b|mejor canal|mejor p[aá]gina", re.I)
GRACIAS = re.compile(r"gracias|thank", re.I)
SALUDO = re.compile(r"\bhola\b|\bholi\b|saludos|buen[oa]s? (d[ií]a|tarde|noche)|buenas\b|feliz (navidad|a[ñn]o)|felices fiestas", re.I)
ESPERA = re.compile(r"ya lo quiero ver|ya quiero|no puedo esperar|lo espero|esperando|vamos por|vamos a por|ya casi|ya somos|\bvamos\b", re.I)
CORAZON = re.compile(r"[❤💙💛🧡💚🖤🤍💜🩷]|😍|🥰|😘|👏|🙌|🔥|💪|🫡|👌|👍")
# un emoji (con variante, tono de piel o secuencia unida con ZWJ)
BASE = "[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B06\u2B07\u2764\u2B1B\u2B1C\u2934\u2935\u21AA\u2194-\u2199]"
EMOJI = re.compile(BASE + "[\uFE0F\U0001F3FB-\U0001F3FF]?(?:\u200D" + BASE + "[\uFE0F\U0001F3FB-\U0001F3FF]?)*")


def combos(aperturas, cierres):
    return [f"{a} {c}" for a in aperturas for c in cierres]


RESPUESTAS = {
    "sin_texto": ["🔥🏁", "🏁🫡", "🏎️🔥", "🙌🏁", "👀🏁", "🫡🏎️", "🏁✨", "🔥🏎️", "💨🏁", "🏆🔥"],
    "risa": ["¡Jajaja! 😂🏁", "Ese comentario va directo al muro de campeones 😂🏆", "Pit stop de risa: 2,3 segundos 😂⏱️",
             "Eso merece repetición en cámara lenta 📺😂", "Me hiciste perder la vuelta de formación 😂🏁",
             "¡Jajaja, el equipo de estrategia ya lo está apelando! 😂📋", "Comentario con DRS activado 😂💨",
             "Casi me sale humo de los frenos de la risa 😂🔥", "¡Jajaja, eso va a bandera verde de buen humor! 😂🟢",
             "Esa se la llevó la vuelta rápida 😂⏱️", "Jajaja, buena esa 😄🏎️", "Ya me imagino la cara del ingeniero de pista 😂🎧",
             "¡Jajaja, no falla! 🤣🏁", "Eso fue más rápido que un cambio de neumáticos 😂🛞", "Mejor comentario de la semana, sin discusión 😂🥇",
             "Jajaja, cuidado que después nos lo cobran en la FIA 😂⚖️", "Nos hiciste el día, crack 😄🫡"],
    "triste": ["Nos pegó a todos 🥺🏁", "A todos nos pasó 🥺😅 Ese video pega fuerte", "Qué momento, ¿no? 🥺🏁",
               "Hasta los cascos se empañaron 🥺🏎️", "Sin cortarnos: a nosotros también 🥺🫂", "Este sí que se sintió en el pecho 🥺🏁"],
    "saludo": combos(["¡Hola!", "¡Un saludo, crack!", "¡Bienvenido a la parrilla!", "¡Feliz pista!"],
                     ["Gracias por pasar por aquí 🏁", "Qué gusto tenerte por aquí 🏎️", "Ya estás en la primera fila 🫡", "Aquí hay motor para rato 🔥"]),
    "espera": ["¡Ya falta menos! 🏁🔥", "¡Vamos con todo! 🏎️🫡", "¡A fondo! 🏁🔥 Gracias por empujar", "¡Con esa hinchada, se llega! 🙌🏁",
               "¡Semáforo en rojo, motores listos! 🚦🔥", "¡Ya casi se apagan las luces! 🚦🏁", "¡Contando los segundos igual que tú! ⏱️🏎️",
               "¡Esto se calienta! 🔥 Abróchate el cinturón 🏁", "¡Eso es tener hambre de carrera! 🏁😄"],
    "elogio": combos(["¡Gracias, crack!", "¡Eso motiva!", "¡Se agradece mucho!", "¡Qué bueno que te gustó!", "¡Mil gracias!",
                      "¡Eso es combustible para el equipo!", "¡Gracias por la buena onda!", "¡Con comentarios así el motor suena mejor!"],
                     ["Vienen más 🏁", "Todavía falta lo mejor 🔥", "A seguir acelerando 🏎️", "Aquí seguimos a fondo 🫡",
                      "El próximo viene con más gas ⛽🏁", "Gracias por estar en la parrilla 🙌"])
              + ["Ese comentario lo guardamos en el garaje de los favoritos 🏆", "Tus palabras valen más que un trofeo 🏆🫡",
                 "Si esto es un podio, ya estás arriba con champaña 🥂🏁", "Eso sube las revoluciones del equipo 📈🔥"],
    "gracias": ["¡A ti por estar aquí! 🫡🏁", "¡Con gusto! 🙌 Vienen más 🏁", "¡Gracias a ti, crack! 🏎️🔥", "Para eso estamos 🫡🏁",
                "¡De nada, piloto! 🫡🏎️", "¡Siempre a la orden en boxes! 🛠️🏁", "El gusto es nuestro 🙌🔥"],
    "otro": ["¡Gracias por comentar! 🏁", "Te leemos 🏁🫡", "Gracias por sumarte 🙌🏁", "¡Gracias, crack! 🏎️🫡", "Aquí seguimos a fondo 🏁🔥",
             "Comentario recibido en boxes 📻🏁", "Mensaje recibido, cambio y fuera 📻🫡", "Anotado en la libreta del ingeniero 📝🏎️",
             "Te dejamos un lugar en la parrilla 🏁👀", "Gracias por darle gas a la conversación 🔥🏁", "Llegó a la meta de los comentarios 🏁🫡",
             "Eso va directo al muro de boxes 📻🏁", "Buena esa, crack 👀🏎️"],
}

VIP_RESPUESTAS = {
    "hito": ["¡Y subiendo! 🚀 Esto es gracias a ti 🫡", "¡Qué hinchada! 🎉🏁 Vamos por más", "¡Así se hace comunidad! 🙌🏁 Gracias por empujar",
             "¡Vamos por los mil! 🏆🔥 Y tú, en primera fila", "¡Cada número lo hacen ustedes! 🫡🏎️", "¡La parrilla se llena! 🏁🎉 Gracias, crack",
             "¡Esto crece por gente como tú! 🙌🔥", "¡Ya se siente la hinchada! 🏁🎉", "¡Cuidado que ya casi no cabemos en la parrilla! 🏎️😄",
             "¡El contador acelera más que un V8! 📈🔥", "¡Vamos camino al podio de los mil! 🥇🏁", "¡Llegó otro grupo de aficionados al paddock! 🎉🏎️",
             "¡Esto ya es una tribuna llena! 🏟️🙌", "¡Con números así hasta el cronómetro sonríe! ⏱️😄", "¡A este ritmo toca ampliar el garaje! 🛠️🎉"],
    "pole": combos(["¡Pole!", "¡Pole confirmada!", "¡Primero otra vez!", "¡Llegaste primero!", "¡Largaste en la pole!"],
                   ["Como siempre 😄🏁", "Ni el semáforo te gana 🚦🔥", "Con neumáticos blandos 🛞🔥", "Gracias por estar siempre 🫡",
                    "Aquí nadie te quita el lugar 🏆", "Qué puntualidad de campeón ⏱️🏁"]) +
            ["¡Pole confirmada! 🏁🫡", "¡Siempre en primera fila! 🏁🫡", "¡Pole para ti! 🏆🏁", "¡Llegaste en pole! 🏁🔥 Gracias por estar siempre",
             "¡Parrilla de salida, primera fila! 🏁🫡", "¡Vuelta rápida de la fidelidad! 🏎️🫡", "¡Pole y vuelta rápida! 🏁⏱️🔥",
             "¡Primero en la meta de los comentarios! 🏁🏆", "¡Eso es llegar con el motor caliente! 🔥🏁", "¡Pole, como siempre! 🫡🏎️",
             "¡Cronómetro en mano, y primero otra vez! ⏱️🏁", "¡Sales primero, como siempre! 🏁🫡", "¡Ni el semáforo te gana! 🚦😄",
             "¡Tienes el contrato con la pole firmado! ✍️🏁", "¡Y con neumáticos blandos! 🛞🔥", "Pole sellada por la FIA, no se apela ⚖️🏁",
             "¡Más rápido que el dron de la transmisión! 🚁🏁", "¡Primero, hasta antes de que cargue el video! ⚡🫡",
             "¡Más puntual que el pitido del semáforo! 🚦🏆", "¡El campeón de los comentarios ataca de nuevo! 🏆😄"],
    "hito_cerca": ["¡Solo {n} más y llegamos a los mil! 🏆🔥 Tú contando, como siempre 👀", "¡Faltan {n}! 🚀 Y tú, el primero en avisar 🫡",
                   "¡{n} para el mil! 🎉 Contigo llevando la cuenta, no se nos pierde ni uno 👀", "¡Ya casi, solo {n}! 🏁 Esto tiene tu firma 🫡",
                   "¡Cuenta regresiva: {n}! ⏱️🔥 Y tú desde la primera fila", "¡{n} y abrimos el champán! 🥂🏁 Contigo desde los 800",
                   "¡Nuestro cronometrista oficial! ⏱️ Faltan {n} para los mil 🏆"],
    "pit": ["¡Pit stop de emergencia! 🛞😂 Cambio de llanta en 2,3 segundos y de vuelta a pista", "¡Llama al equipo de boxes! 📻🛞 Te esperamos en la salida",
            "¡Eso se arregla con un pit stop rápido! 🛠️😄 Vuelve pronto a pista", "¡Y sin mecánicos de F1 a la mano! 😂🏁 Cuídate en la pista",
            "¡Bandera amarilla! 🟨😄 Cambia esa llanta y regresas con ventaja", "¡Tú sí vives la carrera en carne propia! 🏎️😂 Cuídate, crack"],
    "perdon": ["¡Perdonado, pero con multa de un comentario doble la próxima! 😂🏁", "¡Tranqui, crack! El vistazo cuenta igual 🫡 La pole te espera",
               "¡Visto desde la tribuna también vale! 👀🏁 Pero el próximo ya sabemos qué toca 😄", "¡Tu fidelidad no está en duda! 🫡🏆 Eso no cuenta como falta",
               "¡Anotado en la libreta! 📝😂 Mañana compensas con una pole doble", "¡Hasta el campeón se salta una vuelta! 😄🏁 Aquí no hay sanción"],
    "podio": ["¡Podio asegurado! 🥈🫡 La pole la tenemos en la mira", "¡El podio va y viene, la constancia no! 🫡🏁",
              "¡Sin pole pero con la vuelta rápida de la fidelidad! 😄🫡", "¡Mañana la pole es tuya! 🏁🔥", "¡Lo que cuenta es llegar! 🫡🏎️",
              "¡En el podio también se celebra! 🥂🏁", "¡Por centésimas! ⏱️😄 La próxima es tuya", "¡Presente y en el podio! 🫡🏆",
              "¡Te ganaron por un DRS! 😂💨 La revancha es mañana", "¡Segundo, pero con la mejor sonrisa del podio! 😄🥈",
              "¡Esa pelea por la pole estuvo apretada! 🏁😅", "¡Tranqui, la pole se gana a la próxima curva! 🏁🔥",
              "¡Los verdaderos campeones se miden en constancia! 🏆🫡", "¡Hasta un Hamilton pierde alguna pole! 😄🏎️", "¡Ya vendrá la revancha! 🏁💪"],
    "tarde": ["¡Mejor tarde que nunca! 🏁🫡", "¡Tranqui, aquí no hay bandera a cuadros! 🏁 Llegas a tiempo", "¡El que llega tarde también corre! 😄🏎️",
              "¡Tarde pero seguro! 🫡🏁", "¡Las chispas te esperaban! 🔥🏁", "¡Llegas con la vuelta de honor! 🏁😄",
              "¡Menos mal que no es 24 horas! 😴🏁 Aquí te guardamos el relevo", "¡Llegaste en la vuelta de calentamiento! 🚦😄",
              "¡Safety car a tu favor! 🚨🏁 Te dio tiempo de alcanzar", "¡Pit stop lento, pero saliste a pista! 🛞😅",
              "¡Pasó el reloj, pero tu lugar está guardado! ⏱️🫡", "¡Hasta Alonso llega a la carrera en la última vuelta! 😄🏎️",
              "¡Tu asiento sigue caliente! 🔥😄", "¡El video también te esperaba! 🎬🫡"],
    "elogio": combos(["¡Gracias por la fe de siempre!", "¡Gracias, crack!", "¡Con fans así se acelera!", "¡Eso motiva!", "¡Gracias por no fallar nunca!",
                      "¡Función de estreno con asistencia perfecta!", "¡Gracias, fan número uno!", "¡Tú sí sabes de estrenos!"],
                     ["Todavía falta lo mejor 🏁", "Vienen más 🔥", "Aquí seguimos a fondo 🫡", "El próximo viene con más gas ⛽🏁", "Qué bueno tenerte en primera fila 🙌"])
              + ["¡Ese comentario lo enmarcamos en el garaje! 🖼️🏆", "¡Crítico oficial del canal: aprobado! 🎬🫡", "¡Cinco estrellas de nuestro crítico favorito! ⭐🏁"],
    "otro": ["¡Gracias, crack! 🫡🏁", "¡Siempre presente! 🙌🏁", "¡Tú nunca faltas! 🫡🏎️", "¡A fondo contigo! 🏁🔥", "¡Gracias por estar siempre! 🫡",
             "¡Así se hace! 🏁🙌", "¡Fan número uno! 🏆🫡", "¡Con esa hinchada se llega! 🙌🏁", "¡Tú sí sabes de carreras! 🏁😄",
             "¡Comentarista oficial del paddock! 🎙️🏁", "¡Esa es la actitud de campeón! 🏆🔥", "¡Contigo la parrilla no se queda vacía! 🏎️🏁",
             "¡Mensaje recibido en boxes, crack! 📻🫡", "¡Cada comentario tuyo suma puntos! 📈🏆", "¡Gracias por ser parte del equipo! 🛠️🫡"],
}


def espejo(t, usadas):
    """Comentario de solo emoji: se contesta con el mismo emoji (variando el adorno para no repetir)."""
    em = []
    for e in EMOJI.findall(t):
        if e not in em:
            em.append(e)
    em = em[:3]
    mio = "".join(em)
    opciones = [mio, mio + "🏁", "🏁" + mio, mio + "🏎️", mio + "🔥", mio + "🫡", mio + mio, "🏎️" + mio, mio + "✨"]
    libres = [o for o in opciones if o not in usadas]
    return random.choice(libres or opciones)


def decidir_vip(t, usadas):
    """Para el fan numero 1: casi todo se responde, salvo preguntas de datos, correcciones y criticas."""
    if NO_AUTO.search(t) or len(t) > 160:
        return "creador", None
    if ("?" in t or "¿" in t) and not POLE.search(t):
        return "creador", None
    if re.search(r"sin (la )?(pole|podio)|ganaron|me gan|\bp[23]\b|podio|segundo|tercero", t, re.I):
        cat = "podio"
    elif re.search(r"somos \d+|ya \d{3,}|\b\d{3,4}\b|mil\b", t, re.I):
        faltan = 1000 - SEGUIDORES[0] if SEGUIDORES[0] else 0
        if 0 < faltan < 60:
            libres = [r.format(n=faltan) for r in VIP_RESPUESTAS["hito_cerca"]]
            return elegir("vip_hito_cerca", libres, usadas)
        cat = "hito"
    elif re.search(r"llanta|pinch|neum[aá]tic|gasolina|combustible|aceite|se me cay|choc[oué]|averi|gr[uú]a|bandera (roja|amarilla)", t, re.I):
        cat = "pit"
    elif re.search(r"perd[oó]n|disculp|no coment|sin coment|no dej", t, re.I):
        cat = "perdon"
    elif re.search(r"lleg[uéeo]+ tarde|me demor|tarde\b|dormid|me qued[eé] dormido|me perd[ií]", t, re.I):
        cat = "tarde"
    elif re.search(r"\bpole\b|\bp1\b|primero|primera|presente", t, re.I):
        cat = "pole"
    elif RISA.search(t):
        return elegir("risa", RESPUESTAS["risa"], usadas, "vip_")
    elif ELOGIO.search(t) or CORAZON.search(t):
        cat = "elogio"
    else:
        cat = "otro"
    return elegir(cat, VIP_RESPUESTAS[cat], usadas, "vip_")


def elegir(cat, pool, usadas, prefijo=""):
    libres = [r for r in pool if r not in usadas]
    return prefijo + cat, random.choice(libres or pool)


def decidir(texto, usadas=(), quien=""):
    """Devuelve (categoria, respuesta). Respuesta None = se deja para el creador."""
    t = (texto or "").strip()
    sin = re.sub(r"@[\w.]+", "", t).strip()
    if t and not LETRAS.search(sin) and EMOJI.search(t):
        return "emoji", espejo(sin, usadas)
    if t and quien.lower() in VIP:
        return decidir_vip(t, usadas)
    if not t:
        cat = "sin_texto"
    elif NO_AUTO.search(t) or len(t) > 90 or (("?" in t or "¿" in t) and not (POLE.search(t) and len(t) <= 40)):
        return "creador", None
    elif REPARO.search(t) and not (POLE.search(t) or ELOGIO.search(t)):
        return "creador", None
    elif TRISTE.search(t):
        cat = "triste"
    elif re.search(r"sin (la )?(pole|podio)|ganaron|me gan", t, re.I) and POLE.search(t):
        return elegir("sinpole", VIP_RESPUESTAS["podio"], usadas)
    elif POLE.search(t):
        return elegir("pole", VIP_RESPUESTAS["pole"], usadas)
    elif RISA.search(t):
        cat = "risa"
    elif ELOGIO.search(t):
        cat = "elogio"
    elif GRACIAS.search(t):
        cat = "gracias"
    elif ESPERA.search(t):
        cat = "espera"
    elif SALUDO.search(t):
        cat = "saludo"
    elif len(t) <= 40 and len(LETRAS.findall(sin)) >= 5 and not re.search(r"\d", t):
        cat = "otro"
    else:
        return "creador", None
    return elegir(cat, RESPUESTAS[cat], usadas)


def pedir(url, datos=None):
    req = urllib.request.Request(url, data=datos, method="POST" if datos is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='ignore')[:200]}")


def edad(fecha):
    f = datetime.strptime(fecha.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
    return datetime.now(timezone.utc) - f


def ignorados():
    ruta = os.path.join(AQUI, "..", "ignorar_comentarios.txt")
    if not os.path.exists(ruta):
        return set()
    return {l.strip().lower() for l in open(ruta, encoding="utf-8-sig") if l.strip() and not l.startswith("#")}


def main(env):
    base = f"https://{env.get('API_HOST') or 'graph.facebook.com'}/{env.get('GRAPH_VERSION') or 'v25.0'}"
    token = env["FB_PAGE_TOKEN"]
    omitir = ignorados()
    try:
        SEGUIDORES[0] = int(pedir(f"{base}/{env['IG_USER_ID']}?" + urllib.parse.urlencode(
            {"fields": "followers_count", "access_token": token})).get("followers_count") or 0)
    except Exception:
        SEGUIDORES[0] = 0
    q =urllib.parse.urlencode({"access_token": token, "limit": 30,
                                "fields": "comments.limit(50){id,text,username,timestamp,replies{username,text}}"})
    pendientes, usadas = [], set()
    for m in pedir(f"{base}/{env['IG_USER_ID']}/media?{q}").get("data", []):
        com = m.get("comments", {}).get("data", [])
        mios = [c.get("text", "") or "" for c in com if c.get("username") == YO]
        for c in com:
            usadas.update(r.get("text", "") for r in c.get("replies", {}).get("data", []) if r.get("username") == YO)
            quien = (c.get("username") or "")
            if not quien or quien == YO or quien.lower() in omitir:
                continue
            if any(r.get("username") == YO for r in c.get("replies", {}).get("data", [])):
                continue
            # respuestas viejas hechas a mano desde la web: un comentario suelto de la cuenta que menciona al usuario
            if any(re.search("@" + re.escape(quien) + r"(?![\w.]*\w)", t, re.I) for t in mios):
                continue
            pendientes.append((c["id"], c.get("text") or "", c["timestamp"], quien))
    hechos = creador = 0
    # primero los del fan numero 1, luego el resto por orden de llegada
    for cid, texto, fecha, quien in sorted(pendientes, key=lambda x: (x[3].lower() not in VIP, x[2])):
        if edad(fecha) > timedelta(days=DIAS):
            continue
        cat, resp = decidir(texto, usadas, quien)
        if resp is None:
            creador += 1
            continue
        if hechos >= MAX_POR_VUELTA and quien.lower() not in VIP:
            continue
        if PRUEBA:
            print(f"[prueba] {cat} -> {resp}")
        else:
            pedir(f"{base}/{cid}/replies", urllib.parse.urlencode({"message": resp, "access_token": token}).encode())
        usadas.add(resp)
        hechos += 1
    print(f"Instagram: respondidos {hechos}, para el creador {creador}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(os.environ))
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")
        sys.exit(1)
