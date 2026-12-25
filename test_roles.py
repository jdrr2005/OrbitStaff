"""test_roles.py - Pruebas automáticas de permisos, datos y seguridad.   Ejecutar:  python test_roles.py"""
from datetime import date, timedelta
from werkzeug.security import generate_password_hash
import calculos as c
import datos as d
import seguridad
import usuarios
from app import app

app.config["TESTING"] = True
assert all(v["clave"].startswith(("scrypt:", "pbkdf2:")) for v in usuarios.USUARIOS.values()), "usuarios.py debe guardar solo hashes"
PW = "Prueba#Segura2025"
for u in usuarios.USUARIOS.values():                      # contraseña conocida solo para las pruebas
    u["clave"] = generate_password_hash(PW)

def post(cli, url, data=None):
    with cli.session_transaction() as ses:
        tok = ses.setdefault("csrf", "t" * 32)
    return cli.post(url, data=dict(data or {}, csrf_token=tok))

def entrar(usuario):
    cli = app.test_client()
    r = post(cli, "/login", {"usuario": f"{usuario}@orbitstaff.red", "clave": PW})
    assert r.status_code == 302, (usuario, r.status_code)
    return cli

def pagina(cli, ruta): return cli.get(ruta).get_data(as_text=True)
def codigo(cli, ruta, esperado, metodo="get"):
    r = post(cli, ruta) if metodo == "post" else cli.get(ruta)
    assert r.status_code == esperado, f"{ruta}: se esperaba {esperado} y fue {r.status_code}"
def iso(n): return (date.today() + timedelta(days=n)).isoformat()

# ===== 1. Datos: 20 empleados, 20 usuarios @orbitstaff.red, todo calculado =====
assert len(d.EMPLEADOS) == 20 and len(usuarios.USUARIOS) == 20
assert all(k.endswith("@orbitstaff.red") for k in usuarios.USUARIOS)
assert sum(v["rol"] == "rrhh" for v in usuarios.USUARIOS.values()) == 2
login_html = app.test_client().get("/login").get_data(as_text=True)
assert "Usuarios de prueba" not in login_html and "agarcia" not in login_html and "Contraseña:" not in login_html
assert c.nomina_totales()["empleados"] == 20 and sum(v["empleados"] for v in c.nomina_deptos()) == 20
assert sum(p for _, p, _ in c.clima()) in range(98, 103)

ana, laura, carlos, maria, david = (entrar(u) for u in ("agarcia", "lmartinez", "cruiz", "mlopez", "dtorres"))
pag = pagina(ana, "/")
assert "Total empleados</small><b>20</b>" in pag and "$121.400.000" in pag
post(ana, "/empleados/nuevo", {"nombre": "<script>alert(1)</script>", "cargo": "Prueba", "departamento": "RRHH", "estado": "Activo", "salario": "1000000"})
assert c.total_empleados() == 21 and "Total empleados</small><b>21</b>" in pagina(ana, "/")     # los cálculos siguen al número de empleados
lista = pagina(ana, "/empleados")
assert "<script>alert(1)</script>" not in lista and "&lt;script&gt;" in lista                  # salida escapada (XSS)
post(ana, "/empleados/21/eliminar")
post(ana, "/empleados/nuevo", {"nombre": '=HYPERLINK("http://x")', "cargo": "Prueba", "departamento": "RRHH", "estado": "Activo", "salario": "1"})
assert "'=HYPERLINK" in pagina(ana, "/reportes/empleados.csv")                                   # inyección de fórmulas neutralizada
post(ana, "/empleados/21/eliminar")
assert c.total_empleados() == 20

# ===== 2. Permisos por rol =====
for r in ["/", "/modulos", "/cursos", "/empleados", "/empleados/3", "/empleados/nuevo", "/reclutamiento", "/documentos", "/vacaciones", "/reportes", "/nomina",
          "/incapacidades", "/noticias", "/configuracion", "/auditoria", "/modulos/evaluaciones", "/modulos/bienestar", "/modulos/seguridad", "/modulos/historial",
          "/mi-nomina", "/perfil", "/reportes/nomina.csv", "/reportes/incapacidades.csv", "/reportes/vacaciones.csv", "/reportes/cursos.csv",
          "/reportes/reclutamiento.csv", "/reportes/documentos.csv", "/reportes/empleados.csv"]:
    codigo(ana, r, 200)
for m in ("reclutamiento", "capacitacion", "documentos", "compensacion", "empleados"):
    codigo(ana, f"/modulos/{m}", 302)
codigo(ana, "/reportes/banco.csv", 302)                                                          # nómina aún abierta
for r in ["/", "/modulos/evaluaciones", "/cursos", "/empleados", "/empleados/6", "/documentos", "/vacaciones", "/reportes", "/reportes/empleados.csv",
          "/mi-nomina", "/incapacidades", "/noticias"]:
    codigo(carlos, r, 200)
for r in ["/empleados/1", "/empleados/3", "/empleados/nuevo", "/empleados/6/editar", "/nomina", "/reclutamiento", "/auditoria", "/modulos/historial",
          "/reportes/nomina.csv", "/reportes/incapacidades.csv"]:
    codigo(carlos, r, 403)
eq = pagina(carlos, "/empleados")
assert "Roberto Silva" in eq and "Ana García" not in eq and "Salario" not in pagina(carlos, "/reportes/empleados.csv")
assert "Salario" in pagina(ana, "/reportes/empleados.csv") and "Salario" not in pagina(carlos, "/empleados/6") and "Salario" in pagina(ana, "/empleados/6")
for r in ["/", "/perfil", "/empleados/3", "/cursos", "/documentos", "/vacaciones", "/mi-nomina", "/incapacidades", "/noticias", "/configuracion", "/modulos/bienestar"]:
    codigo(maria, r, 200)
for r in ["/empleados", "/empleados/4", "/reportes", "/reportes/empleados.csv", "/nomina", "/reclutamiento", "/auditoria", "/modulos/evaluaciones", "/empleados/nuevo"]:
    codigo(maria, r, 403)
for r in ["/cursos", "/reclutamiento/vacante", "/documentos/publicar", "/nomina/estado/procesar", "/noticias", "/empleados/4/eliminar"]:
    codigo(maria, r, 403, "post")
assert "Mi panel" in pagina(maria, "/") and "Panel de mi equipo" in pagina(carlos, "/")

# ===== 3. Cursos: RRHH los programa =====
curso = {"nombre": "Prueba Excel", "descripcion": "x", "modalidad": "Virtual", "horas": "10", "enlace": "https://campus.orbitstaff.red/cursos/prueba"}
n = len(d.CURSOS)
post(ana, "/cursos", dict(curso, inicio=iso(5), fin=iso(1)))                                      # fin anterior al inicio
post(ana, "/cursos", dict(curso, inicio=iso(5), fin=iso(15), enlace="javascript:alert(1)"))       # enlace peligroso
assert len(d.CURSOS) == n
post(ana, "/cursos", dict(curso, inicio=iso(10), fin=iso(20)))
cid = d.CURSOS[-1]["id"]
assert c.curso_estado(d.CURSOS[-1]) == "Programado" and "Prueba Excel" in pagina(david, "/cursos") and curso["enlace"] not in pagina(david, "/cursos")
post(ana, f"/cursos/{cid}/programar", {"inicio": iso(-1), "fin": iso(5)})
assert c.curso_estado(d.CURSOS[-1]) == "Disponible" and curso["enlace"] in pagina(david, "/cursos")
post(ana, f"/cursos/{cid}/pausar")
assert "Prueba Excel" not in pagina(david, "/cursos") and "Pausado" in pagina(ana, "/cursos")
post(ana, f"/cursos/{cid}/pausar")
post(ana, f"/cursos/{cid}/programar", {"inicio": iso(-20), "fin": iso(-2)})
assert c.curso_estado(d.CURSOS[-1]) == "Finalizado" and curso["enlace"] not in pagina(david, "/cursos")
for quien in (david, carlos):
    for ruta in (f"/cursos/{cid}/programar", f"/cursos/{cid}/pausar", f"/cursos/{cid}/retirar"):
        codigo(quien, ruta, 403, "post")
post(ana, f"/cursos/{cid}/retirar")
assert len(d.CURSOS) == n

# ===== 4. Reclutamiento =====
post(ana, "/reclutamiento/vacante", {"cargo": "Diseñador", "departamento": "Noticias", "contrato": "Término fijo", "salario": "4000000"})
vac = d.VACANTES[-1]
post(ana, "/reclutamiento/candidato", {"nombre": "Pepito Pérez", "correo": "no-es-correo", "vacante_id": vac["id"]})
assert d.CANDIDATOS[-1]["nombre"] != "Pepito Pérez"
post(ana, "/reclutamiento/candidato", {"nombre": "Pepito Pérez", "correo": "pepito@correo.com", "vacante_id": vac["id"]})
cand = d.CANDIDATOS[-1]
for _ in range(5):
    post(ana, f"/reclutamiento/candidato/{cand['id']}/avanzar")
assert cand["etapa"] == "Contratado" and vac["estado"] == "Cerrada"
codigo(ana, f"/reclutamiento/candidato/{cand['id']}/avanzar", 400, "post")

# ===== 5. Documentos =====
post(ana, "/documentos/publicar", {"nombre": "Doc Interno", "categoria": "Manuales", "visible": ["jefe"], "obligatorio": "on", "enlace": "ftp://malo"})
assert all(x["nombre"] != "Doc Interno" for x in d.DOCUMENTOS)
post(ana, "/documentos/publicar", {"nombre": "Doc Interno", "categoria": "Manuales", "visible": ["jefe"], "obligatorio": "on"})
doc = d.DOCUMENTOS[-1]
assert "Doc Interno" not in pagina(david, "/documentos") and "Doc Interno" in pagina(carlos, "/documentos")
codigo(david, f"/documentos/{doc['id']}/leido", 403, "post")
post(carlos, f"/documentos/{doc['id']}/leido")
assert "1 de 6" in pagina(ana, "/documentos")
post(ana, f"/documentos/{doc['id']}/retirar")

# ===== 6. Vacaciones =====
saldo = d.personal(4)["vacaciones"]
post(david, "/vacaciones", {"desde": "2026-01-15", "dias": "2"})
post(david, "/vacaciones", {"desde": "15/01/2026", "dias": str(saldo + 1)})
assert all(x["estado"] != "Pendiente" or x["id"] <= 5 for x in d.SOLICITUDES)
post(david, "/vacaciones", {"desde": "15/01/2026", "dias": "2"})
sol = d.SOLICITUDES[-1]
codigo(carlos, f"/vacaciones/{sol['id']}/aprobar", 403, "post")
post(ana, f"/vacaciones/{sol['id']}/aprobar")
assert sol["estado"] == "Aprobada" and d.personal(4)["vacaciones"] == saldo - 2
post(ana, "/vacaciones", {"desde": "20/01/2026", "dias": "1"})
propia = d.SOLICITUDES[-1]
post(ana, f"/vacaciones/{propia['id']}/aprobar")
assert propia["estado"] == "Pendiente"                                                           # no decide la suya
post(laura, f"/vacaciones/{propia['id']}/aprobar")
assert propia["estado"] == "Aprobada"

# ===== 7. Incapacidades =====
inc = lambda i: next(x for x in d.INCAPACIDADES if x["id"] == i)
post(maria, "/incapacidades", {"tipo": "Enfermedad general", "inicio": "31/02/2026", "dias": "2"})
assert len(d.INCAPACIDADES) == 4
post(david, "/incapacidades", {"tipo": "Enfermedad general", "inicio": "05/01/2026", "dias": "2", "obs": "Control"})
nueva = d.INCAPACIDADES[-1]
assert nueva["estado"] == "Pendiente" and nueva["eid"] == 4
for quien in (david, carlos):
    codigo(quien, f"/incapacidades/{nueva['id']}/decidir/autorizar", 403, "post")
post(ana, f"/incapacidades/{nueva['id']}/decidir/rechazar", {"motivo": "Falta soporte"})
assert nueva["estado"] == "Rechazada" and nueva["motivo"] == "Falta soporte"
post(ana, "/incapacidades/4/decidir/autorizar")
assert inc(4)["estado"] == "Activa" and d.EMPLEADOS[3]["estado"] == "Incapacidad"
post(ana, "/incapacidades/4/cerrar")
assert inc(4)["estado"] == "Cerrada" and d.EMPLEADOS[3]["estado"] == "Activo"
post(ana, "/incapacidades", {"tipo": "Enfermedad general", "inicio": "10/01/2026", "dias": "1"})
mia = d.INCAPACIDADES[-1]
post(ana, f"/incapacidades/{mia['id']}/decidir/autorizar")
assert mia["estado"] == "Pendiente"
post(laura, f"/incapacidades/{mia['id']}/decidir/autorizar")
assert mia["estado"] == "Activa"
assert "Felipe Moreno" not in pagina(david, "/incapacidades")                                    # el empleado ve solo lo suyo

# ===== 8. Nómina: novedades, procesar, doble control, desprendible =====
assert d.NOMINA["estado"] == "Abierta" and "estará disponible" in pagina(david, "/mi-nomina")
antes = c.nomina_totales()["extras"]
post(ana, "/nomina/novedad", {"eid": "4", "tipo": "Horas extra", "valor": "0"})
assert c.nomina_totales()["extras"] == antes
post(ana, "/nomina/novedad", {"eid": "4", "tipo": "Horas extra", "valor": "100000", "concepto": "Cierre de edición"})
assert c.nomina_totales()["extras"] == antes + 100000
post(ana, "/nomina/estado/procesar")
assert d.NOMINA["estado"] == "Procesada"
post(ana, "/nomina/novedad", {"eid": "4", "tipo": "Horas extra", "valor": "5"})
assert c.nomina_totales()["extras"] == antes + 100000                                             # nómina bloqueada
assert "Valor neto" in pagina(ana, "/reportes/banco.csv") and "Neto a pagar" in pagina(david, "/mi-nomina")
post(ana, "/nomina/estado/pagar")
assert d.NOMINA["estado"] == "Procesada"                                                          # quien procesa no autoriza el pago
post(laura, "/nomina/estado/pagar")
assert d.NOMINA["estado"] == "Pagada"
codigo(ana, "/nomina/estado/reabrir", 400, "post")

# ===== 9. Seguridad =====
assert app.test_client().post("/login", data={"usuario": "x@orbitstaff.red", "clave": "y"}).status_code == 400   # login sin CSRF
assert david.post("/vacaciones", data={"desde": "01/01/2026", "dias": "1"}).status_code == 400
assert david.post("/vacaciones", data={"desde": "01/01/2026", "dias": "1", "csrf_token": "falso"}).status_code == 400
r = app.test_client().get("/login")
for h in ("Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy", "Cache-Control"):
    assert h in r.headers, h
assert "default-src 'self'" in r.headers["Content-Security-Policy"] and r.headers["X-Frame-Options"] == "DENY"
cookie = app.test_client().get("/login").headers.get("Set-Cookie", "")
assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
seguridad.reiniciar_limites()
cli = app.test_client()
assert post(cli, "/login", {"usuario": "agarcia", "clave": PW}).status_code == 401                # exige el correo completo
for _ in range(5):
    assert post(cli, "/login", {"usuario": "pherrera@orbitstaff.red", "clave": "incorrecta"}).status_code == 401
assert post(cli, "/login", {"usuario": "pherrera@orbitstaff.red", "clave": PW}).status_code == 429   # bloqueo aunque acierte
seguridad.reiniciar_limites()
assert post(cli, "/login", {"usuario": "pherrera@orbitstaff.red", "clave": PW}).status_code == 302
x = entrar("jcastro")                                                                              # logout y reutilización de cookie
with x.session_transaction() as ses:
    copia = dict(ses)
assert x.get("/logout").status_code == 405
post(x, "/logout")
y = app.test_client()
with y.session_transaction() as ses:
    ses.update(copia)
if not seguridad.SERVERLESS:                          # en modo sin estado una cookie robada no se puede revocar desde el servidor
    assert y.get("/").status_code == 302
z = entrar("fmoreno")                                                                              # inactividad
with z.session_transaction() as ses:
    sid = ses["sid"]
if seguridad.SERVERLESS:
    with z.session_transaction() as ses:
        ses["ultimo"] -= seguridad.INACTIVIDAD + 5
else:
    seguridad.SESIONES[sid]["ultimo"] -= seguridad.INACTIVIDAD + 5
assert z.get("/").status_code == 302
if seguridad.SERVERLESS:                              # simula otra instancia de Vercel: sin memoria compartida la sesión sigue válida
    seguridad.SESIONES.clear()
    for ruta in ("/", "/modulos", "/cursos", "/documentos", "/empleados"):
        assert ana.get(ruta).status_code == 200, ruta
a1, a2 = entrar("sdiaz"), entrar("sdiaz")                                                          # cambio de clave
for mala in ("corta1!", PW, "sdiaz#Clave2025"):
    post(a1, "/configuracion", {"actual": PW, "nueva": mala})
    assert usuarios.USUARIOS["sdiaz@orbitstaff.red"]["clave"] and a2.get("/").status_code == 200
post(a1, "/configuracion", {"actual": PW, "nueva": "Nueva#Clave2025x"})
assert a1.get("/").status_code == 200 and a2.get("/").status_code == 302
acciones = {e["accion"] for e in seguridad.EVENTOS}
assert {"login_ok", "login_fallo", "login_bloqueado", "acceso_denegado", "csrf_invalido", "cambio_clave", "nomina_procesar"} <= acciones
assert "login_fallo" in pagina(ana, "/auditoria")
jul = entrar("jacosta")                                                                            # al eliminar a alguien, pierde el acceso
post(ana, "/empleados/20/eliminar")
assert "jacosta@orbitstaff.red" not in usuarios.USUARIOS and jul.get("/").status_code == 302
print("OK: datos de 20 empleados, permisos por rol y mecanismos de seguridad verificados")
