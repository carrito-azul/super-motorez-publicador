"""Vigilante de comentarios de Instagram de Super Motorez, en la nube (cada ~7,5 min, comentarios.yml).
Contesta los sencillos con respuestas fijas de su tono; lo demas (preguntas, datos, criticas, negocios) se deja sin
contestar para el creador. Pedido el 27 dic 2026, copiando el vigilante de Caminos Divinos.

- No guarda estado: un comentario esta atendido si ya tiene respuesta de la cuenta.
- Solo comentarios principales: nunca contesta dentro de un hilo (evita el "gracias" / "de nada" sin fin).
- El repositorio es PUBLICO: nunca se imprime quien escribio ni que dijo, solo cuentas.
- SOLO_PRUEBA=1: no publica nada.
"""
import json, os, random, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

YO = "super_motorez"
DIAS = 7             # no se contestan comentarios mas viejos
MAX_POR_VUELTA = 15  # tope por vuelta, para no parecer spam
PRUEBA = os.environ.get("SOLO_PRUEBA") == "1"
AQUI = os.path.dirname(os.path.abspath(__file__))

# Para el creador: preguntas de datos, criticas, quejas, negocio, insultos, temas delicados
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
RISA = re.compile(r"(ja){2,}|jsj|ajj|(je){2,}|\bxd+\b|😂|🤣|😆", re.I)
TRISTE = re.compile(r"😢|😭|💔|🥺|\btriste|llor[oé]|lloro|duele|me pas[oó]|me proyect", re.I)
POLE = re.compile(r"\bpole\b|\bp[123]\b|podio|primero|primera|presente|fan n[uú]mero|desde el pr[ií]ncipio|lleg[uéeo]+ tarde|me demor", re.I)
ELOGIO = re.compile(r"videaso|v[ií]deo?aso|cine\b|crack|genial|buen[ií]simo|excelente|incre[ií]ble|sigue as[ií]|siguen as[ií]|"
                    r"tremendo|brutal|\btop\b|felicit|bien hecho|buen video|buen trabajo|me gust|me encant|qu[eé] bueno|"
                    r"el mejor|grande|leyenda|\bgoat\b|cabra|bárbaro|barbaro|espectacular|perfect|arte\b|mejor canal|mejor p[aá]gina", re.I)
GRACIAS = re.compile(r"gracias|thank", re.I)
SALUDO = re.compile(r"\bhola\b|\bholi\b|saludos|buen[oa]s? (d[ií]a|tarde|noche)|buenas\b|feliz (navidad|a[ñn]o)|felices fiestas", re.I)
ESPERA = re.compile(r"ya lo quiero ver|ya quiero|no puedo esperar|lo espero|esperando|vamos por|vamos a por|ya casi|ya somos|\bvamos\b", re.I)
CORAZON = re.compile(r"[❤💙💛🧡💚🖤🤍💜🩷]|😍|🥰|😘|👏|🙌|🔥|💪|🫡|👌|👍")

RESPUESTAS = {
    "emoji_corazon": ["❤️🏁", "🔥🏁", "🫡🏁", "🙌🏁", "🏁❤️", "🏎️🔥", "🏁🔥"],
    "emoji_risa": ["😂🏁", "😄🏁", "🤣🏁", "😂🔥", "😄🏎️"],
    "emoji_triste": ["🥺🏁", "🫂🏁", "🥺🏎️"],
    "emoji_otro": ["🔥🏁", "🏁🫡", "🏎️🔥", "🏁👀", "🙌🏁"],
    "sin_texto": ["🔥🏁", "🏁🫡", "🏎️🔥", "🙌🏁"],
    "pole": ["¡Pole confirmada! 🏁🫡", "¡Siempre en primera fila! 🏁🫡", "¡Podio asegurado! 🥈🫡 La pole la tenemos en la mira",
             "¡Esta vez sí, pole! 🏁🫡", "¡Pole para ti! 🏆🏁", "¡Llegaste en pole! 🏁🔥 Gracias por estar siempre",
             "¡Parrilla de salida, primera fila! 🏁🫡", "¡Vuelta rápida de la fidelidad! 🏎️🫡"],
    "sinpole": ["¡Sin pole pero con la vuelta rápida de la fidelidad! 😄🫡", "¡El podio va y viene, la constancia no! 🫡🏁",
                "¡Mañana la pole es tuya! 🏁🔥", "¡Lo que cuenta es llegar! 🫡🏎️"],
    "elogio": ["¡Gracias, crack! 🫡 Vienen más 🏁", "¡Qué bueno que te gustó! 🔥🏁", "¡Gracias por la fe de siempre! 🫡 Aquí seguimos a fondo 🏁",
               "¡Eso motiva! 🙌 A seguir acelerando 🏁", "¡Gracias! 🫡 Todavía falta lo mejor 🏁", "¡Mil gracias, crack! 🏎️🔥",
               "¡A fondo! 🏁 Gracias por estar aquí 🫡", "Se agradece mucho 🙌🏁 Vienen más videos"],
    "gracias": ["¡A ti por estar aquí! 🫡🏁", "¡Con gusto! 🙌 Vienen más 🏁", "¡Gracias a ti, crack! 🏎️🔥", "Para eso estamos 🫡🏁"],
    "risa": ["¡Jajaja! 😂🏁", "¡Jajaja, así es! 😄🏎️", "😂 Qué buena 🏁", "¡Jajaja, no falla! 🤣🏁", "¡Jajaja! 😄🔥"],
    "triste": ["Nos pegó a todos 🥺🏁", "A todos nos pasó 🥺😅 Ese video pega fuerte 🏁", "Qué momento, ¿no? 🥺🏁"],
    "saludo": ["¡Hola! 🏁 Gracias por pasar por aquí 🫡", "¡Un saludo, crack! 🙌🏁", "¡Feliz pista! 🏁🫡 Gracias por comentar",
               "¡Hola! 🏎️ Qué gusto tenerte por aquí"],
    "espera": ["¡Ya falta menos! 🏁🔥", "¡Vamos con todo! 🏎️🫡", "¡A fondo! 🏁🔥 Gracias por empujar", "¡Con esa hinchada, se llega! 🙌🏁"],
    "otro": ["¡Gracias por comentar! 🏁", "Te leemos 🏁🫡", "¡Gracias por pasar por aquí! 🏎️", "Gracias por sumarte 🙌🏁",
             "¡Gracias, crack! 🏎️🫡", "Aquí seguimos a fondo 🏁🔥"],
}


VIP = {"tomcra223"}  # fan numero 1: casi siempre comenta "pole", "videaso", "p2", "ya somos 800"...

VIP_RESPUESTAS = {
    "hito": ["¡Y subiendo! 🚀 Esto es gracias a ti 🫡", "¡Qué hinchada! 🎉🏁 Vamos por más", "¡Así se hace comunidad! 🙌🏁 Gracias por empujar",
             "¡Vamos por los mil! 🏆🔥 Y tú, en primera fila", "¡Cada número lo hacen ustedes! 🫡🏎️", "¡La parrilla se llena! 🏁🎉 Gracias, crack",
             "¡Esto crece por gente como tú! 🙌🔥", "¡Ya se siente la hinchada! 🏁🎉"],
    "pole": ["¡Pole confirmada! 🏁🫡", "¡Siempre en primera fila! 🏁🫡", "¡Pole para ti! 🏆🏁", "¡Llegaste en pole! 🏁🔥 Gracias por estar siempre",
             "¡Parrilla de salida, primera fila! 🏁🫡", "¡Vuelta rápida de la fidelidad! 🏎️🫡", "¡Pole y vuelta rápida! 🏁⏱️🔥",
             "¡Primero en la meta de los comentarios! 🏁🏆", "¡Eso es llegar con el motor caliente! 🔥🏁", "¡Pole, como siempre! 🫡🏎️",
             "¡Cronómetro en mano, y primero otra vez! ⏱️🏁", "¡Sales primero, como siempre! 🏁🫡"],
    "tarde": ["¡Mejor tarde que nunca! 🏁🫡", "¡Tranqui, aquí no hay bandera a cuadros! 🏁 Llegas a tiempo", "¡El que llega tarde también corre! 😄🏎️",
              "¡Tarde pero seguro! 🫡🏁", "¡Las chispas te esperaban! 🔥🏁", "¡Llegas con la vuelta de honor! 🏁😄",
              "¡Menos mal que no es 24 horas! 😴🏁 Aquí te guardamos el relevo"],
    "podio": ["¡Podio asegurado! 🥈🫡 La pole la tenemos en la mira", "¡El podio va y viene, la constancia no! 🫡🏁",
              "¡Sin pole pero con la vuelta rápida de la fidelidad! 😄🫡", "¡Mañana la pole es tuya! 🏁🔥", "¡Lo que cuenta es llegar! 🫡🏎️",
              "¡En el podio también se celebra! 🥂🏁", "¡Por centésimas! ⏱️😄 La próxima es tuya", "¡Presente y en el podio! 🫡🏆"],
    "elogio": ["¡Gracias por la fe de siempre! 🫡 Aquí seguimos a fondo 🏁", "¡Gracias, crack! 🫡 Vienen más 🏁", "¡Con fans así se acelera! 🙌🏎️",
               "¡Eso motiva! 🔥 A seguir acelerando 🏁", "¡Gracias por no fallar nunca! 🫡🏁", "¡Tú sí que sabes de estreno! 🎬🫡",
               "¡Función de estreno con asistencia perfecta! 🎬🫡", "¡Gracias, fan número uno! 🏆🏁", "Se agradece mucho 🙌🏁 Todavía falta lo mejor"],
    "otro": ["¡Gracias, crack! 🫡🏁", "¡Siempre presente! 🙌🏁", "¡Tú nunca falta! 🫡🏎️", "¡A fondo contigo! 🏁🔥", "¡Gracias por estar siempre! 🫡",
             "¡Así se hace! 🏁🙌", "¡Fan número uno! 🏆🫡", "¡Con esa hinchada, se llega! 🙌🏁"],
}


def decidir_vip(t, usadas):
    """Para el fan numero 1: casi todo se responde, salvo preguntas de datos, correcciones y criticas."""
    if NO_AUTO.search(t) or len(t) > 160:
        return "creador", None
    if ("?" in t or "¿" in t) and not POLE.search(t):
        return "creador", None
    if re.search(r"sin (la )?(pole|podio)|ganaron|me gan|\bp[23]\b|podio|segundo|tercero", t, re.I):
        cat = "podio"
    elif re.search(r"somos \d+|ya \d{3,}|\b\d{3,4}\b|mil\b", t, re.I):
        cat = "hito"
    elif re.search(r"lleg[uéeo]+ tarde|me demor|tarde\b|dormid|me qued[eé] dormido|me perd[ií]", t, re.I):
        cat = "tarde"
    elif re.search(r"\bpole\b|\bp1\b|primero|primera|presente", t, re.I):
        cat = "pole"
    elif ELOGIO.search(t) or CORAZON.search(t):
        cat = "elogio"
    else:
        cat = "otro"
    libres = [r for r in VIP_RESPUESTAS[cat] if r not in usadas]
    return "vip_" + cat, random.choice(libres or VIP_RESPUESTAS[cat])


def decidir(texto, usadas=(), quien=""):
    """Devuelve (categoria, respuesta). Respuesta None = se deja para el creador."""
    t = (texto or "").strip()
    sin = re.sub(r"@[\w.]+", "", t).strip()
    if t and quien.lower() in VIP:
        return decidir_vip(t, usadas)
    if not t:
        cat = "sin_texto"
    elif NO_AUTO.search(t) or len(t) > 90 or (("?" in t or "¿" in t) and not (POLE.search(t) and len(t) <= 40)):
        return "creador", None
    elif REPARO.search(t) and not (POLE.search(t) or ELOGIO.search(t)):
        return "creador", None
    elif not LETRAS.search(sin):
        cat = ("emoji_triste" if TRISTE.search(t) else "emoji_risa" if RISA.search(t)
               else "emoji_corazon" if CORAZON.search(t) else "emoji_otro")
    elif TRISTE.search(t):
        cat = "triste"
    elif re.search(r"sin (la )?(pole|podio)|ganaron|me gan", t, re.I) and POLE.search(t):
        cat = "sinpole"
    elif POLE.search(t):
        cat = "pole"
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
    libres = [r for r in RESPUESTAS[cat] if r not in usadas]
    return cat, random.choice(libres or RESPUESTAS[cat])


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
    q = urllib.parse.urlencode({"access_token": token, "limit": 30,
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
