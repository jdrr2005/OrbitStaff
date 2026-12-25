"""datos.py - Datos simulados en memoria (sin base de datos). Toda la información de la
aplicación (indicadores, nómina, clima, cursos...) se calcula a partir de estos 20 empleados."""
import random, unicodedata
from datetime import date, timedelta

HOY = date.today()
def _dia(n): return (HOY + timedelta(days=n)).isoformat()
def _ddmm(n): return (HOY + timedelta(days=n)).strftime("%d/%m/%Y")

DEPARTAMENTOS = ["RRHH", "Producción", "Noticias", "Tecnología", "Administración"]
ESTADOS = ["Activo", "Vacaciones", "Incapacidad"]

# ---------- Los 20 empleados: (id, nombre, cargo, departamento, rol, salario, horas extra $, bonos $) ----------
_PLANTILLA = [
    (1, "Ana García", "Directora de RRHH", "RRHH", "rrhh", 9_500_000, 0, 300_000),
    (2, "Carlos Ruiz", "Jefe de Producción", "Producción", "jefe", 8_200_000, 450_000, 450_000),
    (3, "María López", "Periodista", "Noticias", "empleado", 5_400_000, 220_000, 0),
    (4, "David Torres", "Analista de TI", "Tecnología", "empleado", 6_100_000, 150_000, 0),
    (5, "Laura Martínez", "Coordinadora de Talento", "RRHH", "rrhh", 6_800_000, 0, 200_000),
    (6, "Roberto Silva", "Camarógrafo", "Producción", "empleado", 4_900_000, 380_000, 0),
    (7, "Sofía Ramírez", "Jefa de Noticias", "Noticias", "jefe", 8_000_000, 0, 400_000),
    (8, "Andrés Gómez", "Jefe de Tecnología", "Tecnología", "jefe", 8_500_000, 0, 350_000),
    (9, "Paula Herrera", "Jefa de Administración", "Administración", "jefe", 8_300_000, 0, 300_000),
    (10, "Juan Castro", "Editor de Video", "Producción", "empleado", 4_600_000, 260_000, 0),
    (11, "Daniela Rojas", "Productora de Contenidos", "Producción", "empleado", 5_200_000, 180_000, 0),
    (12, "Felipe Moreno", "Técnico de Sonido", "Producción", "empleado", 4_100_000, 210_000, 0),
    (13, "Camila Vargas", "Presentadora", "Noticias", "empleado", 6_200_000, 0, 250_000),
    (14, "Santiago Peña", "Reportero Gráfico", "Noticias", "empleado", 4_400_000, 190_000, 0),
    (15, "Valentina Cruz", "Periodista", "Noticias", "empleado", 5_000_000, 0, 0),
    (16, "Mateo Ortiz", "Desarrollador Web", "Tecnología", "empleado", 5_800_000, 120_000, 0),
    (17, "Isabella Mendoza", "Contadora", "Administración", "empleado", 5_500_000, 0, 0),
    (18, "Sebastián Díaz", "Auxiliar Administrativo", "Administración", "empleado", 3_000_000, 90_000, 0),
    (19, "Natalia Suárez", "Auxiliar de Nómina", "RRHH", "empleado", 3_200_000, 70_000, 0),
    (20, "Julián Acosta", "Operador de Cámara", "Producción", "empleado", 3_900_000, 230_000, 0),
]
ROL_BASE = {t[0]: t[4] for t in _PLANTILLA}        # rol de cada empleado: rrhh | jefe | empleado

_BARRIOS = ["Chapinero", "Teusaquillo", "Usaquén", "Engativá", "Suba", "Kennedy", "Fontibón", "Barrios Unidos"]
_EPS = ["Sura EPS", "Sanitas", "Nueva EPS", "Compensar EPS", "Salud Total"]
_PENS = ["Protección", "Porvenir", "Colfondos", "Colpensiones"]
_CAJAS = ["Compensar", "Colsubsidio", "Cafam"]
_EMERG = ["Marta Gómez (Madre)", "Pedro Rojas (Padre)", "Lucía Díaz (Pareja)", "Jorge Castro (Hermano)"]
_ESTADO_FIJO = {3: "Incapacidad", 12: "Incapacidad", 15: "Incapacidad", 6: "Vacaciones"}
_NUEVOS = {17, 18, 19, 20}                          # ingresaron en los últimos 60 días

def _usuario(nombre):                               # "Ana García" -> "agarcia"
    p = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower().split()
    return p[0][0] + p[1]

def _empleado(t):
    i, nombre, cargo, depto, _rol, sal, ext, bon = t
    r = random.Random(1000 + i)
    return {"id": i, "nombre": nombre, "cargo": cargo, "departamento": depto,
            "estado": _ESTADO_FIJO.get(i, "Activo"), "correo": f"{_usuario(nombre)}@orbitstaff.red",
            "cedula": f"{r.randint(10, 99)}.{r.randint(100, 999)}.{r.randint(100, 999)}",
            "nacimiento": f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/{r.randint(1972, 1999)}",
            "estado_civil": r.choice(["Soltero(a)", "Casado(a)", "Unión libre"]),
            "telefono": f"3{r.randint(10, 21)}-555-{r.randint(1000, 9999)}",
            "direccion": f"Calle {r.randint(20, 140)} #{r.randint(5, 60)}-{r.randint(1, 99)}, {r.choice(_BARRIOS)}, Bogotá",
            "estrato": r.randint(2, 5),
            "tallas": {"camisa": r.choice(["S", "M", "L"]), "pantalon": r.choice([8, 10, 30, 32, 34]), "zapatos": r.randint(36, 43)},
            "emergencia": f"{r.choice(_EMERG)} - 31{r.randint(5, 9)}-555-{r.randint(1000, 9999)}",
            "eps": r.choice(_EPS), "pension": r.choice(_PENS), "arl": "Positiva", "caja": r.choice(_CAJAS),
            "salario": sal, "extras": ext, "bonos": bon,
            "ingreso": _dia(-r.randint(10, 60) if i in _NUEVOS else -r.randint(200, 2500))}

EMPLEADOS = [_empleado(t) for t in _PLANTILLA]
EMPLEADOS[0].update(cedula="52.123.456", nacimiento="14/03/1985", estado_civil="Casada", telefono="310-555-0123",
                    direccion="Calle 85 #15-23, Chapinero, Bogotá", estrato=4, tallas={"camisa": "M", "pantalon": 10, "zapatos": 37},
                    emergencia="Luis García (Esposo) - 315-555-0124", eps="Sura EPS", pension="Protección", caja="Compensar")
assert len(EMPLEADOS) == 20 and len({e["correo"] for e in EMPLEADOS}) == 20

# ---------- Cursos: RRHH los publica y programa su disponibilidad (inicio / fin) ----------
CURSO_SST = "Seguridad y Salud en el Trabajo"
def _curso(i, nombre, desc, mod, horas, ini, fin, obligatorio=False):
    return {"id": i, "nombre": nombre, "descripcion": desc, "modalidad": mod, "horas": horas, "obligatorio": obligatorio,
            "enlace": f"https://campus.orbitstaff.red/cursos/{i}", "inicio": _dia(ini), "fin": _dia(fin), "pausado": False}
CURSOS = [
    _curso(1, "Liderazgo", "Desarrollo de habilidades directivas y gestión de equipos", "Presencial", 40, -30, 60),
    _curso(2, "Evaluaciones de Desempeño", "Metodologías de evaluación y feedback constructivo", "Virtual", 20, 15, 45),
    _curso(3, "Comunicación Asertiva", "Comunicación efectiva y resolución de conflictos", "Virtual", 24, -20, 40),
    _curso(4, "Competencias Digitales", "Herramientas tecnológicas y transformación digital", "Virtual", 28, -10, 80),
    _curso(5, "Trabajo en Equipo", "Colaboración efectiva y dinámicas de grupo", "Mixto", 16, -45, 30),
    _curso(6, "Gestión por Objetivos", "Planificación estratégica y seguimiento de metas", "Mixto", 36, -60, 20),
    _curso(7, CURSO_SST, "Prevención de riesgos laborales y protocolos de seguridad", "Presencial", 32, -90, 120, True),
    _curso(8, "Desarrollo Personal", "Crecimiento profesional y plan de carrera", "Presencial", 24, -120, -10),
]
MODALIDADES = ["Virtual", "Presencial", "Mixto"]

# ---------- Datos personales por empleado (saldo de vacaciones, evaluaciones, cursos, clima...) ----------
PROGRAMAS_BIENESTAR = [("Yoga y Meditación", "Martes y jueves 6:00 PM"), ("Aqua Aeróbicos", "Lunes y miércoles 7:00 AM"),
                       ("Nutrición Saludable", "Talleres mensuales")]
NIVELES_CLIMA = ["Muy satisfecho", "Satisfecho", "Neutral", "Insatisfecho"]
FALENCIAS_TIPOS = ["Comunicación interna", "Herramientas tecnológicas", "Carga de trabajo"]
_EVALS = ["Autoevaluación anual", "Evaluación semestral", "Evaluación de competencias", "Feedback de equipo"]

def _personal(i):
    r = random.Random(5000 + i)
    otros = r.sample([c["nombre"] for c in CURSOS if c["nombre"] not in (CURSO_SST, "Evaluaciones de Desempeño")], r.choice([0, 1, 2]))
    return {"vacaciones": r.randint(4, 20), "eval_pendientes": r.sample(_EVALS, r.choice([0, 1, 1, 2])),
            "capacitaciones": [(CURSO_SST, r.choice([40, 60, 80, 100]))] + [(n, r.choice([10, 25, 50, 75, 100])) for n in otros],
            "clima": r.choices(NIVELES_CLIMA, weights=[4, 8, 6, 2])[0], "falencias": r.sample(FALENCIAS_TIPOS, r.choice([0, 1, 1, 2])),
            "programas": r.sample([p[0] for p in PROGRAMAS_BIENESTAR], r.choice([0, 1, 2]))}
PERSONAL = {e["id"]: _personal(e["id"]) for e in EMPLEADOS}

def personal(eid):
    return PERSONAL.setdefault(eid, {"vacaciones": 15, "eval_pendientes": [], "capacitaciones": [],
                                     "clima": None, "falencias": [], "programas": []})

# ---------- Vacaciones ----------
SOLICITUDES = [
    {"id": 1, "eid": 6, "empleado": "Roberto Silva", "desde": _ddmm(-5), "dias": 5, "estado": "Aprobada"},
    {"id": 2, "eid": 4, "empleado": "David Torres", "desde": _ddmm(30), "dias": 3, "estado": "Pendiente"},
    {"id": 3, "eid": 5, "empleado": "Laura Martínez", "desde": _ddmm(45), "dias": 4, "estado": "Pendiente"},
    {"id": 4, "eid": 2, "empleado": "Carlos Ruiz", "desde": _ddmm(50), "dias": 4, "estado": "Pendiente"},
    {"id": 5, "eid": 16, "empleado": "Mateo Ortiz", "desde": _ddmm(20), "dias": 4, "estado": "Pendiente"},
]

# ---------- Incapacidades: Pendiente -> Activa (autorizada por RRHH) -> Cerrada | Rechazada ----------
def _e(i): return EMPLEADOS[i - 1]
TIPOS_INCAPACIDAD = ["Enfermedad general", "Accidente laboral", "Maternidad/Paternidad"]
INCAPACIDADES = [
    {"id": 1, "eid": 3, "empleado": "María López", "tipo": "Enfermedad general", "inicio": _ddmm(-4), "dias": 7, "entidad": _e(3)["eps"], "estado": "Activa", "obs": "", "motivo": ""},
    {"id": 2, "eid": 12, "empleado": "Felipe Moreno", "tipo": "Accidente laboral", "inicio": _ddmm(-9), "dias": 21, "entidad": "Positiva ARL", "estado": "Activa", "obs": "", "motivo": ""},
    {"id": 3, "eid": 15, "empleado": "Valentina Cruz", "tipo": "Maternidad/Paternidad", "inicio": _ddmm(-30), "dias": 126, "entidad": _e(15)["eps"], "estado": "Activa", "obs": "", "motivo": ""},
    {"id": 4, "eid": 4, "empleado": "David Torres", "tipo": "Enfermedad general", "inicio": _ddmm(-1), "dias": 3, "entidad": _e(4)["eps"], "estado": "Pendiente", "obs": "Control médico", "motivo": ""},
]

# ---------- Dotación y bonos por empleado ----------
_KIT = {"Producción": (["Uniforme operativo", "Botas de seguridad", "Casco protector"], ["Arnés de seguridad", "Gafas de protección", "Guantes dieléctricos"], 450_000),
        "Noticias": (["Chaqueta institucional", "Credencial de prensa"], ["Kit ergonómico"], 250_000),
        "Tecnología": (["Uniforme administrativo", "Kit ergonómico"], ["Protector auditivo"], 200_000),
        "Administración": (["Uniforme administrativo", "Zapatos de seguridad"], ["Kit ergonómico", "Protector auditivo"], 300_000),
        "RRHH": (["Uniforme administrativo", "Zapatos de seguridad"], ["Kit ergonómico", "Protector auditivo"], 300_000)}
HISTORIAL = {e["id"]: {"dotacion": _KIT[e["departamento"]][0], "sst": _KIT[e["departamento"]][1],
                       "bono": _KIT[e["departamento"]][2], "fecha": _ddmm(-random.Random(e["id"]).randint(20, 300))} for e in EMPLEADOS}

# ---------- Reclutamiento y selección ----------
CONTRATOS = ["Término indefinido", "Término fijo", "Obra o labor", "Prestación de servicios"]
ETAPAS = ["Recibido", "Preselección", "Entrevista", "Prueba técnica", "Oferta", "Contratado"]
VACANTES = [
    {"id": 1, "cargo": "Periodista Senior", "departamento": "Noticias", "contrato": "Término indefinido", "salario": 6_500_000, "estado": "Activa", "fecha": _dia(-12)},
    {"id": 2, "cargo": "Técnico de Sonido", "departamento": "Producción", "contrato": "Término fijo", "salario": 4_200_000, "estado": "Activa", "fecha": _dia(-20)},
    {"id": 3, "cargo": "Editor de Video", "departamento": "Producción", "contrato": "Obra o labor", "salario": 4_800_000, "estado": "Activa", "fecha": _dia(-6)},
    {"id": 4, "cargo": "Analista de Datos", "departamento": "Tecnología", "contrato": "Término indefinido", "salario": 6_000_000, "estado": "Cerrada", "fecha": _dia(-60)},
]
CANDIDATOS = [
    {"id": i, "nombre": n, "correo": c, "vacante_id": v, "etapa": et, "fecha": _dia(-k)} for i, (n, c, v, et, k) in enumerate([
        ("Luisa Fernanda Prieto", "luisa.prieto@correo.com", 1, "Entrevista", 9), ("Camilo Andrés Salazar", "camilo.salazar@correo.com", 1, "Preselección", 8),
        ("Mónica Beltrán", "monica.beltran@correo.com", 1, "Recibido", 3), ("Esteban Quintero", "esteban.quintero@correo.com", 2, "Prueba técnica", 14),
        ("Karen Duarte", "karen.duarte@correo.com", 2, "Entrevista", 11), ("Héctor Montoya", "hector.montoya@correo.com", 2, "Descartado", 15),
        ("Alejandra Pardo", "alejandra.pardo@correo.com", 3, "Recibido", 2), ("Ricardo Becerra", "ricardo.becerra@correo.com", 3, "Preselección", 4),
        ("Tatiana Osorio", "tatiana.osorio@correo.com", 3, "Oferta", 5), ("Óscar Navarro", "oscar.navarro@correo.com", 4, "Contratado", 40),
        ("Diana Marcela Lara", "diana.lara@correo.com", 4, "Descartado", 45)], start=1)]

# ---------- Documentos (RRHH publica; el empleado confirma la lectura de los obligatorios) ----------
CATEGORIAS_DOC = ["Normativa", "Políticas", "Manuales", "Formatos"]
_r = random.Random(77)
def _lect(k): return set(_r.sample(range(1, 21), k))
def _doc(i, nombre, cat, desc, ver, dias, visible, obligatorio, lecturas):
    return {"id": i, "nombre": nombre, "categoria": cat, "descripcion": desc, "version": ver, "fecha": _dia(dias),
            "visible_para": visible, "obligatorio": obligatorio, "enlace": f"https://campus.orbitstaff.red/documentos/{i}", "lecturas": lecturas}
_TODOS = ["rrhh", "jefe", "empleado"]
DOCUMENTOS = [
    _doc(1, "Reglamento Interno de Trabajo", "Normativa", "Derechos, deberes y régimen disciplinario.", "3.1", -120, _TODOS, True, _lect(15)),
    _doc(2, "Política de Protección de Datos Personales", "Normativa", "Tratamiento de datos según la Ley 1581 de 2012.", "2.0", -90, _TODOS, True, _lect(12)),
    _doc(3, "Política de Trabajo Remoto", "Políticas", "Horarios flexibles y condiciones del trabajo remoto.", "1.2", -30, _TODOS, True, _lect(8)),
    _doc(4, "Manual de Bienvenida", "Manuales", "Guía para nuevos colaboradores.", "1.0", -200, _TODOS, False, set()),
    _doc(5, "Formato de Solicitud de Vacaciones", "Formatos", "Formato de respaldo para solicitar vacaciones.", "1.1", -150, _TODOS, False, set()),
    _doc(6, "Manual de Evaluación de Desempeño", "Manuales", "Metodología para evaluar a los equipos.", "2.3", -60, ["rrhh", "jefe"], False, set()),
    _doc(7, "Guía de Liquidación de Nómina", "Manuales", "Procedimiento interno de liquidación y pagos.", "1.4", -45, ["rrhh"], False, set()),
]

# ---------- Noticias y nómina ----------
NOTICIAS = [
    {"titulo": "Nueva política de trabajo remoto", "texto": "Se actualizó la política para incluir mayor flexibilidad en los horarios.", "hace": "2 días"},
    {"titulo": "Celebración aniversario RCN", "texto": "Únete a la celebración del 65° aniversario el próximo viernes.", "hace": "1 semana"},
]
NOVEDADES = []        # horas extra y bonificaciones registradas en el período
NOMINA = {"estado": "Abierta", "por": "", "por_usuario": "", "fecha": ""}   # Abierta -> Procesada -> Pagada
