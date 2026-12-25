"""crear_clave.py - Genera la clave con la que se firman las cookies de sesión y la guarda en secreto.py.
Sirve para desplegar sin variables de entorno (por ejemplo en Vercel). Ejecutar:  python crear_clave.py
Cada ejecución crea una clave nueva y cierra todas las sesiones abiertas."""
import secrets

with open("secreto.py", "w", encoding="utf-8") as f:
    f.write('"""secreto.py - GENERADO por crear_clave.py. Clave de firma de las sesiones.\n'
            'Debe ser la misma en todas las instancias. NO la compartas: mantén el repositorio PRIVADO."""\n'
            f'CLAVE = "{secrets.token_hex(32)}"\n')
print("Listo: secreto.py creado.")
