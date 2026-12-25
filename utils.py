"""utils.py - Funciones auxiliares (validaciones, formatos, protección de CSV)."""
import re
from datetime import date

def valida_clave(clave, usuario=""):
    """Mínimo 10 caracteres con letras, números y signos; no puede contener el nombre de usuario."""
    local = usuario.split("@")[0].lower()
    return bool(len(clave) >= 10 and re.search(r"[A-Za-z]", clave) and re.search(r"\d", clave)
                and re.search(r"[^\w\s]", clave) and not (local and local in clave.lower()))

def cop(v):  # 9500000 -> $9.500.000
    return "${:,.0f}".format(v).replace(",", ".")

def f_fecha(iso):  # '2025-01-31' -> '31/01/2025'
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return iso or "-"

def limpia_celda(v):
    """Evita la inyección de fórmulas al abrir un CSV en Excel (celdas que empiezan por = + - @)."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v

def correo_valido(c):
    return bool(re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,120}\.[^@\s]{2,}", c))

def entero(valor, minimo, maximo):
    """Convierte a entero y valida el rango; devuelve None si no es válido."""
    try:
        n = int(valor)
    except (TypeError, ValueError):
        return None
    return n if minimo <= n <= maximo else None

def texto(valor, maximo=200):
    return (valor or "").strip()[:maximo]
