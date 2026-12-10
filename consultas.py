#!/usr/bin/env python3
"""
Responde las búsquedas que le escribes al bot en Telegram.

Dos formas de correr:
  - En GitHub (cron-job.org lo lanza cada pocos minutos): lee los mensajes pendientes, busca y contesta.
  - En el servidor de la casa:  python3 consultas.py --escuchar
    Se queda conectado a Telegram y responde en segundos, sin esperar turnos.

Qué entiende:
  /cc texto o número   -> sentencias de la Corte Constitucional (ej. /cc impuesto a la renta, /cc 1964-22-EP/26)
  /ro texto o número   -> ediciones del Registro Oficial (ej. /ro NAC-DGERCGC26, /ro 17811-2018-00449)
  texto sin comando    -> busca en las dos fuentes
  más                  -> respondiendo a un mensaje de resultados, trae la página siguiente
  /ayuda               -> instrucciones

Prueba sin Telegram:  CONSULTA="impuesto a la renta" python consultas.py
"""

import html
import logging
import os
import re
import sys
import time

import requests

import alertas

POR_PAGINA = 5
log = logging.getLogger("consultas")
RE_ENCABEZADO = re.compile(r"🔎 (CC|RO) «(.+?)» · pág\. (\d+)")
RE_JUICIO = re.compile(r"\b\d{5}-\d{4}-\d{3,5}\b")
NUMEROS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]

AYUDA = """🤖 <b>¿Cómo buscar?</b>

Escríbeme lo que necesitas y te respondo enseguida (si el servidor de la casa está apagado, en unos 5 minutos).

👨‍⚖️ <b>/cc</b> + texto o número → sentencias de la Corte Constitucional
   • <code>/cc anticipo impuesto a la renta</code>
   • <code>/cc 1964-22-EP/26</code> (sentencia) o <code>/cc 1964-22-EP</code> (caso)

📰 <b>/ro</b> + texto o número → Registro Oficial
   • <code>/ro NAC-DGERCGC26-00000021</code>
   • <code>/ro catamayo patentes</code>
   • <code>/ro 17811-2018-00449</code> (fallos de la Corte Nacional publicados en la Edición Jurídica)
   En el Registro Oficial funcionan mejor los números o 1 a 3 palabras clave.

✍️ Si escribes sin comando, busco en las dos.
➡️ Para ver más resultados, <b>responde</b> a mi mensaje con la palabra <b>más</b>.

ℹ️ El buscador de la Corte Nacional está protegido con captcha, así que sus fallos los busco a través de la Edición Jurídica del Registro Oficial."""


def esc(t):
    return html.escape(t or "", quote=False)


def limpiar_consulta(texto):
    """El buscador de la Corte solo acepta letras, números, tildes, @, punto, guion y barra."""
    texto = re.sub(r"[^\w\sáéíóúüñÁÉÍÓÚÜÑ@.\-/]", " ", texto or "")
    return re.sub(r"\s+", " ", texto).strip()


def buscar_cc(consulta, pagina=1):
    q = consulta.strip()
    if alertas.RE_SENTENCIA_CC.match(q.upper()):
        total, res = alertas.cc_buscar(num_sentencia=q.upper(), pagina=pagina, por_pagina=POR_PAGINA)
    elif alertas.RE_CAUSA_CC.match(q.upper()):
        total, res = alertas.cc_buscar(num_causa=q.upper(), pagina=pagina, por_pagina=POR_PAGINA)
    else:
        total, res = alertas.cc_buscar(texto=q, pagina=pagina, por_pagina=POR_PAGINA)
    lineas = [f"👨‍⚖️ <b>Corte Constitucional</b>\n🔎 CC «{esc(q)}» · pág. {pagina}",
              f"📊 {total} resultado(s)"]
    if not res:
        lineas.append("\n😕 No encontré sentencias con esa búsqueda. Prueba con otras palabras o con el número del caso.")
        return lineas, False
    for i, r in enumerate(res[:POR_PAGINA]):
        f = alertas.cc_ficha(r)
        bloque = [f"\n{NUMEROS[i]} <b>{esc(f['numero'])}</b>" + (f" · {esc(f['tipo'])}" if f["tipo"] else "")]
        datos = " · ".join(x for x in [f"📅 {f['fecha']}" if f["fecha"] else "",
                                         f"⚖️ {f['decision']}" if f["decision"] else ""] if x)
        if datos:
            bloque.append(esc(datos))
        if f["juez"]:
            bloque.append(f"🧑‍⚖️ Ponente: {esc(f['juez'])}")
        if f["accionante"]:
            bloque.append(f"👤 Accionante: {esc(f['accionante'])}")
        if f["motivo"]:
            bloque.append(f"📝 {esc(alertas.recortar(f['motivo'], 450))}")
        if f["pdf"]:
            bloque.append(f'🔗 <a href="{html.escape(f["pdf"], quote=True)}">Ver sentencia (PDF)</a>')
        lineas.append("\n".join(bloque))
        time.sleep(0.3)
    hay_mas = total > pagina * POR_PAGINA
    return lineas, hay_mas


def buscar_ro(consulta, pagina=1):
    q = consulta.strip()
    resultados = alertas.ro_buscar(q)
    total = len(resultados)
    trozo = resultados[(pagina - 1) * POR_PAGINA: pagina * POR_PAGINA]
    lineas = [f"📰 <b>Registro Oficial</b>\n🔎 RO «{esc(q)}» · pág. {pagina}", f"📊 {total} edición(es) encontradas"]
    if not trozo:
        lineas.append("\n😕 No encontré publicaciones con esa búsqueda.")
        return lineas, False
    for i, r in enumerate(trozo):
        titulo = " ".join(x for x in [r["edicion"], r["numero"].replace("Año II - ", "").replace("Año I - ", "")] if x)
        bloque = [f"\n{NUMEROS[i]} <b>{esc(titulo)}</b>"]
        if r["fecha"]:
            bloque.append(f"📅 {esc(r['fecha'])}")
        if r["extracto"]:
            bloque.append(f"📝 {esc(alertas.recortar(r['extracto'], 380))}")
        if r["pdf"]:
            bloque.append(f'🔗 <a href="{html.escape(r["pdf"], quote=True)}">Ver PDF</a>')
        lineas.append("\n".join(bloque))
    return lineas, total > pagina * POR_PAGINA


def responder(texto, texto_respondido=""):
    """Devuelve la lista de mensajes (HTML) que hay que enviar."""
    t = (texto or "").strip()
    n = alertas.norm(t)
    if not t:
        return []
    if n in ("/start", "/ayuda", "/help", "ayuda", "hola", "/ayuda@", "menu", "/menu") or n.startswith(("/start", "/ayuda", "/help")):
        return [AYUDA]
    if n in ("mas", "más", "/mas", "/más", "siguiente", "ver mas"):
        m = RE_ENCABEZADO.search(texto_respondido or "")
        if not m:
            return ["➡️ Para ver más resultados, <b>responde</b> a mi mensaje de resultados (mantén presionado el mensaje → Responder) y escribe <b>más</b>."]
        fuente, consulta, pagina = m.group(1), html.unescape(m.group(2)), int(m.group(3)) + 1
        lineas, hay_mas = (buscar_cc if fuente == "CC" else buscar_ro)(consulta, pagina)
        return [unir(lineas, hay_mas)]

    comando = ""
    m = re.match(r"^/(cc|ro)(?:@\w+)?\s*(.*)$", t, flags=re.I | re.S)
    if m:
        comando, t = m.group(1).lower(), m.group(2)
    consulta = limpiar_consulta(t)
    if len(consulta) < 2:
        return ["✍️ Escribe qué quieres buscar después del comando, por ejemplo: <code>/cc acción de protección despido</code>"]

    mensajes, sin_resultados = [], []
    fuentes = []
    if comando == "cc" or (not comando and not RE_JUICIO.search(consulta)):
        fuentes.append(("cc", buscar_cc, "la Corte Constitucional"))
    if comando == "ro" or not comando:
        fuentes.append(("ro", buscar_ro, "el Registro Oficial"))
    for clave, funcion, nombre in fuentes:
        try:
            lineas, hay_mas = funcion(consulta)
        except Exception as e:  # noqa: BLE001
            log.exception("Fallo en %s", clave)
            mensajes.append(f"⚠️ No pude consultar {nombre} ahora ({esc(str(e)[:120])}). Intenta más tarde.")
            continue
        if "😕" in lineas[-1] and not comando:
            sin_resultados.append(nombre)
            continue
        mensajes.append(unir(lineas, hay_mas))
    if not mensajes:
        mensajes.append(f"😕 No encontré nada sobre «{esc(consulta)}» en {' ni en '.join(sin_resultados)}. "
                        "Prueba con otras palabras o con el número exacto.")
    return mensajes


def unir(lineas, hay_mas):
    texto = "\n".join(lineas)
    if hay_mas:
        texto += "\n\n➡️ Responde a este mensaje con <b>más</b> para ver la página siguiente."
    return texto


def partir(texto, limite=3900):
    """Telegram acepta hasta 4096 caracteres por mensaje."""
    if len(texto) <= limite:
        return [texto]
    partes, actual = [], ""
    for bloque in texto.split("\n\n"):
        if len(actual) + len(bloque) + 2 > limite and actual:
            partes.append(actual)
            actual = bloque
        else:
            actual = f"{actual}\n\n{bloque}" if actual else bloque
    if actual:
        partes.append(actual)
    return partes


class Telegram:
    def __init__(self, token, chat_id):
        self.url = f"https://api.telegram.org/bot{token}/"
        self.chat_id = str(chat_id)

    def llamar(self, metodo, **datos):
        """Llama a Telegram con 3 intentos. Si Telegram no responde devuelve (0, {}) en vez de fallar."""
        espera = 25 + int(datos.get("timeout", 0) or 0)  # en la escucha larga Telegram retiene la llamada
        for intento in range(3):
            try:
                r = requests.post(self.url + metodo, data=datos, timeout=espera)
                cuerpo = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                if r.status_code < 500:
                    return r.status_code, cuerpo
            except requests.exceptions.RequestException as e:
                log.warning("Telegram no respondió a %s (intento %d): %s", metodo, intento + 1, e)
            time.sleep(3 * (intento + 1))
        return 0, {}

    def enviar(self, texto, responder_a=None):
        """Devuelve False si Telegram no está respondiendo, para reintentar en la próxima revisión."""
        for parte in partir(texto):
            datos = {"chat_id": self.chat_id, "text": parte, "parse_mode": "HTML", "disable_web_page_preview": "true"}
            if responder_a:
                datos["reply_to_message_id"] = responder_a
                datos["allow_sending_without_reply"] = "true"
            codigo, _ = self.llamar("sendMessage", **datos)
            if codigo == 0:
                return False
            if codigo != 200:
                datos.pop("parse_mode")
                datos["text"] = html.unescape(re.sub(r"<[^>]+>", "", parte))[:4000]
                if self.llamar("sendMessage", **datos)[0] == 0:
                    return False
            time.sleep(0.5)
        return True

    def escribiendo(self):
        self.llamar("sendChatAction", chat_id=self.chat_id, action="typing")


def principal():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    prueba = os.environ.get("CONSULTA", "").strip()
    if prueba:
        for m in responder(prueba):
            print("\n" + "=" * 60 + "\n" + m)
        return

    token = os.environ.get("TELEGRAM_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        sys.exit("Faltan TELEGRAM_TOKEN o TELEGRAM_CHAT_ID.")
    tg = Telegram(token, chat_id)
    if "--escuchar" in sys.argv:
        escuchar(tg)
        return
    codigo, datos = tg.llamar("getUpdates", timeout=0, allowed_updates='["message"]')
    if codigo == 0:
        log.warning("Telegram no está respondiendo ahora; lo intento en la próxima revisión.")
        return
    actualizaciones = datos.get("result", []) if codigo == 200 else []
    log.info("Mensajes pendientes: %d", len(actualizaciones))
    listo = None  # último mensaje ya respondido; los siguientes se reintentan en la próxima revisión
    try:
        for upd in actualizaciones:
            if not atender(tg, upd):
                log.warning("Telegram dejó de responder; reintento este mensaje en la próxima revisión.")
                break
            listo = upd["update_id"]
    finally:
        if listo is not None:
            tg.llamar("getUpdates", offset=listo + 1, timeout=0)  # marca como leídos los ya respondidos


def atender(tg, upd):
    """Responde un mensaje. Devuelve False si Telegram dejó de responder a mitad de camino."""
    msg = upd.get("message") or {}
    if str((msg.get("chat") or {}).get("id")) != tg.chat_id:  # el bot solo te responde a ti
        return True
    texto = msg.get("text", "")
    respondido = (msg.get("reply_to_message") or {}).get("text", "")
    tg.escribiendo()
    for respuesta in responder(texto, respondido):
        if not tg.enviar(respuesta, responder_a=msg.get("message_id")):
            return False
    return True


def escuchar(tg):
    """Modo servidor: se queda conectado a Telegram y contesta apenas llega un mensaje."""
    log.info("Escuchando mensajes de Telegram...")
    offset = None
    while True:
        datos = {"timeout": 50, "allowed_updates": '["message"]'}
        if offset is not None:
            datos["offset"] = offset
        codigo, cuerpo = tg.llamar("getUpdates", **datos)
        if codigo == 409:  # otra copia del bot (por ejemplo, GitHub) está leyendo a la vez
            log.warning("Otra copia del bot está leyendo los mensajes; espero 30 segundos.")
            time.sleep(30)
            continue
        if codigo != 200:
            log.warning("Telegram no respondió (código %s); reintento en 10 segundos.", codigo)
            time.sleep(10)
            continue
        for upd in cuerpo.get("result", []):
            try:
                ok = atender(tg, upd)
            except Exception:  # una búsqueda que falla no debe tumbar al bot
                log.exception("Error respondiendo un mensaje")
                tg.enviar("⚠️ Tuve un problema con esa búsqueda. Inténtalo de nuevo en un momento.",
                          responder_a=(upd.get("message") or {}).get("message_id"))
                ok = True
            if not ok:
                time.sleep(10)
                break
            offset = upd["update_id"] + 1


if __name__ == "__main__":
    principal()
