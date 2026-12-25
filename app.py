"""app.py - Portal Orbit Staff: rutas, permisos por rol y medidas de seguridad."""
import csv, io, os, secrets
from datetime import date, datetime
from functools import wraps
from urllib.parse import urlparse
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, Response
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
import datos as d
import calculos as c
import seguridad as s
from usuarios import USUARIOS
from utils import valida_clave, cop, f_fecha, limpia_celda, correo_valido, entero, texto
from modulos_def import construir_modulos, MODULOS_POR_ROL

app = Flask(__name__)
def _clave_secreta():
    """Clave de firma de las sesiones: variable de entorno si existe; si no, el archivo secreto.py."""
    if os.environ.get("ORBIT_SECRET_KEY"):
        return os.environ["ORBIT_SECRET_KEY"]
    try:
        from secreto import CLAVE
        return CLAVE
    except ImportError:
        return None

_clave = _clave_secreta()
if s.SERVERLESS and not _clave:
    # Sin una clave compartida, cada instancia firmaría las cookies con una clave distinta y la sesión se perdería.
    raise RuntimeError("Falta la clave de sesión: ejecuta `python crear_clave.py` y sube secreto.py (o define ORBIT_SECRET_KEY).")
app.secret_key = _clave or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_NAME="orbit_sesion", SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("ORBIT_HTTPS") == "1" or bool(os.environ.get("VERCEL")),   # Vercel siempre usa HTTPS
                  MAX_CONTENT_LENGTH=64 * 1024)                                  # limita el tamaño de las peticiones
if os.environ.get("ORBIT_PROXY") == "1" or os.environ.get("VERCEL"):                                         # detrás de Nginx: IP real del cliente
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
s.configurar_log(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"))
app.jinja_env.filters.update(cop=cop, fecha=f_fecha)
DUMMY_HASH = generate_password_hash("relleno-para-igualar-tiempos")

ROLES = {"rrhh": "Recursos Humanos", "jefe": "Jefe de área", "empleado": "Empleado"}
MENUS = {
    "rrhh": [("dashboard", "Dashboard"), ("modulos", "Módulos RRHH"), ("empleados", "Gestión de recursos"), ("reclutamiento", "Reclutamiento"),
             ("cursos", "Cursos"), ("documentos", "Documentos"), ("vacaciones", "Vacaciones"), ("reportes", "Reportes"), ("noticias", "Noticias"),
             ("nomina", "Nómina"), ("incapacidades", "Incapacidades"), ("auditoria", "Seguridad"), ("configuracion", "Configuración")],
    "jefe": [("dashboard", "Dashboard"), ("modulos", "Módulos"), ("cursos", "Cursos"), ("empleados", "Mi equipo"), ("documentos", "Documentos"),
             ("vacaciones", "Vacaciones"), ("reportes", "Reportes"), ("noticias", "Noticias"), ("mi_nomina", "Mi nómina"),
             ("incapacidades", "Incapacidades"), ("configuracion", "Configuración")],
    "empleado": [("dashboard", "Mi panel"), ("modulos", "Módulos"), ("cursos", "Cursos"), ("mi_perfil", "Mi perfil"), ("documentos", "Documentos"),
                 ("vacaciones", "Vacaciones"), ("noticias", "Noticias"), ("mi_nomina", "Mi nómina"),
                 ("incapacidades", "Mis incapacidades"), ("configuracion", "Configuración")],
}


# ---------- Permisos y utilidades ----------
def requiere(*roles):
    def deco(f):
        @wraps(f)
        def interno(*a, **k):
            if "usuario" not in session:
                return redirect(url_for("login"))
            if roles and session["rol"] not in roles:
                abort(403)
            return f(*a, **k)
        return interno
    return deco

login_requerido = requiere()
solo_rrhh = requiere("rrhh")

def aud(accion, detalle=""):
    s.auditar(accion, session.get("usuario", "-"), detalle)

def buscar_empleado(eid):
    return next((e for e in d.EMPLEADOS if e["id"] == eid), None)

def yo():
    return buscar_empleado(session.get("empleado_id"))

def empleados_visibles():
    """RRHH ve a todos; el jefe, a su departamento; el empleado, solo a sí mismo."""
    rol, me = session["rol"], yo()
    if rol == "rrhh":
        return list(d.EMPLEADOS)
    if rol == "jefe":
        return [e for e in d.EMPLEADOS if e["departamento"] == me["departamento"]]
    return [me]

def incapacidades_visibles():
    ids = {e["id"] for e in empleados_visibles()}
    return [i for i in d.INCAPACIDADES if i["eid"] in ids]

def enlace_valido(url):
    u = urlparse(url)
    return u.scheme in ("http", "https") and bool(u.netloc)        # evita enlaces tipo javascript:

def fechas_validas(f):
    try:
        ini, fin = date.fromisoformat(f["inicio"]), date.fromisoformat(f["fin"])
    except (ValueError, KeyError):
        return None
    return (ini.isoformat(), fin.isoformat()) if fin >= ini else None


# ---------- Protección de cada petición ----------
@app.before_request
def proteger():
    if request.endpoint == "static":
        return
    s.verificar_csrf()                                           # todo POST necesita su token CSRF
    if "usuario" in session:
        user = USUARIOS.get(session["usuario"])
        motivo = s.validar_sesion(s.huella(user["clave"]) if user else None)
        if not motivo and yo() is None:
            motivo = "Tu cuenta ya no está activa."
        if motivo:
            aud("sesion_cerrada", motivo)
            session.clear()
            flash(motivo, "error")
            return redirect(url_for("login")) if request.endpoint != "login" else None

@app.after_request
def cabeceras(resp):
    return s.cabeceras(resp)

@app.context_processor
def contexto():
    rol = session.get("rol")
    return {"sesion": session, "me": yo() if "usuario" in session else None, "menu": MENUS.get(rol, []),
            "rol_nombre": ROLES.get(rol, ""), "csrf_token": s.token_csrf}


# ---------- Autenticación ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET" and "usuario" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        correo, clave, ip = texto(request.form.get("usuario"), 120).lower(), request.form.get("clave", "")[:200], request.remote_addr or "-"
        espera = s.bloqueado(correo, ip)
        if espera:
            s.auditar("login_bloqueado", correo, f"{espera} s restantes")
            flash(f"Demasiados intentos fallidos. Intenta de nuevo en {espera // 60 + 1} minutos.", "error")
            return render_template("login.html"), 429
        user = USUARIOS.get(correo)
        coincide = check_password_hash(user["clave"] if user else DUMMY_HASH, clave)   # mismo tiempo exista o no el usuario
        if user and coincide and buscar_empleado(user["empleado_id"]):
            s.limpiar_fallos(correo)
            session.clear()                                       # nueva sesión: evita fijación de sesión
            session.update(usuario=correo, rol=user["rol"], empleado_id=user["empleado_id"], sid=s.abrir_sesion(correo), v=s.huella(user["clave"]))
            s.auditar("login_ok", correo)
            return redirect(url_for("dashboard"))
        s.registrar_fallo(correo, ip)
        s.auditar("login_fallo", correo)
        flash("Usuario o contraseña incorrectos.", "error")      # mensaje genérico: no revela si el usuario existe
        return render_template("login.html"), 401
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
def logout():
    if "usuario" in session:
        aud("logout")
        s.cerrar_sesion()
    session.clear()
    return redirect(url_for("login"))


# ---------- Dashboard ----------
@app.route("/")
@login_requerido
def dashboard():
    rol, me = session["rol"], yo()
    p = d.personal(me["id"])
    vis = empleados_visibles()
    ids = {e["id"] for e in vis}
    pend = sum(1 for x in d.SOLICITUDES if x["estado"] == "Pendiente" and x["eid"] in ids)
    incs = incapacidades_visibles()
    inc, por_aut = sum(i["estado"] == "Activa" for i in incs), sum(i["estado"] == "Pendiente" for i in incs)
    if rol == "rrhh":
        titulo, sub = "Panel de control", f"Resumen de los {c.total_empleados()} empleados registrados"
        kpis = [("Total empleados", c.total_empleados()), ("Vacaciones por aprobar", pend), ("Evaluaciones pendientes", c.evaluaciones_pendientes()),
                ("Cursos disponibles", c.cursos_disponibles()), ("Incapacidades activas", inc), ("Incapacidades por autorizar", por_aut),
                ("Nómina del período", cop(c.nomina_totales()["devengado"])), ("Nuevos ingresos (90 días)", c.nuevos_ingresos()),
                ("Vacantes activas", sum(v["estado"] == "Activa" for v in d.VACANTES)), ("Bienestar integral", f"{c.bienestar()['satisfaccion']}%")]
        acciones = [("Gestionar empleados", url_for("empleados")), ("Aprobar vacaciones", url_for("vacaciones")),
                    ("Programar cursos", url_for("cursos")), ("Generar reportes", url_for("reportes"))]
    elif rol == "jefe":
        titulo, sub = f"Panel de mi equipo · {me['departamento']}", "Estado de las personas a tu cargo y tu información personal"
        kpis = [("Integrantes del equipo", len(vis)), ("Activos", sum(e["estado"] == "Activo" for e in vis)),
                ("En vacaciones o incapacidad", sum(e["estado"] != "Activo" for e in vis)), ("Vacaciones por revisar", pend),
                ("Incapacidades del equipo", inc), ("Mis días de vacaciones", p["vacaciones"]), ("Mis evaluaciones pendientes", len(p["eval_pendientes"]))]
        acciones = [("Ver mi equipo", url_for("empleados")), ("Vacaciones del equipo", url_for("vacaciones")),
                    ("Evaluaciones", url_for("modulo", clave="evaluaciones")), ("Reporte del equipo", url_for("reportes"))]
    else:
        titulo, sub = "Mi panel", "Tu información personal y laboral"
        kpis = [("Días de vacaciones", p["vacaciones"]), ("Evaluaciones pendientes", len(p["eval_pendientes"])),
                ("Cursos en progreso", len(p["capacitaciones"])), ("Bienestar integral", f"{c.bienestar()['satisfaccion']}%")]
        acciones = [("Solicitar vacaciones", url_for("vacaciones")), ("Mis cursos", url_for("cursos")),
                    ("Mi perfil", url_for("mi_perfil")), ("Mi desprendible", url_for("mi_nomina"))]
    return render_template("dashboard.html", titulo=titulo, sub=sub, kpis=kpis, acciones=acciones, p=p, equipo=vis if rol == "jefe" else [])


# ---------- Módulos ----------
@app.route("/modulos")
@login_requerido
def modulos():
    todos = construir_modulos()
    return render_template("modulos.html", modulos={k: todos[k] for k in MODULOS_POR_ROL[session["rol"]]})

@app.route("/modulos/<clave>")
@login_requerido
def modulo(clave):
    todos = construir_modulos()
    if clave not in todos:
        abort(404)
    if clave not in MODULOS_POR_ROL[session["rol"]]:
        abort(403)
    if todos[clave].get("enlace"):                                # módulos con pantalla propia
        return redirect(url_for(todos[clave]["enlace"]))
    return render_template("modulo.html", m=todos[clave])


# ---------- Cursos: RRHH publica y programa su disponibilidad ----------
@app.route("/cursos", methods=["GET", "POST"])
@login_requerido
def cursos():
    if request.method == "POST":
        if session["rol"] != "rrhh":
            abort(403)
        f = request.form
        enlace, horas, fechas = texto(f.get("enlace"), 300), entero(f.get("horas"), 1, 500), fechas_validas(f)
        if f.get("modalidad") not in d.MODALIDADES:
            abort(400)
        if not texto(f.get("nombre"), 100) or horas is None:
            flash("Indica el nombre del curso y una duración entre 1 y 500 horas.", "error")
        elif not fechas:
            flash("Programa fechas válidas: la fecha de fin no puede ser anterior a la de inicio.", "error")
        elif enlace and not enlace_valido(enlace):
            flash("El enlace debe empezar por http:// o https://", "error")
        else:
            d.CURSOS.append({"id": max([x["id"] for x in d.CURSOS], default=0) + 1, "nombre": texto(f["nombre"], 100),
                             "descripcion": texto(f.get("descripcion"), 300), "modalidad": f["modalidad"], "horas": horas,
                             "obligatorio": f.get("obligatorio") == "on", "enlace": enlace, "inicio": fechas[0], "fin": fechas[1], "pausado": False})
            aud("curso_programado", texto(f["nombre"], 60))
            flash("Curso publicado y programado.", "ok")
            return redirect(url_for("cursos"))
    lista = [dict(x, estado=c.curso_estado(x)) for x in d.CURSOS]
    if session["rol"] != "rrhh":
        lista = [x for x in lista if x["estado"] != "Pausado"]
    orden = {"Disponible": 0, "Programado": 1, "Pausado": 2, "Finalizado": 3}
    lista.sort(key=lambda x: orden[x["estado"]])
    return render_template("cursos.html", cursos=lista, modalidades=d.MODALIDADES, hoy=date.today().isoformat(),
                           progreso=d.personal(yo()["id"])["capacitaciones"],
                           avance=c.avance_deptos() if session["rol"] in ("rrhh", "jefe") else [])

def _curso(cid):
    return next((x for x in d.CURSOS if x["id"] == cid), None) or abort(404)

@app.route("/cursos/<int:cid>/programar", methods=["POST"])
@solo_rrhh
def curso_programar(cid):
    curso, fechas = _curso(cid), fechas_validas(request.form)
    if not fechas:
        flash("Fechas no válidas: la de fin no puede ser anterior a la de inicio.", "error")
    else:
        curso["inicio"], curso["fin"] = fechas
        aud("curso_reprogramado", f"{curso['nombre']}: {fechas[0]} a {fechas[1]}")
        flash(f"«{curso['nombre']}» disponible del {f_fecha(fechas[0])} al {f_fecha(fechas[1])}.", "ok")
    return redirect(url_for("cursos"))

@app.route("/cursos/<int:cid>/pausar", methods=["POST"])
@solo_rrhh
def curso_pausar(cid):
    curso = _curso(cid)
    curso["pausado"] = not curso["pausado"]
    aud("curso_pausado" if curso["pausado"] else "curso_reanudado", curso["nombre"])
    return redirect(url_for("cursos"))

@app.route("/cursos/<int:cid>/retirar", methods=["POST"])
@solo_rrhh
def curso_retirar(cid):
    curso = _curso(cid)
    d.CURSOS.remove(curso)
    aud("curso_retirado", curso["nombre"])
    flash(f"El curso «{curso['nombre']}» fue retirado.", "ok")
    return redirect(url_for("cursos"))


# ---------- Empleados ----------
@app.route("/empleados")
@requiere("rrhh", "jefe")
def empleados():
    q, dep = request.args.get("q", "").lower()[:60], request.args.get("dep", "")
    lista = [e for e in empleados_visibles() if q in e["nombre"].lower() and (not dep or session["rol"] != "rrhh" or e["departamento"] == dep)]
    return render_template("empleados.html", lista=lista, q=q, dep=dep, deptos=d.DEPARTAMENTOS)

def _detalle(e):
    return render_template("empleado_detalle.html", e=e, ver_salario=session["rol"] == "rrhh" or e["id"] == session["empleado_id"])

@app.route("/perfil")
@login_requerido
def mi_perfil():
    return _detalle(yo())

@app.route("/empleados/<int:eid>")
@login_requerido
def empleado_detalle(eid):
    e = buscar_empleado(eid) or abort(404)
    if e not in empleados_visibles():
        abort(403)
    return _detalle(e)

@app.route("/empleados/nuevo", methods=["GET", "POST"])
@app.route("/empleados/<int:eid>/editar", methods=["GET", "POST"])
@solo_rrhh
def empleado_form(eid=None):
    e = buscar_empleado(eid) if eid else None
    if eid and not e:
        abort(404)
    if request.method == "POST":
        f = request.form
        salario = entero(f.get("salario") or 0, 0, 100_000_000)
        if not texto(f.get("nombre"), 80) or not texto(f.get("cargo"), 80) or salario is None \
                or f.get("departamento") not in d.DEPARTAMENTOS or f.get("estado") not in d.ESTADOS:
            flash("Revisa los datos: nombre, cargo, departamento, estado y un salario válido.", "error")
        else:
            nuevo = e is None
            if nuevo:
                e = {"id": max([x["id"] for x in d.EMPLEADOS], default=0) + 1, "cedula": "-", "nacimiento": "-", "estado_civil": "-",
                     "telefono": "-", "direccion": "-", "estrato": "-", "tallas": {"camisa": "-", "pantalon": "-", "zapatos": "-"},
                     "emergencia": "-", "eps": "-", "pension": "-", "arl": "-", "caja": "-", "extras": 0, "bonos": 0,
                     "ingreso": date.today().isoformat(), "correo": ""}
                d.EMPLEADOS.append(e)
            e.update(nombre=texto(f["nombre"], 80), cargo=texto(f["cargo"], 80), departamento=f["departamento"], estado=f["estado"], salario=salario)
            aud("empleado_creado" if nuevo else "empleado_editado", e["nombre"])
            flash("Empleado guardado.", "ok")
            return redirect(url_for("empleados"))
    return render_template("empleado_form.html", e=e, deptos=d.DEPARTAMENTOS, estados=d.ESTADOS)

@app.route("/empleados/<int:eid>/eliminar", methods=["POST"])
@solo_rrhh
def empleado_eliminar(eid):
    e = buscar_empleado(eid) or abort(404)
    if eid == session["empleado_id"]:
        flash("No puedes eliminar tu propio registro.", "error")
    else:
        d.EMPLEADOS.remove(e)
        for correo, u in list(USUARIOS.items()):                 # se elimina su acceso y se cierran sus sesiones
            if u["empleado_id"] == eid:
                USUARIOS.pop(correo)
                s.cerrar_sesiones_de(correo)
        aud("empleado_eliminado", e["nombre"])
        flash(f"{e['nombre']} fue eliminado.", "ok")
    return redirect(url_for("empleados"))


# ---------- Reclutamiento y selección (RRHH) ----------
@app.route("/reclutamiento")
@solo_rrhh
def reclutamiento():
    cargo = {v["id"]: v["cargo"] for v in d.VACANTES}
    vacantes = [dict(v, candidatos=sum(x["vacante_id"] == v["id"] and x["etapa"] != "Descartado" for x in d.CANDIDATOS)) for v in d.VACANTES]
    candidatos = []
    for x in d.CANDIDATOS:
        sig = d.ETAPAS[d.ETAPAS.index(x["etapa"]) + 1] if x["etapa"] in d.ETAPAS[:-1] else None
        candidatos.append(dict(x, vacante=cargo.get(x["vacante_id"], "-"), siguiente=sig))
    embudo = [(et, sum(x["etapa"] == et for x in d.CANDIDATOS)) for et in d.ETAPAS]
    en_proceso = sum(x["etapa"] not in ("Contratado", "Descartado") for x in d.CANDIDATOS)
    kpis = [("Vacantes activas", sum(v["estado"] == "Activa" for v in d.VACANTES)), ("Candidatos en proceso", en_proceso),
            ("Contrataciones", sum(x["etapa"] == "Contratado" for x in d.CANDIDATOS)), ("Candidatos descartados", sum(x["etapa"] == "Descartado" for x in d.CANDIDATOS))]
    return render_template("reclutamiento.html", kpis=kpis, vacantes=vacantes, candidatos=candidatos, embudo=embudo,
                           max_embudo=max([n for _, n in embudo] + [1]), deptos=d.DEPARTAMENTOS, contratos=d.CONTRATOS,
                           activas=[v for v in d.VACANTES if v["estado"] == "Activa"])

@app.route("/reclutamiento/vacante", methods=["POST"])
@solo_rrhh
def vacante_nueva():
    f = request.form
    salario = entero(f.get("salario"), 1, 100_000_000)
    if not texto(f.get("cargo"), 80) or salario is None or f.get("departamento") not in d.DEPARTAMENTOS or f.get("contrato") not in d.CONTRATOS:
        flash("Revisa los datos de la vacante.", "error")
    else:
        d.VACANTES.append({"id": max([v["id"] for v in d.VACANTES], default=0) + 1, "cargo": texto(f["cargo"], 80), "departamento": f["departamento"],
                           "contrato": f["contrato"], "salario": salario, "estado": "Activa", "fecha": date.today().isoformat()})
        aud("vacante_publicada", texto(f["cargo"], 60))
        flash("Vacante publicada.", "ok")
    return redirect(url_for("reclutamiento"))

@app.route("/reclutamiento/vacante/<int:vid>/cerrar", methods=["POST"])
@solo_rrhh
def vacante_cerrar(vid):
    v = next((x for x in d.VACANTES if x["id"] == vid), None) or abort(404)
    v["estado"] = "Cerrada"
    aud("vacante_cerrada", v["cargo"])
    return redirect(url_for("reclutamiento"))

@app.route("/reclutamiento/candidato", methods=["POST"])
@solo_rrhh
def candidato_nuevo():
    f = request.form
    v = next((x for x in d.VACANTES if x["id"] == entero(f.get("vacante_id"), 1, 10**6) and x["estado"] == "Activa"), None)
    if not texto(f.get("nombre"), 80) or not correo_valido(texto(f.get("correo"), 120)) or not v:
        flash("Revisa el nombre, un correo válido y que la vacante esté activa.", "error")
    else:
        d.CANDIDATOS.append({"id": max([x["id"] for x in d.CANDIDATOS], default=0) + 1, "nombre": texto(f["nombre"], 80), "correo": texto(f["correo"], 120),
                             "vacante_id": v["id"], "etapa": "Recibido", "fecha": date.today().isoformat()})
        aud("candidato_registrado", f"{texto(f['nombre'], 60)} -> {v['cargo']}")
        flash("Candidato registrado.", "ok")
    return redirect(url_for("reclutamiento"))

@app.route("/reclutamiento/candidato/<int:cid>/<accion>", methods=["POST"])
@solo_rrhh
def candidato_accion(cid, accion):
    x = next((k for k in d.CANDIDATOS if k["id"] == cid), None) or abort(404)
    if accion not in ("avanzar", "descartar") or x["etapa"] in ("Contratado", "Descartado"):
        abort(400)
    if accion == "descartar":
        x["etapa"] = "Descartado"
    else:
        x["etapa"] = d.ETAPAS[d.ETAPAS.index(x["etapa"]) + 1]
        if x["etapa"] == "Contratado":                            # al contratar, la vacante se cubre y se cierra
            for v in d.VACANTES:
                if v["id"] == x["vacante_id"]:
                    v["estado"] = "Cerrada"
            flash(f"{x['nombre']} fue contratado(a). La vacante se cerró.", "ok")
    aud("candidato_" + accion, f"{x['nombre']} -> {x['etapa']}")
    return redirect(url_for("reclutamiento"))


# ---------- Documentos ----------
def destinatarios(doc):
    return {e["id"] for e in d.EMPLEADOS if d.ROL_BASE.get(e["id"], "empleado") in doc["visible_para"]}

@app.route("/documentos")
@login_requerido
def documentos():
    rol, me = session["rol"], yo()
    filas = []
    for doc in d.DOCUMENTOS:
        if rol not in doc["visible_para"]:
            continue
        dest = destinatarios(doc)
        leyeron = len(doc["lecturas"] & dest)
        filas.append(dict(doc, leido=me["id"] in doc["lecturas"], leyeron=leyeron, total=len(dest), pct=round(100 * leyeron / len(dest)) if dest else 0))
    return render_template("documentos.html", docs=filas, categorias=d.CATEGORIAS_DOC, roles=ROLES)

@app.route("/documentos/publicar", methods=["POST"])
@solo_rrhh
def documento_publicar():
    f = request.form
    enlace = texto(f.get("enlace"), 300)
    visible = [r for r in f.getlist("visible") if r in ROLES]
    if not texto(f.get("nombre"), 100) or f.get("categoria") not in d.CATEGORIAS_DOC or (enlace and not enlace_valido(enlace)):
        flash("Revisa el nombre, la categoría y el enlace (http:// o https://).", "error")
    else:
        d.DOCUMENTOS.append({"id": max([x["id"] for x in d.DOCUMENTOS], default=0) + 1, "nombre": texto(f["nombre"], 100), "categoria": f["categoria"],
                             "descripcion": texto(f.get("descripcion"), 300), "version": texto(f.get("version"), 10) or "1.0", "fecha": date.today().isoformat(),
                             "visible_para": sorted(set(visible) | {"rrhh"}), "obligatorio": f.get("obligatorio") == "on", "enlace": enlace, "lecturas": set()})
        aud("documento_publicado", texto(f["nombre"], 60))
        flash("Documento publicado.", "ok")
    return redirect(url_for("documentos"))

@app.route("/documentos/<int:did>/leido", methods=["POST"])
@login_requerido
def documento_leido(did):
    doc = next((x for x in d.DOCUMENTOS if x["id"] == did), None) or abort(404)
    if session["rol"] not in doc["visible_para"]:
        abort(403)
    doc["lecturas"].add(session["empleado_id"])
    aud("documento_leido", doc["nombre"])
    return redirect(url_for("documentos"))

@app.route("/documentos/<int:did>/retirar", methods=["POST"])
@solo_rrhh
def documento_retirar(did):
    doc = next((x for x in d.DOCUMENTOS if x["id"] == did), None) or abort(404)
    d.DOCUMENTOS.remove(doc)
    aud("documento_retirado", doc["nombre"])
    return redirect(url_for("documentos"))


# ---------- Vacaciones ----------
@app.route("/vacaciones", methods=["GET", "POST"])
@login_requerido
def vacaciones():
    me = yo()
    saldo = d.personal(me["id"])["vacaciones"]
    if request.method == "POST":
        dias, desde = entero(request.form.get("dias"), 1, saldo), texto(request.form.get("desde"), 10)
        try:
            datetime.strptime(desde, "%d/%m/%Y")
            fecha_ok = True
        except ValueError:
            fecha_ok = False
        if dias is None or not fecha_ok:
            flash(f"Indica una fecha dd/mm/aaaa y entre 1 y {saldo} días (tu saldo disponible).", "error")
        else:
            d.SOLICITUDES.append({"id": max([x["id"] for x in d.SOLICITUDES], default=0) + 1, "eid": me["id"], "empleado": me["nombre"],
                                  "desde": desde, "dias": dias, "estado": "Pendiente"})
            flash("Solicitud enviada a RRHH.", "ok")
            return redirect(url_for("vacaciones"))
    ids = {e["id"] for e in empleados_visibles()}
    return render_template("vacaciones.html", lista=[x for x in d.SOLICITUDES if x["eid"] in ids], saldo=saldo)

@app.route("/vacaciones/<int:sid>/<accion>", methods=["POST"])
@solo_rrhh
def vacacion_decidir(sid, accion):
    x = next((k for k in d.SOLICITUDES if k["id"] == sid), None) or abort(404)
    if accion not in ("aprobar", "rechazar") or x["estado"] != "Pendiente":
        abort(400)
    if x["eid"] == session["empleado_id"]:
        flash("No puedes decidir sobre tu propia solicitud; debe hacerlo otra persona de RRHH.", "error")
        return redirect(url_for("vacaciones"))
    if accion == "aprobar":
        p = d.personal(x["eid"])
        if x["dias"] > p["vacaciones"]:
            flash("El empleado ya no tiene saldo suficiente.", "error")
            return redirect(url_for("vacaciones"))
        p["vacaciones"] -= x["dias"]
        x["estado"] = "Aprobada"
    else:
        x["estado"] = "Rechazada"
    aud("vacaciones_" + x["estado"].lower(), x["empleado"])
    return redirect(url_for("vacaciones"))


# ---------- Noticias ----------
@app.route("/noticias", methods=["GET", "POST"])
@login_requerido
def noticias():
    if request.method == "POST":
        if session["rol"] != "rrhh":
            abort(403)
        if texto(request.form.get("titulo"), 100) and texto(request.form.get("texto"), 500):
            d.NOTICIAS.insert(0, {"titulo": texto(request.form["titulo"], 100), "texto": texto(request.form["texto"], 500), "hace": "ahora"})
            aud("anuncio_publicado", texto(request.form["titulo"], 60))
            flash("Anuncio publicado.", "ok")
        return redirect(url_for("noticias"))
    return render_template("noticias.html", noticias=d.NOTICIAS)


# ---------- Nómina ----------
@app.route("/nomina")
@solo_rrhh
def nomina():
    return render_template("nomina.html", periodo=c.periodo(), n=d.NOMINA, tot=c.nomina_totales(), deptos=c.nomina_deptos(),
                           filas=c.nomina_empleados(), novedades=d.NOVEDADES[-8:][::-1], empleados=d.EMPLEADOS)

@app.route("/nomina/novedad", methods=["POST"])
@solo_rrhh
def nomina_novedad():
    f = request.form
    e, valor = buscar_empleado(entero(f.get("eid"), 1, 10**6)), entero(f.get("valor"), 1, 50_000_000)
    if d.NOMINA["estado"] != "Abierta":
        flash("La nómina ya fue procesada. Reábrela para registrar novedades.", "error")
    elif not e or valor is None or f.get("tipo") not in ("Horas extra", "Bonificación"):
        flash("Revisa el empleado, el tipo y un valor entre $1 y $50.000.000.", "error")
    else:
        e["extras" if f["tipo"] == "Horas extra" else "bonos"] = e.get("extras" if f["tipo"] == "Horas extra" else "bonos", 0) + valor
        d.NOVEDADES.append({"empleado": e["nombre"], "tipo": f["tipo"], "valor": valor, "concepto": texto(f.get("concepto"), 100),
                            "por": yo()["nombre"], "fecha": datetime.now().strftime("%d/%m/%Y %H:%M")})
        aud("nomina_novedad", f"{e['nombre']} {f['tipo']} {valor}")
        flash("Novedad registrada.", "ok")
    return redirect(url_for("nomina"))

@app.route("/nomina/estado/<accion>", methods=["POST"])
@solo_rrhh
def nomina_estado(accion):
    n = d.NOMINA
    paso = {"procesar": ("Abierta", "Procesada"), "pagar": ("Procesada", "Pagada"), "reabrir": ("Procesada", "Abierta")}
    if accion not in paso or n["estado"] != paso[accion][0]:
        abort(400)
    if accion == "pagar" and n["por_usuario"] == session["usuario"]:     # doble control: quien procesa no autoriza el pago
        flash("Por seguridad, el pago debe autorizarlo otra persona de RRHH distinta a quien procesó la nómina.", "error")
        return redirect(url_for("nomina"))
    n.update(estado=paso[accion][1], por=yo()["nombre"], por_usuario=session["usuario"], fecha=datetime.now().strftime("%d/%m/%Y %H:%M"))
    aud("nomina_" + accion, c.periodo())
    flash(f"Nómina de {c.periodo()}: {n['estado']}.", "ok")
    return redirect(url_for("nomina"))

@app.route("/mi-nomina")
@login_requerido
def mi_nomina():
    """Desprendible propio: solo disponible cuando RRHH procesó la nómina del período."""
    return render_template("nomina_personal.html", e=yo(), x=c.nomina_empleado(yo()), n=d.NOMINA, periodo=c.periodo())


# ---------- Incapacidades: las solicita el empleado y las decide RRHH ----------
@app.route("/incapacidades", methods=["GET", "POST"])
@login_requerido
def incapacidades():
    me = yo()
    if request.method == "POST":
        f = request.form
        dias, inicio = entero(f.get("dias"), 1, 540), texto(f.get("inicio"), 10)
        try:
            datetime.strptime(inicio, "%d/%m/%Y")
            fecha_ok = True
        except ValueError:
            fecha_ok = False
        if dias is None or not fecha_ok or f.get("tipo") not in d.TIPOS_INCAPACIDAD:
            flash("Revisa los datos: fecha con formato dd/mm/aaaa y entre 1 y 540 días.", "error")
        else:
            entidad = f"{me['arl']} ARL" if f["tipo"] == "Accidente laboral" else me["eps"]
            d.INCAPACIDADES.append({"id": max([i["id"] for i in d.INCAPACIDADES], default=0) + 1, "eid": me["id"], "empleado": me["nombre"],
                                    "tipo": f["tipo"], "inicio": inicio, "dias": dias, "entidad": entidad, "estado": "Pendiente",
                                    "obs": texto(f.get("obs"), 200), "motivo": ""})
            aud("incapacidad_solicitada", f["tipo"])
            flash("Solicitud enviada. RRHH la revisará y verás aquí la decisión.", "ok")
            return redirect(url_for("incapacidades"))
    todas = incapacidades_visibles()
    lista = sorted(todas, key=lambda i: i["estado"] != "Pendiente")
    activas = [i for i in todas if i["estado"] == "Activa"]
    autorizadas = [i for i in todas if i["estado"] in ("Activa", "Cerrada")]
    return render_template("incapacidades.html", lista=lista, activas=len(activas), tipos=d.TIPOS_INCAPACIDAD,
                           conteo={t: sum(i["tipo"] == t for i in activas) for t in d.TIPOS_INCAPACIDAD},
                           prom=round(sum(i["dias"] for i in autorizadas) / len(autorizadas)) if autorizadas else 0,
                           pendientes=sum(i["estado"] == "Pendiente" for i in todas))

@app.route("/incapacidades/<int:iid>/decidir/<accion>", methods=["POST"])
@solo_rrhh
def incapacidad_decidir(iid, accion):
    i = next((x for x in d.INCAPACIDADES if x["id"] == iid), None) or abort(404)
    if accion not in ("autorizar", "rechazar") or i["estado"] != "Pendiente":
        abort(400)
    if i["eid"] == session["empleado_id"]:
        flash("No puedes decidir sobre tu propia solicitud; debe hacerlo otra persona de RRHH.", "error")
        return redirect(url_for("incapacidades"))
    if accion == "autorizar":
        i["estado"] = "Activa"
        if (e := buscar_empleado(i["eid"])):
            e["estado"] = "Incapacidad"
    else:
        i["estado"], i["motivo"] = "Rechazada", texto(request.form.get("motivo"), 200)
    aud("incapacidad_" + i["estado"].lower(), i["empleado"])
    flash(f"Incapacidad de {i['empleado']}: {i['estado'].lower()}.", "ok")
    return redirect(url_for("incapacidades"))

@app.route("/incapacidades/<int:iid>/cerrar", methods=["POST"])
@solo_rrhh
def incapacidad_cerrar(iid):
    i = next((x for x in d.INCAPACIDADES if x["id"] == iid), None) or abort(404)
    if i["estado"] == "Activa":
        i["estado"] = "Cerrada"
        e = buscar_empleado(i["eid"])
        if e and not any(x["eid"] == i["eid"] and x["estado"] == "Activa" for x in d.INCAPACIDADES):
            e["estado"] = "Activo"
        aud("incapacidad_cerrada", i["empleado"])
    return redirect(url_for("incapacidades"))


# ---------- Reportes ----------
REPORTES = {"empleados": ("Listado de empleados", "Cargo, departamento, estado e ingreso (el salario solo lo ve RRHH)."),
            "nomina": ("Nómina del período", "Devengado, deducciones y neto de cada empleado."),
            "banco": ("Archivo de pago bancario", "Documento, nombre y valor neto. Disponible cuando la nómina está procesada."),
            "incapacidades": ("Incapacidades", "Todas las solicitudes con su estado y entidad."),
            "vacaciones": ("Vacaciones", "Solicitudes y su estado."),
            "cursos": ("Cursos y avance", "Programación, inscritos y personas que lo completaron."),
            "reclutamiento": ("Reclutamiento", "Vacantes y candidatos por etapa."),
            "documentos": ("Lectura de documentos", "Porcentaje de lectura por documento.")}

def filas_reporte(tipo):
    if tipo == "empleados":
        sal = session["rol"] == "rrhh"
        return (["ID", "Nombre", "Correo", "Cargo", "Departamento", "Estado", "Ingreso"] + (["Salario"] if sal else []),
                [[e["id"], e["nombre"], e.get("correo", ""), e["cargo"], e["departamento"], e["estado"], e.get("ingreso", "")] + ([e["salario"]] if sal else [])
                 for e in empleados_visibles()])
    if tipo == "nomina":
        return (["Empleado", "Departamento", "Salario base", "Horas extra", "Bonificaciones", "Devengado", "Salud 4%", "Pensión 4%", "Neto"],
                [[x["nombre"], x["departamento"], x["base"], x["extras"], x["bonos"], x["devengado"], x["salud"], x["pension"], x["neto"]] for x in c.nomina_empleados()])
    if tipo == "banco":
        return (["Documento", "Nombre", "Valor neto a pagar"], [[x["cedula"], x["nombre"], x["neto"]] for x in c.nomina_empleados()])
    if tipo == "incapacidades":
        return (["ID", "Empleado", "Tipo", "Inicio", "Días", "Entidad", "Estado", "Observaciones"],
                [[i["id"], i["empleado"], i["tipo"], i["inicio"], i["dias"], i["entidad"], i["estado"], i["motivo"] or i["obs"]] for i in d.INCAPACIDADES])
    if tipo == "vacaciones":
        return (["ID", "Empleado", "Desde", "Días", "Estado"], [[x["id"], x["empleado"], x["desde"], x["dias"], x["estado"]] for x in d.SOLICITUDES])
    if tipo == "cursos":
        return (["Curso", "Modalidad", "Horas", "Estado", "Inicio", "Fin", "Obligatorio", "Inscritos", "Completaron"],
                [[x["nombre"], x["modalidad"], x["horas"], c.curso_estado(x), x["inicio"], x["fin"], "Sí" if x["obligatorio"] else "No",
                  c.inscritos(x["nombre"]), c.completaron(x["nombre"])] for x in d.CURSOS])
    if tipo == "reclutamiento":
        cargo = {v["id"]: v for v in d.VACANTES}
        return (["Vacante", "Departamento", "Estado vacante", "Candidato", "Correo", "Etapa"],
                [[cargo[x["vacante_id"]]["cargo"], cargo[x["vacante_id"]]["departamento"], cargo[x["vacante_id"]]["estado"], x["nombre"], x["correo"], x["etapa"]]
                 for x in d.CANDIDATOS if x["vacante_id"] in cargo])
    filas = []
    for doc in d.DOCUMENTOS:
        dest = destinatarios(doc)
        k = len(doc["lecturas"] & dest)
        filas.append([doc["nombre"], doc["categoria"], doc["version"], "Sí" if doc["obligatorio"] else "No", len(dest), k, f"{round(100 * k / len(dest)) if dest else 0}%"])
    return ["Documento", "Categoría", "Versión", "Obligatorio", "Destinatarios", "Leyeron", "% lectura"], filas

@app.route("/reportes")
@requiere("rrhh", "jefe")
def reportes():
    vis = empleados_visibles()
    por_depto = [(dep, sum(e["departamento"] == dep for e in vis)) for dep in d.DEPARTAMENTOS if any(e["departamento"] == dep for e in vis)]
    estados = [(st, sum(e["estado"] == st for e in vis)) for st in d.ESTADOS]
    descargas = [(t, *REPORTES[t]) for t in (REPORTES if session["rol"] == "rrhh" else ["empleados"])]
    return render_template("reportes.html", por_depto=por_depto, estados=estados, total=len(vis), descargas=descargas,
                           maximo=max([n for _, n in por_depto] + [1]), nomina=c.nomina_totales() if session["rol"] == "rrhh" else None)

@app.route("/reportes/<tipo>.csv")
@requiere("rrhh", "jefe")
def reporte_csv(tipo):
    if tipo not in REPORTES:
        abort(404)
    if tipo != "empleados" and session["rol"] != "rrhh":
        abort(403)
    if tipo == "banco" and d.NOMINA["estado"] == "Abierta":
        flash("Procesa la nómina antes de generar el archivo bancario.", "error")
        return redirect(url_for("reportes"))
    cab, filas = filas_reporte(tipo)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(cab)
    for f in filas:
        w.writerow([limpia_celda(v) for v in f])                  # protege contra inyección de fórmulas en Excel
    aud("reporte_descargado", tipo)
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename={tipo}.csv"})


# ---------- Configuración y seguridad ----------
@app.route("/configuracion", methods=["GET", "POST"])
@login_requerido
def configuracion():
    if request.method == "POST":
        correo, actual, nueva = session["usuario"], request.form.get("actual", ""), request.form.get("nueva", "")[:200]
        user = USUARIOS[correo]
        if not check_password_hash(user["clave"], actual):
            aud("cambio_clave_fallido")
            flash("La contraseña actual no es correcta.", "error")
        elif nueva == actual or not valida_clave(nueva, correo):
            flash("La nueva contraseña debe tener 10+ caracteres con letras, números y signos, ser distinta a la actual y no contener tu usuario.", "error")
        else:
            user["clave"] = generate_password_hash(nueva)
            session["v"] = s.huella(user["clave"])             # esta sesión sigue válida; las demás dejan de serlo
            s.cerrar_sesiones_de(correo, excepto=session["sid"])  # cierra las demás sesiones abiertas con la clave anterior
            aud("cambio_clave")
            flash("Contraseña actualizada. Se cerraron tus otras sesiones abiertas.", "ok")
    return render_template("configuracion.html")

@app.route("/auditoria")
@solo_rrhh
def auditoria():
    ev = list(s.EVENTOS)
    resumen = [("Ingresos correctos", sum(e["accion"] == "login_ok" for e in ev)), ("Intentos fallidos", sum(e["accion"] == "login_fallo" for e in ev)),
               ("Bloqueos", sum(e["accion"] == "login_bloqueado" for e in ev)), ("Accesos denegados", sum(e["accion"] == "acceso_denegado" for e in ev)),
               ("Sesiones activas", "n/d (modo sin estado)" if s.SERVERLESS else len(s.SESIONES))]
    return render_template("auditoria.html", eventos=ev[:100], resumen=resumen)


# ---------- Errores (mensajes genéricos: nunca se muestran detalles internos) ----------
@app.errorhandler(400)
def e400(_):
    return render_template("error.html", msg="La solicitud no es válida o el formulario expiró. Recarga la página e inténtalo de nuevo."), 400

@app.errorhandler(403)
def e403(_):
    aud("acceso_denegado", request.path)
    return render_template("error.html", msg=f"Tu rol ({ROLES.get(session.get('rol'), 'sin sesión')}) no tiene acceso a esta sección."), 403

@app.errorhandler(404)
def e404(_):
    return render_template("error.html", msg="La página que buscas no existe."), 404

@app.errorhandler(413)
def e413(_):
    return render_template("error.html", msg="La solicitud es demasiado grande."), 413

@app.errorhandler(500)
def e500(_):
    return render_template("error.html", msg="Ocurrió un error interno. Inténtalo de nuevo más tarde."), 500

if __name__ == "__main__":
    app.run(debug=False)
