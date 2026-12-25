"""modulos_def.py - Contenido de los módulos de RRHH, calculado con los datos registrados."""
import datos as d
import calculos as c
from utils import cop

def construir_modulos():
    b, h = c.bienestar(), c.historial_totales()
    accidentes = sum(i["tipo"] == "Accidente laboral" and i["estado"] == "Activa" for i in d.INCAPACIDADES)
    return {
        "reclutamiento": {"titulo": "Reclutamiento y selección", "desc": "Vacantes, candidatos y contratación", "enlace": "reclutamiento", "kpis": [], "secciones": []},
        "empleados": {"titulo": "Empleados", "desc": "Directorio completo", "enlace": "empleados", "kpis": [], "secciones": []},
        "evaluaciones": {"titulo": "Evaluaciones de desempeño y bienestar", "desc": "Clima y desempeño laboral",
            "kpis": [(n, f"{p}% ({k} emp.)") for n, p, k in c.clima()],
            "secciones": [("Principales falencias identificadas", [(n, t, nivel) for n, nivel, t in c.falencias()])]},
        "capacitacion": {"titulo": "Capacitación y desarrollo", "desc": "Cursos programados por RRHH", "enlace": "cursos", "kpis": [], "secciones": []},
        "bienestar": {"titulo": "Bienestar integral", "desc": "Integral y personalizado",
            "kpis": [("Satisfacción", f"{b['satisfaccion']}%"), ("Actividades", b["actividades"]), ("Participación", f"{b['participacion']}%")],
            "secciones": [("Programas activos", [(n, f"{hr} · {c.inscritos_programa(n)} inscritos", "Activo") for n, hr in d.PROGRAMAS_BIENESTAR])]},
        "documentos": {"titulo": "Documentos", "desc": "Centro de recursos", "enlace": "documentos", "kpis": [], "secciones": []},
        "compensacion": {"titulo": "Compensación", "desc": "Gestión salarial", "enlace": "nomina", "kpis": [], "secciones": []},
        "seguridad": {"titulo": "Seguridad y salud en el trabajo", "desc": "Salud en el trabajo",
            "kpis": [("Accidentes laborales activos", accidentes), ("Cumplimiento curso SST", f"{c.sst_cumplimiento()}%")], "secciones": []},
        "historial": {"titulo": "Historial de dotaciones y bonos", "desc": "Completo de empleados",
            "kpis": [("Dotaciones entregadas", h["dotaciones"]), ("Elementos SST", h["sst"]), ("Bonos pagados", cop(h["bonos"]))],
            "secciones": [(e["nombre"], [("Dotación", ", ".join(x["dotacion"]), "Entregado"), ("SST", ", ".join(x["sst"]), "Activo"),
                                         ("Bono", cop(x["bono"]), "Pagado " + x["fecha"])])
                          for e in d.EMPLEADOS if (x := d.HISTORIAL.get(e["id"]))]},
    }

MODULOS_POR_ROL = {
    "rrhh": ["reclutamiento", "empleados", "evaluaciones", "capacitacion", "bienestar", "documentos", "compensacion", "seguridad", "historial"],
    "jefe": ["evaluaciones", "capacitacion", "bienestar", "documentos", "seguridad"],
    "empleado": ["capacitacion", "bienestar", "documentos"],
}
