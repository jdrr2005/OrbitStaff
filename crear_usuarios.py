"""crear_usuarios.py - Crea las 20 cuentas: genera contraseñas aleatorias y fuertes, guarda SOLO sus
hashes en usuarios.py y escribe credenciales_usuarios.txt para entregarlo a cada persona.
Ejecutar:  python crear_usuarios.py     (cada ejecución genera contraseñas nuevas)"""
import secrets, string
from werkzeug.security import generate_password_hash
import datos as d

def nueva_clave(n=14):
    letras, numeros, signos = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ", "23456789", "!@#$%&*?+="
    while True:
        k = "".join(secrets.choice(letras + numeros + signos) for _ in range(n))
        if sum(x in numeros for x in k) >= 2 and sum(x in signos for x in k) >= 2 and sum(x in letras for x in k) >= 6:
            return k

usuarios, filas = {}, []
for e in d.EMPLEADOS:
    k = nueva_clave()
    usuarios[e["correo"]] = {"clave": generate_password_hash(k), "rol": d.ROL_BASE[e["id"]], "empleado_id": e["id"]}
    filas.append((e["correo"], k, e["nombre"], e["cargo"], d.ROL_BASE[e["id"]]))

with open("usuarios.py", "w", encoding="utf-8") as f:
    f.write('"""usuarios.py - GENERADO por crear_usuarios.py. Solo contiene hashes: nunca contraseñas en texto."""\nUSUARIOS = {\n')
    for correo, u in usuarios.items():
        f.write(f"    {correo!r}: {u!r},\n")
    f.write("}\n")

nombres_rol = {"rrhh": "Recursos Humanos", "jefe": "Jefe de área", "empleado": "Empleado"}
with open("credenciales_usuarios.txt", "w", encoding="utf-8") as f:
    f.write("ORBIT STAFF - PORTAL DE RECURSOS HUMANOS\nCredenciales de acceso (20 usuarios)\n" + "=" * 78 + "\n")
    f.write("CONFIDENCIAL: entregue cada contraseña solo a su titular y no reenvíe este archivo por correo.\n")
    f.write("Recomendación: cada usuario debe cambiar su contraseña en Configuración al primer ingreso.\n" + "=" * 78 + "\n\n")
    for i, (correo, k, nombre, cargo, rol) in enumerate(filas, 1):
        f.write(f"{i:02d}. {nombre} - {cargo} (Rol: {nombres_rol[rol]})\n    Usuario:    {correo}\n    Contraseña: {k}\n\n")
print("Listo: usuarios.py y credenciales_usuarios.txt creados.")
