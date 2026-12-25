# Orbit Staff · Portal de Recursos Humanos

Portal web de RRHH para una empresa de televisión (prototipo del proyecto tecnológico de la
Corporación Internacional para el Desarrollo Educativo, CIDE). Centraliza en un solo lugar la gestión de
empleados, reclutamiento, cursos, documentos, vacaciones, incapacidades, nómina y reportes, con una
vista distinta según el rol de cada persona.

- **Lenguaje y librerías:** Python 3.10+ y Flask. Plantillas HTML con Jinja2. Sin JavaScript de terceros.
- **Sin base de datos:** todos los datos viven en memoria y se definen en `datos.py` (20 empleados de ejemplo).
- **Seguridad integrada:** CSRF, bloqueo por intentos fallidos, sesiones con caducidad, cabeceras seguras,
  auditoría y control de acceso por rol (ver [Seguridad](#seguridad)).

> **Aviso:** al no usar base de datos, **los cambios hechos desde el portal se pierden al reiniciar la
> aplicación**. Ver [Limitaciones](#limitaciones-conocidas).

---

## Contenido

1. [Funcionalidades](#funcionalidades)
2. [Roles y permisos](#roles-y-permisos)
3. [Estructura del proyecto](#estructura-del-proyecto)
4. [Cómo funciona: el recorrido de una petición](#cómo-funciona-el-recorrido-de-una-petición)
5. [Capa de datos y cálculos](#capa-de-datos-y-cálculos)
6. [Flujos de negocio](#flujos-de-negocio)
7. [Seguridad](#seguridad)
8. [Instalación y ejecución local](#instalación-y-ejecución-local)
9. [Usuarios y contraseñas](#usuarios-y-contraseñas)
10. [Pruebas automáticas](#pruebas-automáticas)
11. [Despliegue](#despliegue)
12. [Variables de configuración](#variables-de-configuración)
13. [Limitaciones conocidas](#limitaciones-conocidas)
14. [Cómo extender el proyecto](#cómo-extender-el-proyecto)
15. [Subir el proyecto a Git](#subir-el-proyecto-a-git)

---

## Funcionalidades

| Módulo | Qué permite |
|---|---|
| **Dashboard** | Indicadores calculados con los empleados registrados; cambia según el rol. |
| **Gestión de empleados** | Directorio, búsqueda, filtro por departamento, perfil completo, crear / editar / eliminar (RRHH). |
| **Reclutamiento y selección** | Publicar y cerrar vacantes, registrar candidatos y avanzarlos por etapas (Recibido → Preselección → Entrevista → Prueba técnica → Oferta → Contratado) o descartarlos. Embudo con indicadores. |
| **Cursos** | RRHH publica cursos con enlace de acceso y **programa su disponibilidad** (fechas de inicio y fin), los pausa o los retira. El empleado solo ve el enlace mientras el curso está disponible. |
| **Documentos** | Centro de documentos con visibilidad por rol. Los obligatorios requieren confirmar lectura; RRHH ve el porcentaje de lectura. |
| **Vacaciones** | Cada persona solicita las suyas (con control de saldo); RRHH aprueba o rechaza. |
| **Incapacidades** | El empleado solicita; RRHH autoriza o rechaza (con motivo) y luego cierra. El estado del empleado se actualiza solo. |
| **Nómina** | Novedades (horas extra y bonos), desglose por departamento y empleado, flujo Abierta → Procesada → Pagada, archivo bancario y desprendible individual. |
| **Reportes** | Resumen general y 8 descargas en CSV (empleados, nómina, banco, incapacidades, vacaciones, cursos, reclutamiento, documentos). |
| **Noticias** | Anuncios internos; solo RRHH publica. |
| **Evaluaciones y bienestar** | Clima laboral, falencias identificadas y programas de bienestar, calculados con los datos de los empleados. |
| **Seguridad (RRHH)** | Bitácora de auditoría: ingresos, intentos fallidos, bloqueos, accesos denegados y cambios importantes. |
| **Configuración** | Cambio de contraseña con reglas de complejidad. |

## Roles y permisos

Existen tres roles. **Los permisos se validan siempre en el servidor** (ocultar un botón no es seguridad).

| Característica | RRHH | Jefe de área | Empleado |
|---|---|---|---|
| Dashboard | Toda la empresa | Su equipo + datos propios | Datos propios |
| Empleados | Todos; crear, editar, eliminar | Solo su departamento, solo consulta | Solo su perfil |
| Salarios | Ve todos | No ve los del equipo | Solo el propio |
| Reclutamiento, Nómina general, Seguridad | Sí | No | No |
| Cursos | Publica, programa, pausa, retira | Consulta | Consulta y abre el enlace |
| Documentos | Publica y ve lectura | Los de su rol | Los de su rol |
| Vacaciones | Aprueba / rechaza | Solicita y ve las de su equipo | Solicita y ve las propias |
| Incapacidades | Autoriza, rechaza y cierra | Solicita; ve las de su equipo | Solicita; ve las propias |
| Reportes | Los 8 | Solo el de su equipo (sin salarios) | No |
| Noticias | Lee y publica | Lee | Lee |
| Mi nómina (desprendible) | Sí | Sí | Sí |

Reglas adicionales:
- **Nadie decide sobre su propia solicitud** (vacaciones o incapacidad): debe hacerlo otra persona de RRHH.
- **Doble control en nómina:** quien procesa la nómina no puede autorizar el pago.
- Al eliminar un empleado se elimina también su acceso y se cierran sus sesiones.

Cuentas de ejemplo: 2 usuarios RRHH, 4 jefes (uno por departamento) y 14 empleados, **20 en total**.

## Estructura del proyecto

```
orbit_staff/
├── app.py               # Aplicación Flask: rutas, permisos por rol y flujo de cada petición
├── datos.py             # "Base de datos" en memoria: 20 empleados, cursos, vacantes, documentos, etc.
├── calculos.py          # Indicadores calculados a partir de los datos (nómina, clima, cursos...)
├── modulos_def.py       # Contenido de los módulos de RRHH y qué módulos ve cada rol
├── seguridad.py         # Auditoría, bloqueo por intentos fallidos, sesiones, CSRF, cabeceras HTTP
├── utils.py             # Validaciones, formatos y protección de CSV
├── usuarios.py          # Cuentas de acceso (solo HASHES de contraseña). Generado por crear_usuarios.py
├── secreto.py           # Clave de firma de sesiones. Generado por crear_clave.py
├── crear_usuarios.py    # Genera contraseñas aleatorias, usuarios.py y credenciales_usuarios.txt
├── crear_clave.py       # Genera secreto.py
├── test_roles.py        # Pruebas automáticas de permisos, datos y seguridad
├── requirements.txt     # Dependencias (Flask; gunicorn en Linux)
├── templates/           # Pantallas HTML (Jinja2); base.html es la plantilla común
└── static/
    ├── style.css        # Estilos
    └── app.js           # Confirmaciones y filtros (sin JavaScript en línea, por la política CSP)
```

## Cómo funciona: el recorrido de una petición

Cada petición pasa por las mismas capas, en este orden:

```mermaid
flowchart TD
    A[Petición HTTP] --> B{¿Es POST?}
    B -- Sí --> C[Verificar token CSRF]
    C -- inválido --> X[400 + registro en auditoría]
    B -- No --> D
    C -- válido --> D{¿Hay sesión iniciada?}
    D -- Sí --> E[Validar sesión: caducidad, contraseña vigente, empleado activo]
    E -- inválida --> L[Cerrar sesión y redirigir al login]
    D -- No --> F
    E -- válida --> F[Decorador de la ruta: login_requerido / requiere rol]
    F -- sin permiso --> Y[403 + registro en auditoría]
    F -- con permiso --> G[Lógica de la ruta: filtra datos según el rol]
    G --> H[Plantilla Jinja2: salida escapada]
    H --> I[Cabeceras de seguridad: CSP, X-Frame-Options, no-store...]
    I --> J[Respuesta]
```

1. **`proteger()`** (`before_request` en `app.py`) comprueba el CSRF de todo POST y valida la sesión.
2. **Decoradores** `@login_requerido`, `@solo_rrhh` y `@requiere("rrhh", "jefe")` deciden quién entra a la ruta.
3. **Filtrado de datos:** `empleados_visibles()` e `incapacidades_visibles()` devuelven solo lo que el rol puede ver
   (RRHH: todos; jefe: su departamento; empleado: solo él). Así un jefe no puede abrir el perfil de otro
   departamento ni escribiendo la URL.
4. **Lógica de negocio** en cada ruta: valida entradas (rangos, longitudes, listas permitidas), modifica los datos
   en memoria y registra el evento en la auditoría.
5. **Plantillas:** `templates/base.html` dibuja el encabezado y un menú distinto por rol (`MENUS` en `app.py`).
6. **`cabeceras()`** (`after_request`) añade las cabeceras de seguridad a toda respuesta.

### Rutas principales

| Ruta | Descripción | Roles |
|---|---|---|
| `/login`, `/logout` (POST) | Acceso y cierre de sesión | Todos |
| `/` | Dashboard | Todos |
| `/modulos`, `/modulos/<clave>` | Módulos (filtrados por rol) | Todos |
| `/cursos` (+ `/programar`, `/pausar`, `/retirar`) | Cursos y su programación | Todos / RRHH |
| `/empleados`, `/empleados/<id>`, `/nuevo`, `/editar`, `/eliminar` | Gestión de empleados | RRHH y jefe (consulta) |
| `/perfil` | Mi perfil | Todos |
| `/reclutamiento` (+ vacante, candidato) | Selección de personal | RRHH |
| `/documentos` (+ publicar, leído, retirar) | Centro de documentos | Todos / RRHH |
| `/vacaciones` (+ aprobar / rechazar) | Vacaciones | Todos / RRHH |
| `/incapacidades` (+ decidir, cerrar) | Incapacidades | Todos / RRHH |
| `/nomina` (+ novedad, estado) y `/mi-nomina` | Nómina general y desprendible | RRHH / Todos |
| `/reportes`, `/reportes/<tipo>.csv` | Reportes | RRHH y jefe |
| `/noticias` | Anuncios | Todos / RRHH publica |
| `/auditoria` | Bitácora de seguridad | RRHH |
| `/configuracion` | Cambio de contraseña | Todos |

## Capa de datos y cálculos

- **`datos.py`** crea 20 empleados de forma determinista (siempre los mismos) y define cursos, vacantes,
  candidatos, documentos, solicitudes, incapacidades, noticias, etc. Las fechas de ejemplo son **relativas al día
  actual**, así que siempre parecen vigentes. Los datos son listas y diccionarios de Python que las rutas modifican
  directamente.
- **`calculos.py`** calcula **todos** los indicadores a partir de esos 20 empleados: total, nuevos ingresos, clima
  laboral, falencias, bienestar, avance de cursos, cumplimiento SST, nómina por departamento, etc. Si se crea o
  elimina un empleado, los indicadores cambian solos; no hay cifras escritas a mano.
- **Estado de un curso** (`curso_estado`): `Pausado` si RRHH lo pausó; si no, según la fecha de hoy:
  `Programado` (antes del inicio), `Disponible` (entre inicio y fin) o `Finalizado`.
- **Nómina** (`nomina_empleado`): devengado = salario + horas extra + bonos; salud 4 % y pensión 4 % sobre
  (salario + horas extra); neto = devengado − deducciones. Es una **simulación didáctica**, no una liquidación
  legal completa (no incluye auxilio de transporte, parafiscales ni prestaciones).
- **`modulos_def.py`** describe cada módulo como datos y define `MODULOS_POR_ROL`. Los módulos con pantalla propia
  (cursos, reclutamiento, documentos...) redirigen a su ruta mediante la clave `enlace`.

## Flujos de negocio

**Incapacidades** `Pendiente → Activa → Cerrada` (o `Rechazada`)
El empleado solicita (tipo, fecha dd/mm/aaaa, 1–540 días). RRHH autoriza o rechaza con motivo. Al autorizar, el
empleado pasa a estado *Incapacidad*; al cerrar vuelve a *Activo*.

**Vacaciones** `Pendiente → Aprobada | Rechazada`
La solicitud no puede superar el saldo. Al aprobar se descuenta del saldo.

**Nómina** `Abierta → Procesada → Pagada`
Mientras está *Abierta* se registran novedades. Al procesar se bloquean las novedades y los empleados ven su
desprendible. El pago lo autoriza **otra** persona de RRHH. El archivo bancario solo se genera con la nómina procesada.

**Reclutamiento**
Candidato: `Recibido → Preselección → Entrevista → Prueba técnica → Oferta → Contratado` (o `Descartado`).
Al contratar, la vacante se cierra automáticamente. No crea un empleado por sí solo.

**Documentos**
RRHH publica con categoría, versión y roles destinatarios. En los obligatorios, cada persona confirma la lectura.

## Seguridad

| Mecanismo | Dónde | Qué hace |
|---|---|---|
| Hash de contraseñas | `usuarios.py` | Solo se guardan hashes (scrypt); nunca el texto. |
| Login resistente a enumeración | `login()` | Mensaje genérico y tiempo similar exista o no el usuario. |
| Bloqueo por intentos fallidos | `seguridad.py` | 5 fallos por usuario o 20 por IP bloquean 15 minutos. |
| Sesiones con caducidad | `seguridad.py` | 20 min de inactividad y 8 h de duración máxima. |
| Protección CSRF | `seguridad.py` + plantillas | Token oculto en todo formulario POST. |
| Cabeceras HTTP | `after_request` | CSP estricta, `X-Frame-Options: DENY`, `nosniff`, `no-store`, etc. |
| Cookies | `app.py` | `HttpOnly`, `SameSite=Lax`, `Secure` si hay HTTPS. |
| Control de acceso por rol | Decoradores + filtros | Validado en servidor; protege también contra acceso por URL directa. |
| Validación de entradas | `utils.py` | Rangos, longitudes, listas permitidas, enlaces solo `http(s)`. |
| Salida escapada | Jinja2 | Evita XSS (un nombre con `<script>` se muestra como texto). |
| CSV seguro | `limpia_celda` | Neutraliza celdas que empiezan por `=`, `+`, `-`, `@`. |
| Contraseña robusta | `valida_clave` | 10+ caracteres con letras, números y signos; distinta de la actual y sin el usuario. |
| Doble control en nómina | `nomina_estado` | Quien procesa no autoriza el pago. |
| Auditoría | `auditar()` | Bitácora visible para RRHH y en `logs/seguridad.log` (o consola en Vercel). |
| Errores genéricos | `errorhandler` | Nunca se muestran detalles internos. |

Sin HTTPS, usuario y contraseña viajan sin cifrar: **usa el portal solo en una red interna o detrás de una VPN**,
o activa HTTPS en el servidor (Vercel y la mayoría de plataformas ya lo incluyen).

## Instalación y ejecución local

Requisitos: Python 3.10 o superior.

```bash
git clone <URL-DEL-REPOSITORIO>
cd orbit_staff
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                     # abre http://127.0.0.1:5000
```

En desarrollo, si no existe `secreto.py` ni la variable `ORBIT_SECRET_KEY`, se usa una clave aleatoria temporal
(las sesiones se pierden al reiniciar). No hace falta configurar nada más para probar.

## Usuarios y contraseñas

El repositorio **no contiene contraseñas**, solo sus hashes. Para obtener credenciales de acceso:

```bash
python crear_usuarios.py
```

Esto genera contraseñas aleatorias para los 20 usuarios, reescribe `usuarios.py` (hashes) y crea
`credenciales_usuarios.txt` con usuario y contraseña de cada persona (**no lo subas a Git**; ya está en `.gitignore`).
Cada ejecución **invalida las contraseñas anteriores**.

- El usuario es el correo corporativo completo, por ejemplo `agarcia@orbitstaff.red`.
- Reglas para cambiar la contraseña: ver [Seguridad](#seguridad).
- Para agregar más cuentas, añade el empleado en `_PLANTILLA` (`datos.py`) con su rol y vuelve a ejecutar `crear_usuarios.py`.

## Pruebas automáticas

```bash
python test_roles.py                                   # servidor normal
ORBIT_SESIONES=cookie python test_roles.py             # modo sin estado (Vercel)
```

Verifican, entre otras cosas: 20 empleados y 20 usuarios; que el login no muestre credenciales; indicadores que
siguen al número de empleados; permisos de los tres roles (accesos permitidos y denegados); programación de cursos;
reclutamiento; documentos; vacaciones; incapacidades; nómina con doble control; CSRF; cabeceras; bloqueo por
intentos fallidos; caducidad y cierre de sesión; cambio de contraseña; XSS e inyección en CSV.
Si todo va bien termina con `OK: ...`.

## Despliegue

### Servidor propio (Linux) — recomendado si necesitas que los cambios se conserven mientras corre

```bash
pip install -r requirements.txt
gunicorn --workers 1 --threads 4 --bind 127.0.0.1:8000 app:app
```

- **Usa un solo proceso (`--workers 1`)**: los datos y las sesiones están en memoria; con varios procesos cada uno
  tendría su propia copia.
- Colócalo detrás de Nginx (puerto 80/443) y ejecútalo como servicio `systemd`.
- Define `ORBIT_PROXY=1` para registrar la IP real del cliente.

### Vercel (modo sin estado)

Vercel atiende cada petición con instancias distintas que no comparten memoria. El proyecto lo detecta solo
(`VERCEL=1`) y guarda la sesión firmada **dentro de la cookie**.

1. Ejecuta `python crear_clave.py` (o usa el `secreto.py` incluido) y **súbelo al repositorio**.
2. **Mantén el repositorio privado**: quien lea `secreto.py` podría fabricar sesiones válidas.
   Si el repositorio es público, no subas `secreto.py` y define `ORBIT_SECRET_KEY` en Vercel (Settings → Environment Variables).
3. Despliega. Si falta la clave, la aplicación falla al arrancar con un mensaje claro.

En Vercel, los cambios hechos desde el portal **no son duraderos ni consistentes** entre instancias. Úsalo como demostración
de solo lectura, o despliega en un servidor con proceso permanente (Render, Railway, VPS).

## Variables de configuración

Todas son opcionales.

| Variable | Efecto |
|---|---|
| `ORBIT_SECRET_KEY` | Clave de firma de sesiones. Tiene prioridad sobre `secreto.py`. |
| `ORBIT_HTTPS=1` | Marca la cookie de sesión como `Secure` (úsala si hay HTTPS). |
| `ORBIT_PROXY=1` | Confía en `X-Forwarded-For` de Nginx para obtener la IP real. |
| `ORBIT_SESIONES=cookie` | Fuerza el modo sin estado fuera de Vercel (útil para pruebas). |
| `VERCEL` | La define Vercel automáticamente; activa modo sin estado, cookies seguras y log por consola. |

## Limitaciones conocidas

- **Sin persistencia:** los datos viven en memoria; al reiniciar vuelven al estado inicial de `datos.py`.
- **Un solo proceso:** no escala horizontalmente sin una base de datos o un almacén compartido.
- **Seguridad de la bitácora y bloqueos:** están en memoria y son por instancia (en Vercel, cada instancia tiene los suyos).
- **Sesión sin estado (Vercel):** una cookie robada no se puede revocar desde el servidor antes de que caduque.
- **Nómina simulada:** no sustituye un software de nómina certificado.
- **Sin HTTPS propio:** debe aportarlo la infraestructura.
- Los enlaces de ejemplo de cursos y documentos (`campus.orbitstaff.red`) no existen: reemplázalos por los reales.

## Cómo extender el proyecto

- **Persistencia real:** sustituye las listas de `datos.py` por una base de datos (SQLite o PostgreSQL). Las rutas
  usan funciones pequeñas de búsqueda (`buscar_empleado`, etc.), por lo que el cambio se concentra en esa capa.
- **Nuevo módulo:** (1) datos en `datos.py`, (2) cálculos en `calculos.py`, (3) ruta con su decorador de rol en `app.py`,
  (4) plantilla en `templates/`, (5) entrada en `MENUS` y en `modulos_def.py`, (6) pruebas en `test_roles.py`.
- **Nuevo rol:** añádelo en `ROLES`, `MENUS` y `MODULOS_POR_ROL`, y decide qué decoradores lo permiten.
- **Nuevo formulario POST:** basta con `<form method="post">`; el token CSRF se agrega con el helper `csrf_token()` de la plantilla.

## Subir el proyecto a Git

```bash
cd orbit_staff
git init
git add .
git status                         # verifica que NO aparezcan credenciales*.txt, logs/ ni venv/
git commit -m "Portal Orbit Staff"
git branch -M main
git remote add origin <URL-DEL-REPOSITORIO>
git push -u origin main
```

Antes de subir, revisa: repositorio **privado** si incluye `secreto.py`, y que `credenciales_usuarios.txt` no esté
en el commit.

---
Proyecto académico basado en el documento del proyecto tecnológico (Reyes, 2025). Los datos de empleados,
cursos y nómina son ficticios.
"# OrbitStaff" 
"# OrbitStaff" 
