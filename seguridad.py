"""seguridad.py - Mecanismos de ciberseguridad: auditoría, bloqueo por intentos fallidos,
sesiones controladas en el servidor, protección CSRF y cabeceras HTTP seguras."""
import hashlib, hmac, logging, os, secrets, time
from collections import deque
from logging.handlers import RotatingFileHandler
from flask import abort, request, session

# Modo "sin estado" (Vercel y otros servicios serverless): cada petición puede atenderla una instancia
# distinta, sin memoria compartida. Por eso la sesión viaja firmada dentro de la cookie y no en un diccionario.
SERVERLESS = bool(os.environ.get("VERCEL")) or os.environ.get("ORBIT_SESIONES") == "cookie"

INACTIVIDAD = 20 * 60            # la sesión se cierra tras 20 min sin actividad
DURACION_MAXIMA = 8 * 3600       # y siempre a las 8 horas
INTENTOS_USUARIO, INTENTOS_IP, BLOQUEO = 5, 20, 15 * 60

EVENTOS = deque(maxlen=500)      # bitácora en memoria (la ve RRHH en "Seguridad")
SESIONES = {}                    # sesiones activas registradas en el servidor
_fallos_usuario, _fallos_ip = {}, {}
_log = logging.getLogger("orbit.seguridad")


# ---------- Auditoría ----------
def huella(valor):
    """Resumen corto de la contraseña cifrada: si cambia la contraseña, las sesiones anteriores dejan de valer."""
    return hashlib.sha256(valor.encode()).hexdigest()[:16]

def configurar_log(carpeta):
    if SERVERLESS:                      # el disco es de solo lectura: los eventos salen por consola (logs de Vercel)
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(message)s"))
        _log.addHandler(h)
        _log.setLevel(logging.INFO)
        return
    try:
        os.makedirs(carpeta, exist_ok=True)
        h = RotatingFileHandler(os.path.join(carpeta, "seguridad.log"), maxBytes=1_000_000, backupCount=5, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        _log.addHandler(h)
        _log.setLevel(logging.INFO)
    except OSError:
        pass

def _limpio(t, n=160):               # evita inyección de líneas falsas en el log
    return str(t).replace("\n", " ").replace("\r", " ")[:n]

def auditar(accion, usuario="-", detalle=""):
    ev = {"fecha": time.strftime("%d/%m/%Y %H:%M:%S"), "usuario": _limpio(usuario, 80), "accion": accion,
          "detalle": _limpio(detalle), "ip": request.remote_addr or "-"}
    EVENTOS.appendleft(ev)
    _log.info("%s | %s | %s | %s", ev["accion"], ev["usuario"], ev["ip"], ev["detalle"])


# ---------- Bloqueo por intentos fallidos (fuerza bruta) ----------
def _segundos(dic, clave, limite):
    n, hasta = dic.get(clave, (0, 0))
    return int(hasta - time.time()) if n >= limite and hasta > time.time() else 0

def bloqueado(usuario, ip):
    """Segundos restantes de bloqueo (0 = no bloqueado)."""
    return max(_segundos(_fallos_usuario, usuario[:80], INTENTOS_USUARIO), _segundos(_fallos_ip, ip, INTENTOS_IP))

def registrar_fallo(usuario, ip):
    for dic, clave in ((_fallos_usuario, usuario[:80]), (_fallos_ip, ip)):
        n, hasta = dic.get(clave, (0, 0))
        if hasta and hasta < time.time():
            n = 0
        dic[clave] = (n + 1, time.time() + BLOQUEO)
    if len(_fallos_usuario) > 5000:
        _fallos_usuario.clear()

def limpiar_fallos(usuario):
    _fallos_usuario.pop(usuario[:80], None)

def reiniciar_limites():
    _fallos_usuario.clear()
    _fallos_ip.clear()


# ---------- Sesiones en el servidor (se pueden revocar) ----------
def abrir_sesion(usuario):
    sid, ahora = secrets.token_urlsafe(32), time.time()
    if SERVERLESS:
        session["inicio"] = session["ultimo"] = ahora        # los tiempos viajan en la cookie firmada
    else:
        SESIONES[sid] = {"usuario": usuario, "inicio": ahora, "ultimo": ahora}
    return sid

def validar_sesion(version=None):
    """None si la sesión es válida; si no, el mensaje a mostrar. `version` = huella de la contraseña actual."""
    sid, ahora = session.get("sid"), time.time()
    if SERVERLESS:
        if not sid or "inicio" not in session:
            return "Inicia sesión para continuar."
        reg = session
    else:
        reg = SESIONES.get(sid)
        if not reg or reg["usuario"] != session.get("usuario"):
            return "Inicia sesión para continuar."
    if version is None or session.get("v") != version:
        SESIONES.pop(sid, None)
        return "Tu sesión ya no es válida. Ingresa de nuevo."
    if ahora - reg["ultimo"] > INACTIVIDAD:
        SESIONES.pop(sid, None)
        return "Tu sesión expiró por inactividad."
    if ahora - reg["inicio"] > DURACION_MAXIMA:
        SESIONES.pop(sid, None)
        return "Tu sesión alcanzó su duración máxima. Ingresa de nuevo."
    reg["ultimo"] = ahora
    return None

def cerrar_sesion():
    SESIONES.pop(session.get("sid"), None)

def cerrar_sesiones_de(usuario, excepto=None):
    for sid in [k for k, v in SESIONES.items() if v["usuario"] == usuario and k != excepto]:
        SESIONES.pop(sid, None)


# ---------- CSRF ----------
def token_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]

def verificar_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        esperado = session.get("csrf")
        if not esperado or not hmac.compare_digest(request.form.get("csrf_token", ""), esperado):
            auditar("csrf_invalido", session.get("usuario", "-"), request.path)
            abort(400)


# ---------- Cabeceras HTTP seguras ----------
def cabeceras(resp):
    resp.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                                               "img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; "
                                               "base-uri 'self'; object-src 'none'")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.endpoint != "static":              # que el navegador no guarde páginas con datos personales
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["Pragma"] = "no-cache"
    return resp
