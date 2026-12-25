"""calculos.py - Todos los indicadores se calculan a partir de los empleados registrados."""
from datetime import date, timedelta
import datos as d

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
def periodo():
    h = date.today()
    return f"{MESES[h.month - 1]} de {h.year}"

def _pct(k, n): return round(100 * k / n) if n else 0

# ---------- Personal ----------
def total_empleados(): return len(d.EMPLEADOS)
def nuevos_ingresos(dias=90):
    limite = (date.today() - timedelta(days=dias)).isoformat()
    return sum(e.get("ingreso", "") >= limite for e in d.EMPLEADOS)
def evaluaciones_pendientes(): return sum(len(d.personal(e["id"])["eval_pendientes"]) for e in d.EMPLEADOS)
def conteo_estados(): return {s: sum(e["estado"] == s for e in d.EMPLEADOS) for s in d.ESTADOS}

# ---------- Cursos ----------
def curso_estado(c):
    hoy = date.today()
    if c.get("pausado"): return "Pausado"
    if hoy < date.fromisoformat(c["inicio"]): return "Programado"
    if hoy > date.fromisoformat(c["fin"]): return "Finalizado"
    return "Disponible"
def cursos_disponibles(): return sum(curso_estado(c) == "Disponible" for c in d.CURSOS)
def inscritos(nombre): return sum(any(n == nombre for n, _ in d.personal(e["id"])["capacitaciones"]) for e in d.EMPLEADOS)
def completaron(nombre): return sum(any(n == nombre and p >= 100 for n, p in d.personal(e["id"])["capacitaciones"]) for e in d.EMPLEADOS)
def resumen_cursos():
    regs = [(e["id"], p) for e in d.EMPLEADOS for _, p in d.personal(e["id"])["capacitaciones"]]
    return {"completados": sum(p >= 100 for _, p in regs), "participantes": len({i for i, _ in regs})}
def avance_deptos():
    out = []
    for dep in d.DEPARTAMENTOS:
        ps = [p for e in d.EMPLEADOS if e["departamento"] == dep for _, p in d.personal(e["id"])["capacitaciones"]]
        out.append((dep, round(sum(ps) / len(ps)) if ps else 0))
    return out
def sst_cumplimiento():
    k = sum(any(n == d.CURSO_SST and p >= 100 for n, p in d.personal(e["id"])["capacitaciones"]) for e in d.EMPLEADOS)
    return _pct(k, len(d.EMPLEADOS))

# ---------- Clima y bienestar ----------
def clima():
    con = [d.personal(e["id"])["clima"] for e in d.EMPLEADOS if d.personal(e["id"])["clima"]]
    return [(nv, _pct(con.count(nv), len(con)), con.count(nv)) for nv in d.NIVELES_CLIMA]
def falencias():
    n, filas = len(d.EMPLEADOS), []
    for f in d.FALENCIAS_TIPOS:
        k = sum(f in d.personal(e["id"])["falencias"] for e in d.EMPLEADOS)
        p = _pct(k, n)
        filas.append((k, f, "Crítico" if p >= 50 else "Alto" if p >= 30 else "Medio", f"{k} de {n} empleados lo reportan ({p}%)"))
    return [(f, nivel, txt) for _, f, nivel, txt in sorted(filas, reverse=True)]
def inscritos_programa(nombre): return sum(nombre in d.personal(e["id"])["programas"] for e in d.EMPLEADOS)
def bienestar():
    cl, n = clima(), len(d.EMPLEADOS)
    return {"satisfaccion": _pct(cl[0][2] + cl[1][2], sum(x[2] for x in cl)), "actividades": len(d.PROGRAMAS_BIENESTAR),
            "participacion": _pct(sum(bool(d.personal(e["id"])["programas"]) for e in d.EMPLEADOS), n)}

# ---------- Nómina (salud 4% + pensión 4% sobre salario + horas extra) ----------
def nomina_empleado(e):
    base, ext, bon = e["salario"], e.get("extras", 0), e.get("bonos", 0)
    salud = pension = round((base + ext) * 0.04)
    dev = base + ext + bon
    return {"id": e["id"], "nombre": e["nombre"], "cedula": e.get("cedula", "-"), "departamento": e["departamento"], "base": base,
            "extras": ext, "bonos": bon, "devengado": dev, "salud": salud, "pension": pension, "neto": dev - salud - pension}
def nomina_empleados(): return [nomina_empleado(e) for e in d.EMPLEADOS]
def nomina_deptos():
    filas, out = nomina_empleados(), []
    for dep in d.DEPARTAMENTOS:
        f = [x for x in filas if x["departamento"] == dep]
        out.append({"depto": dep, "empleados": len(f), **{k: sum(x[k] for x in f) for k in ("base", "extras", "bonos", "devengado", "neto")}})
    return out
def nomina_totales():
    f = nomina_empleados()
    return {k: sum(x[k] for x in f) for k in ("base", "extras", "bonos", "devengado", "salud", "pension", "neto")} | {"empleados": len(f)}

# ---------- Dotación ----------
def historial_totales():
    h = [d.HISTORIAL[e["id"]] for e in d.EMPLEADOS if e["id"] in d.HISTORIAL]
    return {"dotaciones": sum(len(x["dotacion"]) for x in h), "sst": sum(len(x["sst"]) for x in h), "bonos": sum(x["bono"] for x in h)}
