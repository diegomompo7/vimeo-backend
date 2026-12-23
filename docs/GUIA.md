# Guía del proyecto vimeo-backend

Esta guía explica, paso a paso y sin dar nada por sabido, cómo está construido este proyecto y por qué. Se actualiza cada vez que se añade algo nuevo.

**Última actualización:** paso 6 (publicación en Railway, aviso automático de Mux con webhook y CI con GitHub Actions).

---

## Índice

1. [Qué es este proyecto](#1-qué-es-este-proyecto)
2. [Palabras que conviene conocer](#2-palabras-que-conviene-conocer)
3. [Paso 0 — Las decisiones de diseño](#3-paso-0--las-decisiones-de-diseño)
4. [Paso 1 — Herramientas e infraestructura](#4-paso-1--herramientas-e-infraestructura)
5. [Paso 2 — La base del proyecto](#5-paso-2--la-base-del-proyecto)
6. [Aplicación del patrón de 4 capas al proyecto](#6-aplicación-del-patrón-de-4-capas-al-proyecto)
7. [Paso 3 — Modelos de las tablas y gestión del catálogo](#7-paso-3--modelos-de-las-tablas-y-gestión-del-catálogo)
8. [Paso 5 — Vídeos](#8-paso-5--vídeos)
9. [Paso 4 — Login del administrador (Supabase Auth)](#9-paso-4--login-del-administrador-supabase-auth)
10. [Paso 6 — Publicación en Railway, aviso automático de Mux y CI](#10-paso-6--publicación-en-railway-aviso-automático-de-mux-y-ci)
11. [Cómo arrancar y comprobar el proyecto](#11-cómo-arrancar-y-comprobar-el-proyecto)
12. [Qué falta por hacer](#12-qué-falta-por-hacer)
13. [Historial de cambios de esta guía](#13-historial-de-cambios-de-esta-guía)

---

## 1. Qué es este proyecto

Una plataforma de vídeos de clases de baile. Los vídeos se guardan en una **plataforma de vídeo** externa y la gente los ve desde una web.

La plataforma es **intercambiable**: mientras se desarrolla se usa **Mux** (tiene un plan gratuito para pruebas) y más adelante se añadirá **Vimeo**. El resto del backend no sabe cuál está usando (ver sección 8). Por eso el proyecto se sigue llamando `vimeo-backend`, aunque ahora mismo trabaje con Mux.

Hay tres piezas:

| Pieza | Qué hace | Estado |
|---|---|---|
| **Este backend** (servidor) | Guarda la información de cada vídeo, gestiona el catálogo (artistas, estilos…) y se comunica con la plataforma de vídeo | Publicado en Railway (paso 6, ver sección 10) |
| **Frontend público** (web) | Donde la gente ve y filtra los vídeos | Pendiente (sin diseño todavía) |
| **Zona de administración** | Donde el administrador sube vídeos y gestiona el catálogo | Pendiente |

### Cómo se sube un vídeo (el plan completo)

1. El administrador inicia sesión en la zona de administración. *(Hecho en el paso 4: el login lo hace Supabase Auth, ver sección 9. La pantalla la hará el frontend.)*
2. Rellena el título, la descripción, el artista, el estilo, el tipo de clase y el branding, y elige el archivo.
3. El backend le pide a la plataforma un "enlace de subida" y guarda los datos del vídeo en la base de datos. *(Hecho en el paso 5.)*
4. El navegador sube el archivo **directamente a la plataforma** usando ese enlace. El vídeo no pasa por nuestro servidor, que así no se satura con archivos grandes. *(Lo hará el frontend.)*
5. La plataforma procesa el vídeo. El backend le pregunta cómo va y, cuando termina, lo marca como "listo". *(Hecho en el paso 5. Desde el paso 6, además, la plataforma avisa sola al backend con un webhook, ver sección 10.)*
6. La web pública muestra los vídeos listos y los reproduce. *(Lo hará el frontend.)*

---

## 2. Palabras que conviene conocer

| Palabra | Qué significa |
|---|---|
| **Backend** | El programa que corre en un servidor. Guarda los datos y responde a las peticiones de la web. |
| **API** | El conjunto de "direcciones" (rutas) que ofrece el backend. La web le pide cosas a esas direcciones y el backend responde con datos. |
| **Ruta / endpoint** | Una dirección concreta de la API, por ejemplo `/health`. |
| **JSON** | El formato de texto en el que la API envía y recibe datos, por ejemplo `{"status": "ok"}`. |
| **Base de datos** | Donde se guarda la información de forma permanente, organizada en tablas. |
| **Tabla** | Como una hoja de cálculo: cada fila es un registro (un vídeo, un artista…) y cada columna es un dato. |
| **Clave foránea (FK)** | Una columna que apunta a una fila de otra tabla. Por ejemplo, cada vídeo apunta a su artista. |
| **Variable de entorno** | Un dato de configuración (como una contraseña) que se le da al programa desde fuera, sin escribirlo en el código. |
| **`.env`** | Un archivo con variables de entorno para tu ordenador. **Nunca se sube a git** porque contiene secretos. |
| **Dependencia / librería** | Código hecho por otros que usamos en el proyecto. |
| **Asíncrono (`async` / `await`)** | Forma de programar en la que, mientras se espera una respuesta lenta (la base de datos, internet), el programa puede atender otras peticiones. |
| **Test** | Un pequeño programa que comprueba automáticamente que otra parte del código funciona como debe. |
| **Commit** | Un "punto de guardado" del proyecto en git, con un mensaje que explica qué cambió. |
| **Plataforma de vídeo / proveedor** | El servicio externo que guarda, convierte y reproduce los vídeos (Mux o Vimeo). En el código se llama *provider*. |
| **Asset** | Así llama Mux a un vídeo ya guardado en su plataforma. |
| **Subida directa** | El navegador envía el archivo a la plataforma sin pasar por nuestro servidor, usando un enlace de subida que da la plataforma. |
| **Playback ID** | Un código público de Mux que sirve para reproducir un vídeo y sacar su miniatura. |
| **Log** | Un mensaje que el programa escribe en la consola para contar qué ha pasado, por ejemplo un error. |
| **Webhook** | Un aviso automático que un servicio externo envía a nuestro backend cuando pasa algo (por ejemplo, "el vídeo ya está listo"). |
| **Firma HMAC** | Una "huella" que se calcula con un texto y un secreto compartido. Sirve para comprobar que un aviso viene de quien dice y que nadie lo ha cambiado (ver 10.5.2). |
| **Desplegar** | Coger el código de GitHub, prepararlo e iniciarlo en un servidor de internet (en nuestro caso, Railway). |
| **CI (integración continua)** | GitHub pasa automáticamente Ruff y los tests cada vez que se sube código, y avisa si algo falla (ver 10.15). |
| **Data API** | La API automática de Supabase (`/rest/v1`) que deja leer las tablas sin backend. No la usamos y está apagada (ver 10.4). |
| **Token / JWT** | El "pase" que da Supabase Auth al iniciar sesión. Es un texto firmado que dice quién es el usuario y cuándo caduca. Se envía en la cabecera `Authorization: Bearer <token>`. |
| **MFA / verificación en dos pasos** | Pedir, además de la contraseña, un código de 6 cifras que genera una app del móvil y cambia cada 30 segundos. |

---

## 3. Paso 0 — Las decisiones de diseño

| Decisión | Elección | Por qué |
|---|---|---|
| Lenguaje y framework del backend | **Python + FastAPI** | FastAPI es moderno, rápido y genera documentación automática de la API. |
| Dónde se guardan los vídeos | **Una plataforma de vídeo intercambiable:** Mux ahora y Vimeo más adelante *(cambiado en el paso 5)* | La plataforma se encarga del almacenamiento, la conversión y la reproducción. Mux tiene un plan gratuito para desarrollar sin pagar. El código de cada plataforma va en su propio archivo, así que añadir Vimeo no obliga a tocar el resto (ver sección 8). |
| Cómo se sube el archivo | **Directo del navegador a la plataforma** | El servidor no tiene que cargar con archivos de varios GB. |
| Base de datos | **PostgreSQL en Supabase** | PostgreSQL es una base de datos muy fiable. Supabase nos la da alojada en internet. |
| Dónde se publica el backend | **Railway** | Un servicio que ejecuta el backend en internet. |
| Quién sube vídeos | **Un único administrador** | Su cuenta está en **Supabase Auth** y la configuración solo guarda su ID. El backend no guarda contraseñas ni tiene tabla de usuarios. *(Cambió en el paso 4: antes iba a ser un login propio, ver 9.2.)* |
| Plan de Vimeo | **Lo decide el cliente** | Por eso la privacidad de los vídeos será una opción configurable, no algo fijo en el código. Se aplicará cuando se añada Vimeo. |

### Librerías elegidas

| Librería | Para qué sirve |
|---|---|
| `fastapi[standard]` | El framework de la API, más el servidor para ejecutarla. |
| `sqlalchemy[asyncio]` | Para leer y escribir en la base de datos desde Python sin escribir SQL a mano. |
| `asyncpg` | El "conector" que permite a Python hablar con PostgreSQL de forma asíncrona. |
| `pydantic-settings` | Lee la configuración (variables de entorno y `.env`) y comprueba que no falte nada. |
| `httpx` | Para hacer peticiones a la API de la plataforma de vídeo. Se eligió en lugar de PyVimeo porque PyVimeo no es asíncrono. Para Mux también se usa httpx directamente, así las dos plataformas se llaman de la misma forma. |
| `pyjwt[crypto]` | Para comprobar el "pase" (token) que da Supabase Auth cuando el administrador inicia sesión. El extra `[crypto]` se añadió en el paso 4 para las firmas ES256 (ver 9.13). |
| ~~`pwdlib[argon2]`~~ | Se instaló para guardar cifrada la contraseña de un login propio. Se quitó en el paso 4: las contraseñas las guarda Supabase (ver 9.13). |
| `ruff` *(solo desarrollo)* | Revisa el estilo del código y lo formatea automáticamente. |
| `pytest` *(solo desarrollo)* | Ejecuta los tests. |

---

## 4. Paso 1 — Herramientas e infraestructura

### 4.1 Herramientas en el ordenador

| Herramienta | Qué es | Cómo se instaló |
|---|---|---|
| **uv** | Gestor de proyectos Python: instala Python, las librerías y ejecuta el proyecto. Es el equivalente a `npm` en JavaScript. | `winget install --id=astral-sh.uv -e` |
| **Python 3.15** | El lenguaje. Lo gestiona uv, no está instalado "a nivel de sistema". | Lo descarga uv automáticamente. |

> Tras instalar uv hay que **cerrar y volver a abrir VS Code** (o la terminal). Windows solo lee la lista de programas disponibles (el `PATH`) al abrir la terminal.

Como Python lo gestiona uv, el comando `python` suelto puede no funcionar. Dentro del proyecto todo se lanza a través de uv: `uv run ...`.

### 4.2 Crear el proyecto

```powershell
uv init vimeo-backend
```

Crea la carpeta con:

| Archivo | Para qué sirve |
|---|---|
| `pyproject.toml` | La "ficha" del proyecto: nombre, versión de Python, librerías y configuración de herramientas. Equivale a `package.json`. |
| `.python-version` | La versión de Python que usa el proyecto (`3.15`). |
| `.gitignore` | Lista de archivos que git debe ignorar. |
| `README.md` | Presentación corta del proyecto. |
| `src/vimeo_backend/` | La carpeta donde vive el código. |

### 4.3 Base de datos en Supabase

- Proyecto creado en la región **eu-west-1 (Irlanda)**.
- La conexión usa el **Session pooler** (en Supabase: *Connect → Direct → Session pooler*). Un *pooler* es un intermediario que reparte las conexiones a la base de datos. Usamos el modo *Session* (puerto 5432) porque es compatible con nuestro conector `asyncpg` sin ajustes extra.
- La contraseña de la base de datos solo lleva letras y números (con símbolos daba problemas en la dirección de conexión).

### 4.4 Las tablas

**Tablas de catálogo** — `artists` (artistas), `styles` (estilos), `class_types` (tipos de clase) y `brandings`. Las cuatro tienen las mismas columnas:

| Columna | Tipo | Significado |
|---|---|---|
| `id` | número (int8, automático) | Identificador único, lo pone la base de datos. |
| `name` | texto, obligatorio, único | El nombre. No puede haber dos iguales. |
| `created_at` | fecha y hora | Cuándo se creó. Se rellena sola. |

Datos iniciales:

| Tabla | Valores |
|---|---|
| Artistas | Felipe y Tiago *(es un solo artista: una pareja)*, Jessica |
| Estilos | Bachata, Salsa, Kizomba, Zouk |
| Tipos de clase | Combo, Styling, Stretching, Technique |
| Branding | Rolerotation, High Technic |

**Tabla `videos`:**

| Columna | Tipo | Significado |
|---|---|---|
| `id` | número, automático | Identificador interno. |
| `title` | texto, obligatorio | Título. |
| `description` | texto, opcional | Descripción. |
| `artist_id`, `style_id`, `class_type_id`, `branding_id` | número, obligatorio | Claves foráneas a las tablas de catálogo. No se puede borrar un artista (o estilo…) si algún vídeo lo usa. |
| `provider` | texto, obligatorio | En qué plataforma está el vídeo: `mux` o `vimeo`. La base de datos rechaza cualquier otro valor. |
| `provider_upload_id` | texto, opcional, único | El identificador de la **subida** en la plataforma. Mux lo da al preparar la subida, antes de que exista el vídeo. |
| `provider_video_id` | texto, opcional, único | El identificador del **vídeo** en la plataforma (en Mux, el *asset*). Está vacío hasta que la plataforma crea el vídeo. Antes se llamaba `vimeo_id` y era obligatorio. |
| `playback_id` | texto, opcional | El código público para reproducir el vídeo y sacar su miniatura. |
| `status` | texto, por defecto `uploading` | En qué punto está: `uploading` (subiendo), `processing` (la plataforma lo está procesando), `ready` (listo) o `error`. La base de datos rechaza cualquier otro valor. |
| `is_published` | sí/no, por defecto sí | Permite ocultar un vídeo al público sin borrarlo. |
| `duration_seconds` | número, opcional | La duración en segundos. La rellena el backend con el dato de la plataforma cuando termina de procesar. |
| `thumbnail_url` | texto, opcional | La dirección de la miniatura. |
| `size_bytes` | número grande, obligatorio, mayor que 0 | El tamaño del archivo. Lo envía el frontend al preparar la subida. Vimeo lo necesita para crear la subida. |
| `created_at` / `updated_at` | fecha y hora | Cuándo se creó y cuándo se modificó por última vez. |

> La tabla `videos` se cambió en el paso 5 para admitir varias plataformas. El SQL que se ejecutó está en la sección 8.

**Seguridad (RLS):** está activada en todas las tablas sin reglas. Esto bloquea el acceso desde la API pública de Supabase; nuestro backend entra con el usuario de la base de datos y sí tiene acceso. Además, el rol `anon` (el de la clave publishable) no tiene permisos sobre las tablas (comprobado en el paso 4, ver 9.15). Y desde el paso 6, la API pública de Supabase está apagada (ver 10.4).

### 4.5 Railway

- Se comprobó que Railway puede conectarse a Supabase con un servicio de prueba temporal.
- En el paso 6 se creó el servicio `vimeo-backend` conectado al repositorio, con todas las variables, y se borró el servicio de prueba. La API está en `https://vimeo-backend-production.up.railway.app` (ver 10.2).

---

## 5. Paso 2 — La base del proyecto

Objetivo: tener una API mínima que arranca, lee su configuración y se conecta a la base de datos.

### 5.1 Estructura de carpetas

```
vimeo-backend/
├─ src/vimeo_backend/
│  ├─ __init__.py          # vacío: marca la carpeta como paquete de Python
│  ├─ main.py              # crea la aplicación y define las rutas
│  ├─ core/
│  │  ├─ __init__.py       # vacío
│  │  └─ config.py         # lee y valida la configuración
│  └─ db/
│     ├─ __init__.py       # vacío
│     └─ session.py        # conexión con la base de datos
├─ tests/
│  ├─ test_config.py
│  └─ test_health.py
├─ .env                    # tus secretos (NO se sube a git)
├─ .env.example            # plantilla del .env, sin secretos
├─ .gitignore
├─ .python-version
├─ pyproject.toml
└─ uv.lock                 # versiones exactas instaladas (sí se sube a git)
```

**¿Por qué los archivos `__init__.py` vacíos?** En Python, una carpeta con un `__init__.py` es un *paquete*: eso permite importar su contenido con `from vimeo_backend.core.config import ...`.

**¿Por qué los tests van fuera de `src/`?** Lo que hay dentro de `src/vimeo_backend/` es el código de la aplicación que se instala. Los tests no forman parte de la aplicación.

### 5.2 Instalar las librerías

```powershell
uv add "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg pydantic-settings pyjwt "pwdlib[argon2]" httpx
uv add --dev ruff pytest
```

| Parte | Explicación |
|---|---|
| `uv add ...` | Instala las librerías y las apunta en `pyproject.toml`. |
| Las comillas | Necesarias en las librerías con corchetes, como `"fastapi[standard]"`. Los corchetes piden "extras" (piezas opcionales de la librería). |
| `--dev` | Las librerías de desarrollo se apuntan aparte: se usan en tu ordenador, pero no se instalan en el servidor. |
| Carpeta `.venv` | Donde se instalan las librerías. Equivale a `node_modules`. No se sube a git. |
| Archivo `uv.lock` | Las versiones exactas instaladas, para que todos tengan lo mismo. Equivale a `package-lock.json`. Sí se sube a git. |

> En el paso 4, `pyjwt` pasó a `pyjwt[crypto]` y se quitó `pwdlib[argon2]` (ver 9.13).

### 5.3 `pyproject.toml`

Se quitó el bloque `[project.scripts]` que traía la plantilla (ejecutaba una función de ejemplo que no usamos) y se añadió al final:

```toml
[tool.ruff]
line-length = 120
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "ASYNC"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

| Línea | Qué hace |
|---|---|
| `[tool.ruff]` | Empieza la configuración de Ruff, la herramienta de estilo. |
| `line-length = 120` | Ninguna línea de código puede pasar de 120 caracteres. Al principio era 88 (el estándar de Python), pero en el paso 3 se subió a 120 para que las líneas largas no se partan tanto y el código se lea mejor en pantallas anchas. |
| `src = ["src", "tests"]` | Le dice a Ruff dónde está nuestro código, para que sepa ordenar los `import`. |
| `[tool.ruff.lint]` | Configuración de las reglas que revisa Ruff. |
| `select = [...]` | Reglas activas: `E` y `F` (errores básicos y código que sobra), `I` (orden de los imports), `B` (fallos típicos), `UP` (usar la sintaxis moderna de Python), `ASYNC` (errores en código asíncrono). |
| `[tool.pytest.ini_options]` | Configuración de pytest. |
| `testpaths = ["tests"]` | Los tests están en la carpeta `tests`. |

Se mantiene el bloque `[build-system]`: gracias a él, uv instala nuestro propio proyecto dentro de `.venv` como si fuera una librería más. Por eso podemos escribir `from vimeo_backend...` desde cualquier sitio, incluidos los tests.

### 5.4 `.gitignore`

Se añadió la línea:

```gitignore
.env
```

Así git nunca sube el archivo con las contraseñas.

### 5.5 `.env.example` y `.env`

`.env.example` (se sube a git, **sin** secretos):

```env
# Supabase Session pooler connection string (same value as DATABASE_URL in Railway)
DATABASE_URL=postgresql://postgres.<project-id>:<password>@aws-1-eu-west-1.pooler.supabase.com:5432/postgres
```

| Línea | Qué significa |
|---|---|
| `# ...` | Un comentario: explica de dónde sale el valor. |
| `DATABASE_URL=...` | La dirección completa para conectarse a la base de datos. Incluye usuario, contraseña, servidor, puerto y nombre de la base de datos. `<project-id>` y `<password>` son huecos que hay que rellenar. |

`.env` es una **copia** de `.env.example` con los valores reales. Solo existe en tu ordenador. En Railway, el mismo valor se pone como variable del servicio.

Se usa el formato `postgresql://` (el mismo que en Railway) para que la variable sea idéntica en los dos sitios. El código lo adapta por dentro.

> En el paso 5 se añaden a `.env.example` las variables de Mux y la de los mensajes de consola (`LOG_LEVEL`). Ver sección 8.

### 5.6 `src/vimeo_backend/core/config.py` — la configuración

```python
1  from functools import lru_cache
2
3  from pydantic_settings import BaseSettings, SettingsConfigDict
4
5
6  class Settings(BaseSettings):
7      model_config = SettingsConfigDict(env_file=".env", extra="ignore")
8
9      database_url: str
10
11     @property
12     def async_database_url(self) -> str:
13         """Return DATABASE_URL using the asyncpg driver required by SQLAlchemy."""
14         for prefix in ("postgresql://", "postgres://"):
15             if self.database_url.startswith(prefix):
16                 return "postgresql+asyncpg://" + self.database_url.removeprefix(prefix)
17         return self.database_url
18
19
20 @lru_cache
21 def get_settings() -> Settings:
22     return Settings()
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `lru_cache`, una herramienta incluida en Python que guarda en memoria el resultado de una función. |
| 2 | Línea en blanco obligatoria (la exige Ruff): separa lo que viene **incluido en Python** de lo que viene de **librerías instaladas**. |
| 3 | Trae `BaseSettings` (la clase que sabe leer la configuración) y `SettingsConfigDict` (para escribir sus opciones) de la librería `pydantic-settings`. |
| 6 | Crea la clase `Settings`, que hereda de `BaseSettings`. Al crearla, lee automáticamente las variables de entorno y, si no están, el archivo `.env`. |
| 7 | Opciones: leer el archivo `.env` y, si contiene variables que la clase no conoce, ignorarlas en vez de dar error. |
| 9 | Declara que existe la variable `DATABASE_URL` y que es texto **obligatorio**. Si falta, el programa no arranca y avisa de cuál falta. |
| 11 | `@property` convierte la función de abajo en algo que se lee como un dato: `settings.async_database_url` (sin paréntesis). |
| 12 | Define `async_database_url`, que devuelve un texto (`-> str`). |
| 13 | Un comentario de documentación que explica qué hace la función. |
| 14 | Recorre los dos formatos posibles de la dirección: `postgresql://` y `postgres://`. |
| 15 | Si la dirección empieza por uno de ellos… |
| 16 | …lo cambia por `postgresql+asyncpg://`. Ese `+asyncpg` le dice a SQLAlchemy qué conector usar. |
| 17 | Si no empieza por ninguno, devuelve la dirección tal cual. |
| 20 | `@lru_cache`: la primera vez que se llama a `get_settings()` lee la configuración; las siguientes devuelve lo ya leído, sin volver a abrir el `.env`. |
| 21-22 | `get_settings()` crea y devuelve la configuración. Es la forma en que el resto del código pide la configuración. |

> En el paso 5 se añaden a `Settings` las opciones de la plataforma de vídeo y `log_level`. El archivo completo actualizado está en la sección 8.

### 5.7 `src/vimeo_backend/db/session.py` — la conexión con la base de datos

```python
1  from collections.abc import AsyncGenerator
2  from typing import Annotated
3
4  from fastapi import Depends, Request
5  from sqlalchemy.ext.asyncio import (
6      AsyncEngine,
7      AsyncSession,
8      async_sessionmaker,
9      create_async_engine,
10 )
11
12 from vimeo_backend.core.config import Settings
13
14
15 def create_engine(settings: Settings) -> AsyncEngine:
16     return create_async_engine(settings.async_database_url, pool_pre_ping=True)
17
18
19 async def get_session(request: Request) -> AsyncGenerator[AsyncSession]:
20     session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
21     async with session_factory() as session:
22         yield session
23
24
25 SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

Dos ideas clave antes de leerlo:

- **Engine:** mantiene un grupo de conexiones abiertas con la base de datos (un *pool*). Abrir una conexión es lento, así que se reutilizan.
- **Sesión:** la "conversación" con la base de datos durante una petición. Cada petición a la API tiene la suya y se cierra al terminar.

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `AsyncGenerator`, un **tipo** que describe una función asíncrona que entrega valores con `yield`. Solo sirve para documentar; no cambia lo que hace el programa. |
| 2 | Trae `Annotated`, que permite añadir información extra a un tipo. |
| 4 | Trae de FastAPI `Depends` (el sistema que "inyecta" cosas en las rutas automáticamente) y `Request` (la petición que está llegando). |F
| 5-10 | Trae de SQLAlchemy cuatro piezas: `create_async_engine` (crea el engine), `AsyncEngine` (su tipo), `async_sessionmaker` (la fábrica de sesiones) y `AsyncSession` (el tipo de una sesión). Los paréntesis solo sirven para repartir el import en varias líneas. |
| 12 | Trae nuestra clase `Settings` de `config.py`. |
| 15 | Define `create_engine`, que recibe la configuración y devuelve un engine. |
| 16 | Crea el engine con la dirección de la base de datos. `pool_pre_ping=True` comprueba que cada conexión sigue viva antes de usarla, porque el *pooler* de Supabase cierra las que llevan tiempo paradas. |
| 19 | Define `get_session`, que recibe la petición y entrega una sesión. |
| 20 | Recoge la fábrica de sesiones que se guardó en la aplicación al arrancar (ver `main.py`). |
| 21 | Crea una sesión nueva. `async with` garantiza que se cierre al terminar, aunque haya un error. |
| 22 | `yield` entrega la sesión a la ruta. Cuando la ruta termina, la función continúa y la sesión se cierra. |
| 25 | `SessionDep` es un atajo: en cualquier ruta, escribir `session: SessionDep` hace que FastAPI llame a `get_session` y nos pase la sesión. |

### 5.8 `src/vimeo_backend/main.py` — la aplicación

```python
1  from collections.abc import AsyncGenerator
2  from contextlib import asynccontextmanager
3
4  from fastapi import FastAPI
5  from sqlalchemy import text
6  from sqlalchemy.ext.asyncio import async_sessionmaker
7
8  from vimeo_backend.core.config import get_settings
9  from vimeo_backend.db.session import SessionDep, create_engine
10
11
12 @asynccontextmanager
13 async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
14     engine = create_engine(get_settings())
15     app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
16     yield
17     await engine.dispose()
18
19
20 app = FastAPI(title="Vimeo Backend", lifespan=lifespan)
21
22
23 @app.get("/health")
24 async def health() -> dict[str, str]:
25     return {"status": "ok"}
26
27
28 @app.get("/health/db")
29 async def health_db(session: SessionDep) -> dict[str, str]:
30     await session.execute(text("select 1"))
31     return {"status": "ok"}
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae el tipo `AsyncGenerator` (igual que en `session.py`). |
| 2 | Trae `asynccontextmanager`, que convierte una función con `yield` en un bloque con un "antes" y un "después". |
| 4 | Trae `FastAPI`, la clase que crea la aplicación. |
| 5 | Trae `text`, que permite escribir una consulta SQL a mano. |
| 6 | Trae la fábrica de sesiones de SQLAlchemy. |
| 8-9 | Traen nuestras piezas: `get_settings` (configuración), `SessionDep` (el atajo para pedir sesión) y `create_engine` (crea el engine). Ojo: ese `create_engine` es el nuestro, de `session.py`. |
| 12-13 | `lifespan` es el código que se ejecuta al **arrancar** la aplicación (antes del `yield`) y al **apagarla** (después del `yield`). |
| 14 | Al arrancar: crea el engine con la configuración. |
| 15 | Crea la fábrica de sesiones y la guarda en `app.state` (un "cajón" de la aplicación) para que `get_session` la encuentre. `expire_on_commit=False` hace que, después de guardar algo, sus datos sigan disponibles sin volver a consultar la base de datos. |
| 16 | Aquí la aplicación está funcionando y atendiendo peticiones. |
| 17 | Al apagar: cierra todas las conexiones con la base de datos de forma ordenada. |
| 20 | Crea la aplicación con su título (aparece en la documentación) y le indica qué hacer al arrancar y apagar. |
| 23 | Declara la ruta `GET /health`. |
| 24-25 | Responde `{"status": "ok"}`. Sirve para saber que la API está viva. **No toca la base de datos.** Es la que usará Railway para comprobar que el servicio funciona. |
| 28 | Declara la ruta `GET /health/db`. |
| 29 | Pide una sesión de base de datos con `SessionDep`. |
| 30 | Envía a la base de datos la consulta más simple posible (`select 1`). Si la conexión falla, aquí salta el error. |
| 31 | Si ha llegado hasta aquí, la base de datos responde: devuelve `{"status": "ok"}`. |

> En el paso 3 se añaden a `main.py` las rutas del catálogo (ver 7.10). En el paso 5, las de vídeos, la plataforma de vídeo y los mensajes de consola (ver sección 8).

### 5.9 Los tests

#### `tests/test_config.py`

```python
1  from vimeo_backend.core.config import Settings
2
3
4  def test_async_database_url_uses_asyncpg_driver() -> None:
5      settings = Settings(database_url="postgresql://user:pass@host:5432/db")
6
7      assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"
8
9
10 def test_async_database_url_accepts_postgres_scheme() -> None:
11     settings = Settings(database_url="postgres://user:pass@host:5432/db")
12
13     assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae la clase que vamos a probar. |
| 4 | Un test es una función cuyo nombre empieza por `test_`. pytest las encuentra y ejecuta solas. Este comprueba el formato `postgresql://`. |
| 5 | Crea una configuración con una dirección **inventada**. Al darla directamente, el test no depende del `.env` ni se conecta a nada. |
| 7 | `assert` significa "esto tiene que ser verdad". Comprueba que la dirección se convirtió al formato de `asyncpg`. Si no, el test falla y pytest muestra los dos valores. |
| 10-13 | Lo mismo con el formato `postgres://`, que usan algunos servicios. |

#### `tests/test_health.py`

```python
1  from fastapi.testclient import TestClient
2
3  from vimeo_backend.main import app
4
5
6  def test_health_returns_ok() -> None:
7      client = TestClient(app)
8
9      response = client.get("/health")
10
11     assert response.status_code == 200
12     assert response.json() == {"status": "ok"}
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `TestClient`, un "navegador falso" que hace peticiones a la aplicación sin arrancar un servidor. |
| 3 | Trae nuestra aplicación. |
| 7 | Crea el navegador falso. Se crea **sin** `with` a propósito: así no se ejecuta el arranque (`lifespan`), no se conecta a la base de datos y el test funciona sin internet. |
| 9 | Hace la petición `GET /health`. |
| 11 | Comprueba que la respuesta tiene el código 200 (que significa "todo bien"). |
| 12 | Comprueba que el contenido es exactamente `{"status": "ok"}`. |

> `/health/db` no tiene test automático porque necesita la base de datos real. Se comprueba a mano (ver sección 11).

---

## 6. Aplicación del patrón de 4 capas al proyecto

A partir del paso 3, cada parte del backend se organiza en **4 capas**. Cada capa tiene **un solo trabajo** y no se mete en el de las demás. Este apartado explica de dónde sale la idea, qué hace cada capa y cómo se ve en el código real del proyecto.

### 6.1 De dónde viene: el patrón MVC

Muchas aplicaciones web se organizan con el patrón **MVC** (Modelo-Vista-Controlador):

| Pieza clásica | Qué hace en una web tradicional |
|---|---|
| **Modelo** | Los datos y cómo se guardan. |
| **Vista** | Lo que ve el usuario: la pantalla, el HTML. |
| **Controlador** | Recibe lo que pide el usuario, consulta el modelo y elige qué vista mostrar. |

Nuestro backend es una **API**: no dibuja pantallas, responde con **JSON**. Por eso el patrón se adapta un poco, y además se le añade una cuarta capa.

### 6.2 Las 4 capas de un vistazo

| # | Capa | Equivale en MVC a… | Archivo en el proyecto | Su único trabajo |
|---|---|---|---|---|
| 1 | **Router** | Controlador | `catalog/router.py` | Recibir la petición HTTP y decidir qué hacer con ella |
| 2 | **Schema** (Pydantic) | Vista | `catalog/schemas.py` | Definir y validar la forma de los datos que entran y salen |
| 3 | **Model** (SQLAlchemy) | Modelo | `catalog/models.py`, `videos/models.py` | Representar las tablas de la base de datos |
| 4 | **Service** | — (capa añadida) | `catalog/service.py` | Aplicar las reglas de negocio |

Una comparación con un restaurante:

| Capa | En el restaurante |
|---|---|
| Router | El **camarero**: toma nota de lo que pides, lo pasa a cocina y te trae el plato. No cocina. |
| Schema | La **carta** y la **presentación del plato**: qué se puede pedir, cómo hay que pedirlo y cómo llega a la mesa. |
| Service | El **cocinero**: sabe las recetas y las reglas ("no hay dos platos con el mismo nombre", "no se puede quitar un ingrediente que se está usando"). No habla con los clientes. |
| Model | La **despensa**: dónde y cómo se guardan los ingredientes. |

### 6.3 Capa 1 — Routers (el Controlador)

**Qué hacen:** reciben la petición HTTP (método, dirección, datos), llaman a quien sabe resolverla (el servicio) y traducen el resultado a una respuesta HTTP: un código (200, 201, 404, 409…) y un JSON.

**Lo que SÍ saben:** HTTP. Rutas, métodos (`GET`, `POST`…), códigos de respuesta.
**Lo que NO saben:** SQL ni las reglas de negocio. Un router nunca escribe una consulta a la base de datos.

Ejemplo real (`catalog/router.py`):

```python
@admin_router.post("/{kind}", status_code=status.HTTP_201_CREATED)
async def create_catalog_item(kind: CatalogKind, payload: CatalogItemIn, session: SessionDep) -> CatalogItemOut:
    try:
        item = await service.create_item(session, kind, payload.name)
    except service.CatalogNameTakenError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Name already exists") from None
    return CatalogItemOut.model_validate(item)
```

Fíjate en que el router **no comprueba** si el nombre está repetido. Se lo pide al servicio y, si el servicio avisa de que está repetido, el router lo traduce al idioma de HTTP: **409**.

### 6.4 Capa 2 — Schemas (Pydantic): la "Vista" de una API

**Qué hacen:** definen la **forma** de los datos que entran y salen, y las **reglas** que deben cumplir.

**Por qué sustituyen a la Vista:** en una web clásica, la vista es la pantalla que ve el usuario. En una API, quien recibe la respuesta es otro programa (el frontend), y lo que "ve" es **la estructura del JSON**. El schema es justo eso: el diseño de lo que ve el cliente.

Tienen dos caras:

| Cara | Ejemplo en el proyecto | Qué consigue |
|---|---|---|
| **Entrada** (lo que llega) | `CatalogItemIn` | Si el nombre está vacío o es demasiado largo, FastAPI responde **422** sola, **antes** de ejecutar nuestro código. |
| **Salida** (lo que se envía) | `CatalogItemOut`, `CatalogOut` | Solo se envían los campos elegidos (`id` y `name`). `created_at`, por ejemplo, nunca sale aunque esté en la base de datos. |

Ejemplo real (`catalog/schemas.py`):

```python
CatalogName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class CatalogItemIn(BaseModel):
    name: CatalogName
```

Como regalo, FastAPI usa los schemas para generar la documentación de `/docs`: los ejemplos de JSON que aparecen allí salen de aquí.

### 6.5 Capa 3 — Models (SQLAlchemy): el Modelo

**Qué hacen:** describen en Python las tablas de la base de datos. Gracias a ellos, el código trabaja con objetos (`Style(name="Tango")`) en lugar de escribir SQL a mano.

**Lo que SÍ saben:** cómo es cada tabla: columnas, tipos, claves foráneas.
**Lo que NO saben:** nada de HTTP ni de validar lo que escribe el usuario.

Ejemplo real (`catalog/models.py`):

```python
class Style(CatalogItem):
    __tablename__ = "styles"
```

> En este proyecto las tablas se crean a mano en Supabase. Los modelos **no crean nada**: solo describen lo que ya existe para poder leerlo y escribirlo.

**Model y Schema no son lo mismo**, aunque se parezcan:

| | Model (`Style`) | Schema (`CatalogItemOut`) |
|---|---|---|
| Describe… | la **tabla** de la base de datos | el **JSON** de la API |
| Campos | `id`, `name`, `created_at` | `id`, `name` |
| Lo usa… | el servicio, para leer y guardar | el router, para validar y responder |

Tenerlos separados permite cambiar uno sin romper el otro. Por ejemplo, se puede añadir una columna interna a la tabla sin que aparezca en la API.

### 6.6 Capa 4 — Services: las reglas de negocio

**Qué hacen:** contienen la **lógica de negocio**, es decir, las reglas propias de nuestra aplicación:

- "No puede haber dos estilos con el mismo nombre, sin distinguir mayúsculas."
- "No se puede borrar un artista si algún vídeo lo usa."

**Dónde está:** entre el Router y el Model. El router le pide cosas y el servicio usa los modelos para leer y guardar.

**Es una capa añadida por convención.** FastAPI no la exige: se podría escribir todo dentro de las funciones del router. La añadimos para **no mezclar la gestión de la petición HTTP con las reglas de negocio**.

**Lo que SÍ sabe:** las reglas y cómo usar la base de datos.
**Lo que NO sabe:** nada de HTTP. Nunca usa `HTTPException` ni códigos como 404. Cuando algo va mal, lanza un **error propio** con un nombre claro (`CatalogNameTakenError`) y deja que el router decida la respuesta.

Ejemplo real (`catalog/service.py`):

```python
async def create_item(session: AsyncSession, kind: CatalogKind, name: str) -> CatalogItem:
    model = MODELS[kind]
    await _ensure_name_available(session, model, name)
    item = model(name=name)
    session.add(item)
    await session.commit()
    return item
```

### 6.7 El recorrido completo de una petición

Qué pasa cuando el admin envía `POST /admin/catalog/style` con `{"name": "  Tango  "}`:

```
  Cliente (navegador / frontend)
        │  POST /admin/catalog/style   {"name": "  Tango  "}
        ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 2. SCHEMA  CatalogItemIn valida el JSON y limpia el nombre: "Tango"   │
│            (si estuviera vacío → 422 y aquí se acaba todo)            │
└─────────────────────────────────────────────────────────────────────┘
        ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 1. ROUTER  create_catalog_item recibe kind=STYLE y name="Tango"       │
│            y llama a service.create_item(...)                         │
└─────────────────────────────────────────────────────────────────────┘
        ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 4. SERVICE create_item comprueba que no exista "tango"                │
│            (si existe → lanza CatalogNameTakenError)                  │
│            y crea Style(name="Tango")                                 │
└─────────────────────────────────────────────────────────────────────┘
        ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 3. MODEL   Style se traduce a: INSERT INTO styles (name) ...          │
│            PostgreSQL (Supabase) lo guarda y le da un id              │
└─────────────────────────────────────────────────────────────────────┘
        ▼  (vuelta)
  SERVICE devuelve el objeto Style (ya con su id)
  ROUTER  lo convierte con el SCHEMA CatalogItemOut
        ▼
  Cliente recibe:  201  {"id": 7, "name": "Tango"}
```

Y si el nombre ya existía:

```
SERVICE lanza CatalogNameTakenError  ──►  ROUTER lo captura  ──►  409 "Name already exists"
```

### 6.8 Las reglas de oro

| Regla | Por qué |
|---|---|
| El router **no** escribe consultas a la base de datos. | Si mañana cambia cómo se guardan los datos, los routers no se tocan. |
| El servicio **no** sabe nada de HTTP. | La misma lógica se podría usar desde otro sitio (un script, una tarea programada) sin cambiarla. |
| El schema **no** toca la base de datos. | Solo comprueba la forma de los datos. Las reglas que necesitan consultar la base de datos (como "nombre repetido") van en el servicio. |
| El model **no** valida lo que escribe el usuario. | Eso ya lo hizo el schema antes. |

### 6.9 Por qué compensa: la prueba en nuestros tests

Las capas separadas no son solo orden: permiten **probar cada parte por separado**. En `tests/test_catalog.py` se sustituye el servicio por uno falso (ver 7.11) y se comprueba el router **sin base de datos**. Si el router tuviera las consultas SQL dentro, no se podría.

### 6.10 Cómo se organizan las carpetas

El código se agrupa **por funcionalidad**. Cada funcionalidad tiene su carpeta, y dentro de ella sus capas:

```
src/vimeo_backend/
├─ catalog/          ← funcionalidad: catálogo
│  ├─ router.py      ← capa 1
│  ├─ schemas.py     ← capa 2
│  ├─ models.py      ← capa 3
│  └─ service.py     ← capa 4
└─ videos/           ← funcionalidad: vídeos (de momento solo el modelo; el resto llega en el paso 5)
   └─ models.py
```

Así, todo lo del catálogo está junto, y en el paso 5 los vídeos tendrán la misma estructura.

---

## 7. Paso 3 — Modelos de las tablas y gestión del catálogo

Objetivo: que el administrador pueda **ver, crear, renombrar y borrar** artistas, estilos, tipos de clase y brandings desde la API, siguiendo las 4 capas del apartado 6.

### 7.1 Las rutas nuevas

| Método | Ruta | Qué hace | Respuestas posibles |
|---|---|---|---|
| GET | `/catalog` | Devuelve las 4 listas | 200 |
| POST | `/admin/catalog/{kind}` | Crea un elemento | 201 creado · 409 nombre repetido · 422 datos no válidos |
| PATCH | `/admin/catalog/{kind}/{item_id}` | Cambia el nombre | 200 · 404 no existe · 409 nombre repetido · 422 |
| DELETE | `/admin/catalog/{kind}/{item_id}` | Borra | 204 borrado · 404 no existe · 409 lo usa algún vídeo |

`{kind}` es el tipo de catálogo y se escribe **en singular**: `artist`, `style`, `class_type` o `branding`. Por ejemplo: `POST /admin/catalog/style`. Como las 4 tablas son iguales, **una sola ruta sirve para las cuatro**.

Los códigos HTTP son números estándar que indican cómo ha ido la petición: los que empiezan por 2 son éxito y los que empiezan por 4 indican un problema con lo que se ha pedido.

> ⚠️ De momento, las rutas `/admin/...` **no están protegidas**: cualquiera que conozca la dirección puede usarlas. Se protegen en el paso 4. *(Hecho: ver 9.12.)*

### 7.2 Archivos nuevos y modificados

```
src/vimeo_backend/
├─ db/base.py            # NUEVO: clase común de todos los modelos
├─ catalog/              # NUEVO
│  ├─ models.py          #   capa 3: las 4 tablas de catálogo
│  ├─ schemas.py         #   capa 2: forma de los datos
│  ├─ service.py         #   capa 4: la lógica
│  └─ router.py          #   capa 1: las rutas
├─ videos/               # NUEVO
│  └─ models.py          #   capa 3: la tabla videos
└─ main.py               # CAMBIA: registra las rutas nuevas
tests/
├─ conftest.py           # NUEVO: piezas comunes de los tests
└─ test_catalog.py       # NUEVO: tests de las rutas del catálogo
.gitignore               # CAMBIA: se añade .vscode
pyproject.toml           # CAMBIA: line-length pasa a 120
```

> Las carpetas `catalog/` y `videos/` no tienen `__init__.py`. Desde Python 3.3, una carpeta sin `__init__.py` también se puede importar (se llama *paquete de espacio de nombres*), por eso todo funciona. Si se quiere que sean iguales que `core/` y `db/`, se puede añadir un `__init__.py` vacío en cada una.

---

### 7.3 `src/vimeo_backend/db/base.py`

```python
1  from sqlalchemy.orm import DeclarativeBase
2
3
4  class Base(DeclarativeBase):
5      pass
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `DeclarativeBase` de SQLAlchemy: la pieza que permite describir tablas con clases de Python. |
| 4 | Crea nuestra clase `Base`. **Todos los modelos heredan de ella.** Así SQLAlchemy tiene un registro común con todas las tablas, y una tabla puede encontrar a otra (por ejemplo, `videos` encuentra `artists` para su clave foránea). |
| 5 | `pass` significa "no añado nada más". La clase solo existe para ser la base común. |

---

### 7.4 `src/vimeo_backend/catalog/models.py` (capa 3)

```python
1  from datetime import datetime
2
3  from sqlalchemy import BigInteger, DateTime, Identity, Text, func
4  from sqlalchemy.orm import Mapped, mapped_column
5
6  from vimeo_backend.db.base import Base
7
8
9  class CatalogItem(Base):
10     __abstract__ = True
11     id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
12     name: Mapped[str] = mapped_column(Text, unique=True)
13     created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
14
15
16 class Artist(CatalogItem):
17     __tablename__ = "artists"
18
19
20 class Style(CatalogItem):
21     __tablename__ = "styles"
22
23
24 class ClassType(CatalogItem):
25     __tablename__ = "class_types"
26
27
28 class Branding(CatalogItem):
29     __tablename__ = "brandings"
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `datetime`, el tipo de Python para fechas con hora. |
| 3 | Trae de SQLAlchemy los tipos de columna de PostgreSQL: `BigInteger` (número grande, `int8`), `DateTime` (fecha y hora), `Identity` (número automático), `Text` (texto) y `func` (para usar funciones de la base de datos, como `now()`). |
| 4 | Trae `Mapped` (indica el tipo de dato en Python) y `mapped_column` (describe la columna en la base de datos). |
| 6 | Trae nuestra clase común `Base`. |
| 9 | Crea `CatalogItem`, una **plantilla** con lo que tienen en común las 4 tablas de catálogo. |
| 10 | `__abstract__ = True` (con **dos** guiones bajos a cada lado): esta clase **no es una tabla**. Solo sirve para que otras la hereden. |
| 11 | Columna `id`: un número que en la base de datos es `int8`, se genera solo (`Identity()`, con paréntesis) y es la clave principal (`primary_key=True`), es decir, el identificador único de cada fila. |
| 12 | Columna `name`: un texto único (`unique=True`). Como el tipo es `Mapped[str]` y no `Mapped[str \| None]`, es **obligatorio**. |
| 13 | Columna `created_at`: una fecha con zona horaria (`timezone=True`). Si al crear la fila no se indica, la base de datos pone la hora actual (`server_default=func.now()`). |
| 16-17 | `Artist` hereda de la plantilla (así tiene `id`, `name` y `created_at`) y dice que su tabla en Supabase se llama `artists`. |
| 20-21 | Lo mismo para `Style` → tabla `styles`. |
| 24-25 | Lo mismo para `ClassType` → tabla `class_types`. |
| 28-29 | Lo mismo para `Branding` → tabla `brandings`. |

---

### 7.5 `src/vimeo_backend/videos/models.py` (capa 3)

```python
1  from datetime import datetime
2
3  from sqlalchemy import (
4      BigInteger,
5      DateTime,
6      ForeignKey,
7      Identity,
8      Text,
9      func,
10     true,
11 )
12 from sqlalchemy.orm import Mapped, mapped_column
13
14 from vimeo_backend.db.base import Base
15
16
17 class Video(Base):
18     __tablename__ = "videos"
19
20     id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
21     title: Mapped[str] = mapped_column(Text)
22     description: Mapped[str | None] = mapped_column(Text)
23     artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="RESTRICT"), index=True)
24     style_id: Mapped[int] = mapped_column(ForeignKey("styles.id", ondelete="RESTRICT"), index=True)
25     class_type_id: Mapped[int] = mapped_column(ForeignKey("class_types.id", ondelete="RESTRICT"), index=True)
26     branding_id: Mapped[int] = mapped_column(ForeignKey("brandings.id", ondelete="RESTRICT"), index=True)
27     vimeo_id: Mapped[str] = mapped_column(Text, unique=True)
28     thumbnail_url: Mapped[str | None] = mapped_column(Text)
29     is_published: Mapped[bool] = mapped_column(server_default=true())
30     status: Mapped[str] = mapped_column(Text, server_default="uploading")
31     created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
32     updated_at: Mapped[datetime] = mapped_column(
33         DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
34     )
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae el tipo `datetime`. |
| 3-11 | Trae los tipos de columna que necesita esta tabla. Además de los del catálogo: `ForeignKey` (clave foránea) y `true` (el valor "verdadero" de la base de datos). Los paréntesis reparten el import en varias líneas. |
| 12 | Trae `Mapped` y `mapped_column`. |
| 14 | Trae la clase común `Base`. |
| 17-18 | Crea el modelo `Video` para la tabla `videos` de Supabase. |
| 20 | `id`: número automático, clave principal. `always=True` significa "el número lo pone **siempre** la base de datos, nunca nosotros". Como los modelos no crean tablas, en la práctica no cambia nada. |
| 21 | `title`: texto obligatorio. |
| 22 | `description`: texto **opcional**. El `\| None` significa "puede estar vacío". |
| 23 | `artist_id`: clave foránea a `artists.id`. `ondelete="RESTRICT"` refleja que no se puede borrar un artista que use algún vídeo. `index=True` refleja el índice creado en Supabase (un índice hace que buscar por esa columna sea rápido). No se indica el tipo: lo copia de la columna a la que apunta. |
| 24-26 | Lo mismo para estilo, tipo de clase y branding. |
| 27 | `vimeo_id`: texto obligatorio y único. El identificador del vídeo en Vimeo. |
| 28 | `thumbnail_url`: texto opcional (la dirección de la miniatura). |
| 29 | `is_published`: sí/no (`bool`). Por defecto, sí (`true()`). No hace falta indicar el tipo de columna: SQLAlchemy lo deduce de `bool`. |
| 30 | `status`: texto obligatorio. Si no se indica, la base de datos pone `uploading`. |
| 31 | `created_at`: fecha de creación, la pone la base de datos. |
| 32-34 | `updated_at`: fecha de última modificación. `onupdate=func.now()` hace que, **cada vez que el backend modifique un vídeo, se actualice sola** con la hora actual. |

> En este paso, `Video` solo se usa para comprobar si un elemento del catálogo está en uso antes de borrarlo. La gestión de vídeos llega en el paso 5.
>
> **Actualizado en el paso 5:** este es el modelo tal como quedó en el paso 3. En el paso 5, `vimeo_id` se cambió por `provider_video_id` y se añadieron `provider`, `provider_upload_id`, `playback_id`, `duration_seconds` y `size_bytes`. El modelo actual está en la sección 8.

---

### 7.6 `src/vimeo_backend/catalog/schemas.py` (capa 2)

```python
1  from enum import StrEnum
2  from typing import Annotated
3
4  from pydantic import BaseModel, ConfigDict, StringConstraints
5
6  CatalogName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
7
8
9  class CatalogKind(StrEnum):
10     ARTIST = "artist"
11     STYLE = "style"
12     CLASS_TYPE = "class_type"
13     BRANDING = "branding"
14
15
16 class CatalogItemIn(BaseModel):
17     name: CatalogName
18
19
20 class CatalogItemOut(BaseModel):
21     model_config = ConfigDict(from_attributes=True)
22
23     id: int
24     name: str
25
26
27 class CatalogOut(BaseModel):
28     artists: list[CatalogItemOut]
29     styles: list[CatalogItemOut]
30     class_types: list[CatalogItemOut]
31     brandings: list[CatalogItemOut]
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `StrEnum`: una lista cerrada de valores de texto permitidos. |
| 2 | Trae `Annotated`, para añadir reglas a un tipo. |
| 4 | Trae de Pydantic (la librería de validación que usa FastAPI): `BaseModel` (la base de todo schema), `ConfigDict` (opciones) y `StringConstraints` (reglas para textos). |
| 6 | Define `CatalogName`: un texto con tres reglas. `strip_whitespace=True` quita los espacios del principio y del final (`"  Salsa "` → `"Salsa"`). `min_length=1`: al menos 1 carácter (así `"   "` no vale, porque tras quitar los espacios queda vacío). `max_length=255`: como mucho 255. Si no se cumple, la API responde **422** sola. |
| 9 | Crea `CatalogKind`, la lista de tipos de catálogo válidos. |
| 10-13 | Los 4 valores. A la izquierda, el nombre que usamos en el código (`CatalogKind.STYLE`); a la derecha, el texto que va en la URL (`style`). Si alguien pide `/admin/catalog/colors`, la API responde 422. Además, en `/docs` aparece un desplegable con los 4. |
| 16-17 | `CatalogItemIn`: lo que **entra** al crear o renombrar. Solo un campo, `name`, con las reglas de `CatalogName`. Ejemplo: `{"name": "Tango"}`. |
| 20 | `CatalogItemOut`: lo que **sale** al devolver un elemento. |
| 21 | `from_attributes=True` permite crear este schema directamente a partir de un modelo de la base de datos (lee `item.id` e `item.name`). |
| 23-24 | Los campos que se devuelven: `id` y `name`. La fecha de creación no se envía porque el frontend no la necesita. Ejemplo: `{"id": 3, "name": "Tango"}`. |
| 27-31 | `CatalogOut`: la respuesta de `GET /catalog`. Cuatro listas, una por tipo de catálogo. Aquí las claves van en **plural** (`artists`, `styles`…) porque cada una es una lista. |

---

### 7.7 `src/vimeo_backend/catalog/service.py` (capa 4)

```python
1  from collections.abc import Sequence
2
3  from sqlalchemy import func, select
4  from sqlalchemy.ext.asyncio import AsyncSession
5  from sqlalchemy.orm import InstrumentedAttribute
6
7  from vimeo_backend.catalog.models import Artist, Branding, CatalogItem, ClassType, Style
8  from vimeo_backend.catalog.schemas import CatalogKind
9  from vimeo_backend.videos.models import Video
10
11 MODELS: dict[CatalogKind, type[CatalogItem]] = {
12     CatalogKind.ARTIST: Artist,
13     CatalogKind.STYLE: Style,
14     CatalogKind.CLASS_TYPE: ClassType,
15     CatalogKind.BRANDING: Branding,
16 }
17
18 VIDEO_COLUMNS: dict[CatalogKind, InstrumentedAttribute[int]] = {
19     CatalogKind.ARTIST: Video.artist_id,
20     CatalogKind.STYLE: Video.style_id,
21     CatalogKind.CLASS_TYPE: Video.class_type_id,
22     CatalogKind.BRANDING: Video.branding_id,
23 }
24
25
26 class CatalogItemNotFoundError(Exception):
27     pass
28
29
30 class CatalogNameTakenError(Exception):
31     pass
32
33
34 class CatalogItemInUseError(Exception):
35     pass
36
37
38 async def list_catalog_items(session: AsyncSession, kind: CatalogKind) -> Sequence[CatalogItem]:
39     model = MODELS[kind]
40     result = await session.scalars(select(model).order_by(model.name))
41     return result.all()
42
43
44 async def create_item(session: AsyncSession, kind: CatalogKind, name: str) -> CatalogItem:
45     model = MODELS[kind]
46     await _ensure_name_available(session, model, name)
47     item = model(name=name)
48     session.add(item)
49     await session.commit()
50     return item
51
52
53 async def update_item(session: AsyncSession, kind: CatalogKind, item_id: int, name: str) -> CatalogItem:
54     item = await _get_item(session, kind, item_id)
55     await _ensure_name_available(session, MODELS[kind], name, exclude_id=item_id)
56     item.name = name
57     await session.commit()
58     return item
59
60
61 async def delete_item(session: AsyncSession, kind: CatalogKind, item_id: int) -> None:
62     item = await _get_item(session, kind, item_id)
63     videos_using_item = await session.scalar(
64         select(func.count()).select_from(Video).where(VIDEO_COLUMNS[kind] == item_id)
65     )
66     if videos_using_item:
67         raise CatalogItemInUseError
68     await session.delete(item)
69     await session.commit()
70
71
72 async def _get_item(session: AsyncSession, kind: CatalogKind, item_id: int) -> CatalogItem:
73     item = await session.get(MODELS[kind], item_id)
74     if item is None:
75         raise CatalogItemNotFoundError
76     return item
77
78
79 async def _ensure_name_available(
80     session: AsyncSession,
81     model: type[CatalogItem],
82     name: str,
83     exclude_id: int | None = None,
84 ) -> None:
85     query = select(model.id).where(func.lower(model.name) == name.lower())
86     if exclude_id is not None:
87         query = query.where(model.id != exclude_id)
88     if await session.scalar(query) is not None:
89         raise CatalogNameTakenError
```

**Los imports y las tablas de traducción**

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `Sequence`, un tipo que significa "una lista (o algo parecido) que solo se lee". |
| 3 | Trae de SQLAlchemy `select` (para construir consultas `SELECT`) y `func` (para usar funciones de la base de datos como `count()` o `lower()`). |
| 4 | Trae el tipo `AsyncSession` (la sesión con la base de datos). |
| 5 | Trae `InstrumentedAttribute`, el tipo de una columna de un modelo (por ejemplo, `Video.artist_id`). Solo sirve para documentar. |
| 7 | Trae los modelos del catálogo. |
| 8 | Trae la lista de tipos de catálogo. |
| 9 | Trae el modelo `Video`, para saber si un elemento está en uso. |
| 11-16 | `MODELS` es un **diccionario de traducción**: dado el tipo de la URL, da el modelo. Por ejemplo, `MODELS[CatalogKind.STYLE]` es `Style`. **Gracias a esto, cada función de abajo sirve para las 4 tablas**: sin él harían falta 16 funciones casi iguales (4 acciones × 4 tablas). |
| 18-23 | `VIDEO_COLUMNS`: dado el tipo, da la columna de `videos` que apunta a esa tabla. Por ejemplo, para `style` es `Video.style_id`. |

**Los errores propios**

| Línea | Qué hace y por qué |
|---|---|
| 26-27 | `CatalogItemNotFoundError`: "el elemento no existe". |
| 30-31 | `CatalogNameTakenError`: "ya hay otro elemento con ese nombre". |
| 34-35 | `CatalogItemInUseError`: "no se puede borrar porque lo usa algún vídeo". |

Heredan de `Exception` (el error genérico de Python) y no añaden nada (`pass`): su nombre ya dice qué ha pasado. El servicio solo **avisa** del problema; el router decide qué respuesta HTTP dar (regla de oro del apartado 6.8).

**`list_catalog_items`: listar**

| Línea | Qué hace y por qué |
|---|---|
| 38 | Función asíncrona (`async`) que recibe la sesión y el tipo, y devuelve una lista de elementos. |
| 39 | Busca el modelo que corresponde al tipo. |
| 40 | Construye la consulta "selecciona todos los elementos de esa tabla, ordenados por nombre" y la ejecuta. `await` espera la respuesta de la base de datos sin bloquear el servidor. `scalars` indica que queremos los objetos tal cual. |
| 41 | Devuelve todos los resultados como lista. |

**`create_item`: crear**

| Línea | Qué hace y por qué |
|---|---|
| 44 | Recibe la sesión, el tipo y el nombre. Devuelve el elemento creado. |
| 45 | Busca el modelo. |
| 46 | Comprueba que el nombre no esté ya en uso. Si lo está, salta `CatalogNameTakenError` y la función se detiene aquí. |
| 47 | Crea el objeto nuevo en memoria, por ejemplo `Style(name="Tango")`. Todavía no está en la base de datos. |
| 48 | Lo apunta en la sesión: "esto hay que guardarlo". |
| 49 | `commit` lo guarda de verdad en la base de datos. Al guardar, PostgreSQL le asigna su `id`. |
| 50 | Devuelve el elemento, ya con su `id`. |

**`update_item`: renombrar**

| Línea | Qué hace y por qué |
|---|---|
| 53 | Recibe la sesión, el tipo, el id y el nombre nuevo. |
| 54 | Busca el elemento. Si no existe, salta `CatalogItemNotFoundError`. |
| 55 | Comprueba que **ningún otro** elemento tenga ese nombre. `exclude_id=item_id` se excluye a sí mismo, para que renombrar "Salsa" a "salsa" funcione. |
| 56 | Cambia el nombre en el objeto. |
| 57 | Guarda el cambio en la base de datos. |
| 58 | Devuelve el elemento actualizado. |

**`delete_item`: borrar**

| Línea | Qué hace y por qué |
|---|---|
| 61 | Recibe la sesión, el tipo y el id. No devuelve nada (`None`). |
| 62 | Busca el elemento. Si no existe, salta `CatalogItemNotFoundError`. |
| 63-65 | Cuenta cuántos vídeos lo usan: "cuenta (`count`) las filas de la tabla `videos` (`select_from(Video)`) cuya columna correspondiente sea igual a este id". El orden importa: primero `select(func.count())` se cierra, y **después** va `.select_from(Video)`. |
| 66-67 | Si hay alguno, lanza `CatalogItemInUseError`. Supabase también lo impediría por el `RESTRICT` de la clave foránea, pero comprobándolo antes damos un mensaje claro en vez de un error técnico. |
| 68 | Marca el elemento para borrarlo. |
| 69 | Confirma el borrado en la base de datos. |

**Las funciones de ayuda** (empiezan por `_`, que en Python significa "de uso interno de este archivo")

| Línea | Qué hace y por qué |
|---|---|
| 72 | `_get_item`: busca un elemento por su id. |
| 73 | `session.get` busca por clave principal. Si no lo encuentra, devuelve `None` (nada). |
| 74-75 | Si no existe, lanza `CatalogItemNotFoundError`. |
| 76 | Si existe, lo devuelve. |
| 79-84 | `_ensure_name_available`: comprueba que un nombre esté libre. `exclude_id` es opcional (`= None`): si se indica, ese elemento no cuenta. |
| 85 | Construye la consulta "busca el id de algún elemento cuyo nombre, en minúsculas, sea igual al nombre nuevo en minúsculas". Así **"Salsa" y "salsa" se consideran el mismo nombre**. |
| 86-87 | Si hay que excluir un elemento, añade la condición "y que no sea este". |
| 88-89 | Ejecuta la consulta. Si encuentra algo (no es `None`), el nombre está ocupado y lanza `CatalogNameTakenError`. |

---

### 7.8 `src/vimeo_backend/catalog/router.py` (capa 1)

```python
1  from collections.abc import Sequence
2
3  from fastapi import APIRouter, HTTPException, status
4
5  from vimeo_backend.catalog import service
6  from vimeo_backend.catalog.models import CatalogItem
7  from vimeo_backend.catalog.schemas import CatalogItemIn, CatalogItemOut, CatalogKind, CatalogOut
8  from vimeo_backend.db.session import SessionDep
9
10 public_router = APIRouter(prefix="/catalog", tags=["Catalog"])
11 admin_router = APIRouter(prefix="/admin/catalog", tags=["Admin Catalog"])
12
13
14 def _to_out(items: Sequence[CatalogItem]) -> list[CatalogItemOut]:
15     return [CatalogItemOut.model_validate(item) for item in items]
16
17
18 @public_router.get("")
19 async def get_catalog(session: SessionDep) -> CatalogOut:
20     return CatalogOut(
21         artists=_to_out(await service.list_catalog_items(session, CatalogKind.ARTIST)),
22         styles=_to_out(await service.list_catalog_items(session, CatalogKind.STYLE)),
23         class_types=_to_out(await service.list_catalog_items(session, CatalogKind.CLASS_TYPE)),
24         brandings=_to_out(await service.list_catalog_items(session, CatalogKind.BRANDING)),
25     )
26
27
28 @admin_router.post("/{kind}", status_code=status.HTTP_201_CREATED)
29 async def create_catalog_item(kind: CatalogKind, payload: CatalogItemIn, session: SessionDep) -> CatalogItemOut:
30     try:
31         item = await service.create_item(session, kind, payload.name)
32     except service.CatalogNameTakenError:
33         raise HTTPException(status.HTTP_409_CONFLICT, "Name already exists") from None
34     return CatalogItemOut.model_validate(item)
35
36
37 @admin_router.patch("/{kind}/{item_id}")
38 async def update_catalog_item(
39     kind: CatalogKind, item_id: int, payload: CatalogItemIn, session: SessionDep
40 ) -> CatalogItemOut:
41     try:
42         item = await service.update_item(session, kind, item_id, payload.name)
43     except service.CatalogItemNotFoundError:
44         raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found") from None
45     except service.CatalogNameTakenError:
46         raise HTTPException(status.HTTP_409_CONFLICT, "Name already exists") from None
47     return CatalogItemOut.model_validate(item)
48
49
50 @admin_router.delete("/{kind}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
51 async def delete_catalog_item(kind: CatalogKind, item_id: int, session: SessionDep) -> None:
52     try:
53         await service.delete_item(session, kind, item_id)
54     except service.CatalogItemNotFoundError:
55         raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found") from None
56     except service.CatalogItemInUseError:
57         raise HTTPException(status.HTTP_409_CONFLICT, "Item is used by one or more videos") from None
```

**Imports y routers**

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae el tipo `Sequence`. |
| 3 | Trae de FastAPI: `APIRouter` (un grupo de rutas), `HTTPException` (para responder con un error HTTP) y `status` (los códigos HTTP con nombre, más fáciles de leer que los números). |
| 5 | Trae el módulo `service` entero. Las funciones se llaman como `service.create_item(...)`; así se ve claramente de dónde vienen, y los tests pueden sustituirlas. |
| 6 | Trae el tipo `CatalogItem`. |
| 7 | Trae los schemas. |
| 8 | Trae el atajo `SessionDep` para pedir una sesión de base de datos. |
| 10 | `public_router`: el grupo de rutas públicas. Todas empiezan por `/catalog`. `tags` agrupa estas rutas bajo el título "Catalog" en `/docs`. |
| 11 | `admin_router`: el grupo de rutas de administración. Todas empiezan por `/admin/catalog`. Están separadas para que, en el paso 4, se pueda proteger con login **todo el grupo de una vez**. |
| 14-15 | `_to_out`: convierte una lista de modelos de la base de datos en una lista de `CatalogItemOut` (`{"id", "name"}`). `[... for item in items]` significa "haz esto con cada elemento de la lista". |

**`GET /catalog`**

| Línea | Qué hace y por qué |
|---|---|
| 18 | Declara una ruta GET en el grupo público. `""` significa "la raíz del grupo", es decir, `/catalog`. |
| 19 | La función recibe una sesión (la da FastAPI gracias a `SessionDep`) y devuelve un `CatalogOut`. Ese tipo de retorno le dice a FastAPI qué JSON enviar y cómo documentarlo. |
| 20-25 | Pide al servicio las 4 listas, **una detrás de otra** (cada `await` espera a la anterior, porque una sesión no admite dos consultas a la vez), las convierte y las devuelve juntas. |

**`POST /admin/catalog/{kind}`: crear**

| Línea | Qué hace y por qué |
|---|---|
| 28 | Ruta POST. `{kind}` es una parte variable de la URL. `status_code=...201_CREATED`: si todo va bien, responde 201 ("creado") en lugar del 200 normal. |
| 29 | Los parámetros se rellenan solos: `kind` sale de la URL (y debe ser uno de los 4 tipos), `payload` sale del JSON enviado (ya validado y limpio gracias al schema) y `session` sale de `SessionDep`. |
| 30-31 | `try`: "intenta esto". Llama al servicio para crear el elemento. |
| 32-33 | `except`: "si salta este error…". Si el nombre está repetido, responde 409 ("conflicto") con el mensaje "Name already exists". `from None` evita que el error original aparezca en los registros, porque ya lo hemos traducido (Ruff lo exige). |
| 34 | Si ha ido bien, convierte el elemento a `{"id", "name"}` y lo devuelve. |

**`PATCH /admin/catalog/{kind}/{item_id}`: renombrar**

| Línea | Qué hace y por qué |
|---|---|
| 37 | Ruta PATCH (se usa para modificar algo que ya existe). |
| 38-40 | `item_id: int`: el id de la URL se convierte en número. Si alguien pone `/style/abc`, responde 422. |
| 41-42 | Intenta renombrar. |
| 43-44 | Si no existe, responde 404 ("no encontrado"). |
| 45-46 | Si el nombre está repetido, responde 409. |
| 47 | Si ha ido bien, devuelve el elemento con el nombre nuevo. |

**`DELETE /admin/catalog/{kind}/{item_id}`: borrar**

| Línea | Qué hace y por qué |
|---|---|
| 50 | Ruta DELETE. Si va bien, responde 204 ("hecho, sin contenido"). |
| 51 | Recibe el tipo, el id y la sesión. No devuelve nada. |
| 52-53 | Intenta borrar. |
| 54-55 | Si no existe, responde 404. |
| 56-57 | Si algún vídeo lo usa, responde 409 con el mensaje "Item is used by one or more videos". |

> Los mensajes de error están en inglés, como el resto del código.

---

### 7.9 Otros cambios

**`.gitignore`**: se añade la línea `.vscode`. Esa carpeta guarda la configuración personal de VS Code (por ejemplo, `tasks.json`) y no tiene por qué subirse al repositorio.

**`pyproject.toml`**: `line-length` pasa de 88 a 120 (ver 5.3). Al aplicar `ruff format`, algunas líneas que estaban partidas se juntaron, como en `db/session.py`.

---

### 7.10 Cambios en `src/vimeo_backend/main.py`

Dos imports nuevos (líneas 8-9):

```python
8  from vimeo_backend.catalog.router import admin_router as catalog_admin_router
9  from vimeo_backend.catalog.router import public_router as catalog_public_router
```

Y dos líneas justo debajo de `app = FastAPI(...)` (líneas 24-25):

```python
24 app.include_router(catalog_public_router)
25 app.include_router(catalog_admin_router)
```

| Línea | Qué hace y por qué |
|---|---|
| 8-9 | Traen los dos grupos de rutas. `as catalog_admin_router` les pone un nombre más claro dentro de `main.py`. Cuando lleguen los de vídeos, en sus archivos también se llamarán `admin_router`, y así no se confunden. |
| 24-25 | `include_router` registra en la aplicación todas las rutas del grupo. Sin esto, las rutas existirían en el código, pero la API no las ofrecería. |

---

### 7.11 Tests

Estos tests comprueban **la capa del router** sin usar ninguna base de datos: que cada ruta llama al servicio con los datos correctos, que la validación funciona y que cada error se convierte en el código HTTP correcto. Para conseguirlo, el servicio se **sustituye** por funciones falsas durante el test. Esto es posible gracias a la separación en capas (ver 6.9).

La lógica que toca la base de datos (nombres repetidos sin distinguir mayúsculas, el recuento de vídeos antes de borrar) **no** la prueban estos tests: se comprueba a mano en `/docs` (ver 7.12).

#### `tests/conftest.py`

```python
1  from collections.abc import Iterator
2
3  import pytest
4  from fastapi.testclient import TestClient
5
6  from vimeo_backend.db.session import get_session
7  from vimeo_backend.main import app
8
9
10 @pytest.fixture
11 def client() -> Iterator[TestClient]:
12     app.dependency_overrides[get_session] = lambda: None
13     yield TestClient(app)
14     app.dependency_overrides.clear()
```

| Línea | Qué hace y por qué |
|---|---|
| — | pytest lee `conftest.py` automáticamente. Lo que se define aquí está disponible en todos los tests sin importarlo. |
| 1 | Trae el tipo `Iterator` ("algo que entrega valores con `yield`"). |
| 3 | Trae pytest. |
| 4 | Trae el "navegador falso" de FastAPI. |
| 6 | Trae `get_session`, la función que normalmente da la sesión de base de datos. |
| 7 | Trae nuestra aplicación. |
| 10 | `@pytest.fixture`: convierte la función en una **pieza preparada** que los tests piden por su nombre. Si un test tiene un parámetro llamado `client`, pytest ejecuta esta función y se lo da. |
| 11 | La fixture se llama `client` y entrega un `TestClient`. |
| 12 | **La clave:** le dice a FastAPI "cuando una ruta pida una sesión, no llames a `get_session` (que necesita Supabase): dale `None`". `lambda: None` es una función de una línea que devuelve `None` (nada). |
| 13 | Entrega el navegador falso al test. El test se ejecuta en este punto. |
| 14 | Cuando el test termina, deshace el cambio de la línea 12 para no afectar a otros tests. |

#### `tests/test_catalog.py`

```python
1   from typing import NoReturn
2
3   import pytest
4   from fastapi.testclient import TestClient
5
6   from vimeo_backend.catalog import service
7   from vimeo_backend.catalog.models import Artist, CatalogItem, Style
8   from vimeo_backend.catalog.schemas import CatalogKind
9
10
11  def raise_error(error: type[Exception]):
12      async def fake(*args: object, **kwargs: object) -> NoReturn:
13          raise error
14
15      return fake
16
17
18  def test_get_catalog_returns_all_lists(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
19      async def fake_list_items(session: object, kind: CatalogKind) -> list[CatalogItem]:
20          if kind == CatalogKind.ARTIST:
21              return [Artist(id=1, name="Jessica")]
22          return []
23
24      monkeypatch.setattr(service, "list_catalog_items", fake_list_items)
25
26      response = client.get("/catalog")
27
28      assert response.status_code == 200
29      assert response.json() == {
30          "artists": [{"id": 1, "name": "Jessica"}],
31          "styles": [],
32          "class_types": [],
33          "brandings": [],
34      }
35
36
37  def test_create_item_returns_201_with_trimmed_name(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
38      calls: list[tuple[CatalogKind, str]] = []
39
40      async def fake_create_item(session: object, kind: CatalogKind, name: str) -> Style:
41          calls.append((kind, name))
42          return Style(id=10, name=name)
43
44      monkeypatch.setattr(service, "create_item", fake_create_item)
45
46      response = client.post("/admin/catalog/style", json={"name": "  Tango  "})
47
48      assert response.status_code == 201
49      assert response.json() == {"id": 10, "name": "Tango"}
50      assert calls == [(CatalogKind.STYLE, "Tango")]
51
52
53  def test_create_item_rejects_blank_name(client: TestClient) -> None:
54      response = client.post("/admin/catalog/style", json={"name": "   "})
55
56      assert response.status_code == 422
57
58
59  def test_create_item_rejects_unknown_kind(client: TestClient) -> None:
60      response = client.post("/admin/catalog/colors", json={"name": "Red"})
61
62      assert response.status_code == 422
63
64
65  def test_update_item_returns_200(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
66      calls: list[tuple[CatalogKind, int, str]] = []
67
68      async def fake_update_item(session: object, kind: CatalogKind, item_id: int, name: str) -> Style:
69          calls.append((kind, item_id, name))
70          return Style(id=item_id, name=name)
71
72      monkeypatch.setattr(service, "update_item", fake_update_item)
73
74      response = client.patch("/admin/catalog/style/3", json={"name": "Tango"})
75
76      assert response.status_code == 200
77      assert response.json() == {"id": 3, "name": "Tango"}
78      assert calls == [(CatalogKind.STYLE, 3, "Tango")]
79
80
81  def test_delete_item_returns_204(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
82      calls: list[tuple[CatalogKind, int]] = []
83
84      async def fake_delete_item(session: object, kind: CatalogKind, item_id: int) -> None:
85          calls.append((kind, item_id))
86
87      monkeypatch.setattr(service, "delete_item", fake_delete_item)
88
89      response = client.delete("/admin/catalog/artist/2")
90
91      assert response.status_code == 204
92      assert calls == [(CatalogKind.ARTIST, 2)]
93
94
95  @pytest.mark.parametrize(
96      ("method", "url", "payload", "service_function", "error", "expected_status"),
97      [
98          ("POST", "/admin/catalog/style", {"name": "Salsa"}, "create_item", service.CatalogNameTakenError, 409),
99          ("PATCH", "/admin/catalog/style/99", {"name": "Salsa"}, "update_item", service.CatalogItemNotFoundError, 404),
100         ("PATCH", "/admin/catalog/style/1", {"name": "Salsa"}, "update_item", service.CatalogNameTakenError, 409),
101         ("DELETE", "/admin/catalog/style/99", None, "delete_item", service.CatalogItemNotFoundError, 404),
102         ("DELETE", "/admin/catalog/style/1", None, "delete_item", service.CatalogItemInUseError, 409),
103     ],
104 )
105 def test_service_errors_are_translated_to_http_status(
106     client: TestClient,
107     monkeypatch: pytest.MonkeyPatch,
108     method: str,
109     url: str,
110     payload: dict[str, str] | None,
111     service_function: str,
112     error: type[Exception],
113     expected_status: int,
114 ) -> None:
115     monkeypatch.setattr(service, service_function, raise_error(error))
116
117     response = client.request(method, url, json=payload)
118     assert response.status_code == expected_status
```

**Dos herramientas nuevas**

- **`monkeypatch`**: una fixture que trae pytest. `monkeypatch.setattr(service, "create_item", fake)` **sustituye temporalmente** la función real del servicio por una falsa. Al terminar el test, pytest vuelve a poner la original.
- **Funciones falsas (`fake_...`)**: imitan al servicio sin tocar la base de datos. Devuelven un objeto como el que devolvería el de verdad y apuntan con qué datos se las llamó, para comprobar después que la ruta les pasó lo correcto.

**Línea a línea**

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `NoReturn`: el tipo de una función que nunca devuelve nada porque siempre lanza un error. |
| 3-4 | Traen pytest y el navegador falso. |
| 6 | Trae el módulo `service`, para poder sustituir sus funciones. |
| 7 | Trae modelos para crear objetos de ejemplo. |
| 8 | Trae la lista de tipos de catálogo. |
| 11-15 | `raise_error` es una **fábrica de funciones falsas que lanzan un error**. `raise_error(service.CatalogNameTakenError)` devuelve una función que, al llamarla, lanza ese error. `*args, **kwargs` significa "acepta cualquier argumento", así que sirve para cualquier función del servicio. |
| 18 | Test de `GET /catalog`. Pide dos fixtures: `client` (el navegador falso) y `monkeypatch`. |
| 19-22 | Función falsa para `list_catalog_items`: si piden artistas, devuelve uno ("Jessica", id 1); para el resto, una lista vacía. Crear `Artist(...)` no guarda nada: es solo un objeto en memoria. |
| 24 | Sustituye la función real por la falsa. El nombre entre comillas tiene que coincidir **exactamente** con el de la función del servicio; si no, pytest da `AttributeError`. |
| 26 | Hace la petición `GET /catalog`. |
| 28 | Comprueba que responde 200. |
| 29-34 | Comprueba que el JSON tiene las 4 claves y que el artista aparece como `{"id": 1, "name": "Jessica"}`. Así se asegura el formato que esperará el frontend. |
| 37 | Test de crear. |
| 38 | `calls` es una lista vacía donde la función falsa apuntará con qué datos se la llamó. |
| 40-42 | Función falsa para `create_item`: apunta el tipo y el nombre recibidos y devuelve un estilo con id 10. |
| 44 | Sustituye la función real. |
| 46 | Envía `POST /admin/catalog/style` con el nombre `"  Tango  "` (con espacios a propósito). |
| 48 | Comprueba que responde 201 ("creado"). |
| 49 | Comprueba que la respuesta trae el nombre **sin espacios**. |
| 50 | Comprueba que el servicio recibió el tipo `STYLE` y el nombre ya limpio, `"Tango"`. Así sabemos que la regla `strip_whitespace` funciona y que la ruta pasa bien los datos. |
| 53-56 | Un nombre de solo espacios debe dar 422. No hace falta sustituir el servicio: la API rechaza la petición antes de llegar a él (es el schema quien la para). |
| 59-62 | Un tipo que no existe (`colors`) debe dar 422. |
| 65 | Test de renombrar. |
| 66-70 | Igual que en crear: una lista para apuntar las llamadas y una función falsa que devuelve el estilo renombrado. |
| 72 | Sustituye la función real. |
| 74 | Envía `PATCH /admin/catalog/style/3` con el nombre nuevo. |
| 76-77 | Comprueba que responde 200 con el elemento renombrado. |
| 78 | Comprueba que el servicio recibió el id **como número** (`3`, no `"3"`): la ruta convierte el texto de la URL en número. |
| 81 | Test de borrar. |
| 82-85 | Una lista para apuntar las llamadas y una función falsa que no devuelve nada (como la real). |
| 87 | Sustituye la función real. |
| 89 | Envía `DELETE /admin/catalog/artist/2`. |
| 91 | Comprueba que responde 204. |
| 92 | Comprueba que el servicio recibió el tipo `ARTIST` y el id `2`. |
| 95 | `@pytest.mark.parametrize`: ejecuta el test de abajo **una vez por cada fila** de la lista. Así, un solo test comprueba 5 casos. |
| 96 | Los nombres de las columnas. Cada uno se convierte en un parámetro del test: método HTTP, dirección, datos enviados, función del servicio que se sustituye, error que lanzará y código esperado. |
| 98 | Caso 1: crear con un nombre repetido → 409. |
| 99 | Caso 2: renombrar un elemento que no existe → 404. |
| 100 | Caso 3: renombrar con un nombre repetido → 409. |
| 101 | Caso 4: borrar un elemento que no existe → 404. `None` significa que no se envían datos. |
| 102 | Caso 5: borrar un elemento que usa algún vídeo → 409. |
| 105-114 | El test recibe las dos fixtures y los 6 valores de la fila que toca. |
| 115 | Sustituye la función del servicio de esa fila por una que lanza el error de esa fila. |
| 117 | Hace la petición con el método, la dirección y los datos de la fila. |
| 118 | Comprueba que el código de respuesta es el esperado. |

En la salida de pytest, el test parametrizado cuenta como 5 tests (uno por caso). Si falla uno, se ve exactamente cuál.

---

### 7.12 Comprobar el paso 3

```powershell
uv run ruff check --fix .
uv run ruff format .
uv run ruff check .
uv run pytest
```

Lo esperado: Ruff sin errores y **14 passed** (3 de antes + 6 tests nuevos + 5 casos del test parametrizado).

Pruebas a mano con la API arrancada (`uv run fastapi dev src/vimeo_backend/main.py`), en http://127.0.0.1:8000/docs:

| # | Prueba | Resultado esperado |
|---|---|---|
| 1 | `GET /catalog` | Los datos iniciales de Supabase (Felipe y Tiago, Jessica, Bachata, Salsa…) |
| 2 | `POST /admin/catalog/style` con `{"name": "Tango"}` | 201, con el `id` nuevo |
| 3 | Lo mismo con `{"name": "tango"}` | 409 (nombre repetido sin distinguir mayúsculas) |
| 4 | `PATCH /admin/catalog/style/{id}` con `{"name": "Tango Argentino"}` | 200 |
| 5 | `DELETE /admin/catalog/style/{id}` | 204; después ya no aparece en `GET /catalog` |

---

## 8. Paso 5 — Vídeos

Objetivo: que el administrador pueda **preparar la subida** de un vídeo, **saber cómo va**, **editarlo** y **borrarlo**, y que el público pueda **ver la lista de vídeos listos** y filtrarla por el catálogo. Todo siguiendo las 4 capas del apartado 6.

### 8.1 Qué se ha construido

- Una **plataforma de vídeo intercambiable**: el backend habla con "una plataforma" sin saber cuál es. Ahora mismo es Mux (ver 8.2).
- Las **rutas de vídeos**: dos públicas y seis de administración (ver 8.5).
- **Mensajes de error en la consola** (*logs*): si la plataforma falla, el backend responde al navegador con un mensaje corto y escribe en la consola el detalle, para poder investigarlo.
- **Cambios en la tabla `videos`** de Supabase para admitir varias plataformas (ver 8.3).

#### El recorrido de una subida

| # | Quién | Qué pasa | Estado del vídeo |
|---|---|---|---|
| 1 | Zona de administración | Envía `POST /admin/videos` con el título, el catálogo y el tamaño del archivo (`size_bytes`). | — |
| 2 | Backend | Comprueba que el artista, el estilo, el tipo de clase y el branding existen. | — |
| 3 | Backend → Mux | Pide un **enlace de subida**. Mux devuelve el enlace y un identificador de la subida (`provider_upload_id`). | — |
| 4 | Backend | Guarda el vídeo en la base de datos y devuelve el vídeo y el enlace (`upload_url`). | `uploading` |
| 5 | Navegador → Mux | Sube el archivo **directamente** a ese enlace. *(Lo hará el frontend.)* | `uploading` |
| 6 | Mux | Cuando recibe el archivo, crea el vídeo (el *asset*) y empieza a procesarlo. | `processing` |
| 7 | Backend → Mux | Cuando se le pregunta (ver 8.18, opciones A/B/C), consulta a Mux y copia en la base de datos el identificador del vídeo, el `playback_id`, la duración y la miniatura. | `ready` |
| 8 | Público | El vídeo aparece en `GET /videos`. | `ready` |

Si algo falla en Mux (la subida se cancela, caduca o el vídeo no se puede procesar), el estado pasa a `error`. Los estados `ready` y `error` son **finales**: una vez ahí, el backend ya no vuelve a preguntar a Mux.

### 8.2 La idea clave: una plataforma intercambiable

Piensa en un **enchufe**. La pared no sabe qué aparato vas a conectar, solo que tendrá la forma correcta. Mientras el aparato tenga esa forma, funciona.

| Pieza | En el enchufe | En el código |
|---|---|---|
| La forma del enchufe | Lo que tiene que tener cualquier aparato | `VideoProvider` en `providers/base.py`: la lista de las 4 operaciones que debe saber hacer cualquier plataforma (preparar una subida, consultar el estado, cambiar el título y borrar). |
| El aparato | Lo que se conecta | `MuxProvider` en `providers/mux.py`: hace esas 4 operaciones hablando con la API de Mux. |
| Quien enchufa | Elige qué aparato conectar | `providers/factory.py`: al arrancar, crea el `MuxProvider` con las claves del `.env` y lo deja preparado para las rutas. |
| La pared | Usa el aparato sin saber cuál es | `service.py`: solo llama a `provider.create_upload(...)`, `provider.get_state(...)`, etc. Nunca escribe "Mux". |

**Qué ganamos:** para añadir Vimeo habrá que crear un archivo `providers/vimeo.py` con las mismas 4 operaciones y admitir `vimeo` en la configuración y en la fábrica. Las rutas y el servicio no cambian.

**Cada vídeo recuerda su plataforma** en la columna `provider`. Si un día conviven vídeos de Mux y de Vimeo y el backend está configurado con una, no intentará consultar, editar ni borrar en ella un vídeo de la otra: responde **409 "Video belongs to another platform"**.

### 8.3 Cambios en la base de datos (Supabase)

Se ejecutaron en el **SQL Editor** de Supabase, en este orden.

**Para admitir varias plataformas:**

```sql
1  alter table videos rename column vimeo_id to provider_video_id;
2  alter table videos alter column provider_video_id drop not null;
3  alter table videos add column provider text not null check (provider in ('mux', 'vimeo'));
4  alter table videos add column provider_upload_id text unique;
5  alter table videos add column playback_id text;
```

**Las dos columnas que faltaban** (ver la nota de 7.5):

```sql
6  alter table videos add column duration_seconds integer;
7  alter table videos add column size_bytes bigint not null check (size_bytes > 0);
```

**Dos arreglos** que se detectaron al revisar la tabla para esta guía:

```sql
8  alter table videos
9    drop constraint videos_branding_id_fkey,
10   add constraint videos_branding_id_fkey foreign key (branding_id) references brandings(id) on delete restrict;
11 alter table videos rename constraint videos_vimeo_id_key to videos_provider_video_id_key;
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Cambia el nombre de `vimeo_id` a `provider_video_id`, porque ya no tiene por qué ser de Vimeo. Los datos y la regla de "no se puede repetir" se mantienen. |
| 2 | Permite que esté vacía. Con Mux, el vídeo no existe hasta que el archivo termina de subir, así que al principio no hay identificador. |
| 3 | Nueva columna `provider`, obligatoria. `check (...)` hace que la base de datos rechace cualquier valor que no sea `mux` o `vimeo`. |
| 4 | Nueva columna `provider_upload_id`, opcional y única: el identificador de la subida. |
| 5 | Nueva columna `playback_id`, opcional: el código público para reproducir. |
| 6 | `duration_seconds`: número entero opcional. |
| 7 | `size_bytes`: número grande (`bigint`, porque un vídeo puede pasar de 2 GB), obligatorio y mayor que 0. |
| 8-10 | La clave foránea del branding era la única sin `on delete restrict`. Se quita y se vuelve a crear con él, igual que las otras tres. Al ir en una sola sentencia, la tabla nunca se queda sin la regla. |
| 11 | Al cambiar el nombre de la columna (línea 1), PostgreSQL no cambia el nombre de su regla de "único". Este cambio es solo de nombre, para que no confunda. |

> ⚠️ Las líneas 3 y 7 añaden columnas **obligatorias sin valor por defecto**. Funcionaron porque la tabla aún no tenía vídeos. Con filas ya guardadas, PostgreSQL no sabría qué poner en ellas y daría error.

Para comprobar cómo está la tabla en cualquier momento (estas consultas solo leen):

```sql
select column_name, data_type, is_nullable, column_default
from information_schema.columns
where table_schema = 'public' and table_name = 'videos'
order by ordinal_position;

select conname, pg_get_constraintdef(oid)
from pg_constraint
where conrelid = 'public.videos'::regclass;
```

### 8.4 Configurar Mux

1. Crear una cuenta en Mux.
2. En el panel de Mux, ir a **Settings → Access Tokens** y crear un token con los permisos **Mux Video: Read + Write**.
3. Copiar el *Token ID* y el *Token Secret* en el `.env`, en `MUX_TOKEN_ID` y `MUX_TOKEN_SECRET`.

> ⚠️ Las claves de Mux son secretos: van en el `.env` (que no se sube a git) y en las variables del servicio de Railway (selladas, ver 10.2.3). Nunca en el código ni en esta guía.

Las variables nuevas de `.env.example`:

```env
# Mux access token (Settings → Access Tokens, permissions: Mux Video Read + Write)
MUX_TOKEN_ID=
MUX_TOKEN_SECRET=
# Video platform used for new uploads: mux
VIDEO_PROVIDER=mux
# Origin allowed to upload files from the browser (use the frontend URL in production)
VIDEO_UPLOAD_CORS_ORIGIN=*
# true = Mux test assets (free, max 10 s, deleted after 24 h)
MUX_TEST_MODE=false
# Minimum level of the app's console messages: DEBUG, INFO, WARNING or ERROR
LOG_LEVEL=INFO
```

| Variable | Qué significa |
|---|---|
| `MUX_TOKEN_ID` / `MUX_TOKEN_SECRET` | El "usuario" y la "contraseña" con los que el backend entra en la API de Mux. Si falta alguna, la API **no arranca** y avisa de que hacen falta las dos. |
| `VIDEO_PROVIDER` | Qué plataforma usar. De momento solo admite `mux`; cualquier otro valor impide arrancar. |
| `VIDEO_UPLOAD_CORS_ORIGIN` | Desde qué web se permite subir archivos al enlace de Mux. `*` significa "desde cualquiera", cómodo para desarrollar. En producción irá la dirección del frontend. |
| `MUX_TEST_MODE` | Con `true`, los vídeos se crean en **modo de prueba**: son gratis, llevan el logo de Mux, duran como máximo 10 segundos y Mux los borra a las 24 horas. Útil para probar sin gastar. |
| `LOG_LEVEL` | A partir de qué importancia se escriben los mensajes de la aplicación en la consola: `DEBUG` (todo), `INFO`, `WARNING` o `ERROR` (solo lo grave). Si no se pone, es `INFO`. |

> Una variable escrita en la terminal tiene **prioridad** sobre el `.env`. Por ejemplo, `$env:MUX_TOKEN_SECRET="wrong"` antes de arrancar hace que Mux rechace las peticiones, sin tocar el `.env`. Así se probó el mensaje de error de la consola (ver 8.19). Para quitarla: `Remove-Item Env:MUX_TOKEN_SECRET`.

### 8.5 Las rutas nuevas

**Públicas** (las usará la web):

| Método | Ruta | Qué hace | Respuestas posibles |
|---|---|---|---|
| GET | `/videos` | Lista los vídeos **listos y publicados**, del más nuevo al más antiguo. Se puede filtrar con `?artist_id=`, `?style_id=`, `?class_type_id=` y `?branding_id=` (se pueden combinar). | 200 |
| GET | `/videos/{video_id}` | Devuelve un vídeo listo y publicado. | 200 · 404 si no existe, no está listo o no está publicado |

**De administración:**

| Método | Ruta | Qué hace | Respuestas posibles |
|---|---|---|---|
| GET | `/admin/videos` | Lista **todos** los vídeos. Antes, pregunta a la plataforma por los que aún no han terminado y actualiza su estado. | 200 |
| GET | `/admin/videos/{video_id}` | Devuelve un vídeo, en cualquier estado. | 200 · 404 |
| POST | `/admin/videos` | Crea el vídeo y prepara la subida. Devuelve el vídeo y el enlace de subida. | 201 · 422 datos no válidos o elemento del catálogo que no existe · 502 |
| POST | `/admin/videos/{video_id}/refresh-status` | Pregunta a la plataforma cómo va ese vídeo y actualiza su estado. | 200 · 404 · 409 otra plataforma · 502 |
| PATCH | `/admin/videos/{video_id}` | Cambia los datos indicados. Si cambia el título, también lo cambia en la plataforma. | 200 · 404 · 409 · 422 · 502 |
| DELETE | `/admin/videos/{video_id}` | Borra el vídeo de la plataforma y de la base de datos. | 204 · 404 · 409 · 502 |

**El código 502** significa "el servidor dependía de otro servicio y ese servicio ha fallado". Aquí, que Mux no respondió bien. El navegador solo recibe `{"detail": "Video platform is not available"}`; el detalle (qué respondió Mux y a qué petición) se escribe en la consola del backend.

La respuesta pública (`/videos`) **no incluye** datos internos como el estado, el tamaño, si está publicado o los identificadores de la subida y del vídeo en la plataforma. Solo lleva lo que la web necesita para mostrar y reproducir, entre ello `provider` (qué reproductor usar) y `playback_id`.

> ⚠️ Igual que en el paso 3, las rutas `/admin/...` **todavía no están protegidas**. Se protegen en el paso 4. *(Hecho: ver 9.12.)*

### 8.6 Archivos nuevos y modificados

```
src/vimeo_backend/
├─ core/
│  ├─ config.py            # CAMBIA: opciones de la plataforma y log_level
│  └─ logging_config.py    # NUEVO: mensajes de la aplicación en la consola
├─ videos/
│  ├─ models.py            # CAMBIA: columnas nuevas (capa 3)
│  ├─ schemas.py           # NUEVO: forma de los datos (capa 2)
│  ├─ service.py           # NUEVO: la lógica (capa 4)
│  ├─ router.py            # NUEVO: las rutas (capa 1)
│  └─ providers/           # NUEVO: las plataformas de vídeo
│     ├─ base.py           #   la "forma del enchufe"
│     ├─ mux.py            #   el adaptador de Mux
│     └─ factory.py        #   elige y prepara la plataforma al arrancar
└─ main.py                 # CAMBIA: logs, plataforma y rutas de vídeos
tests/
├─ conftest.py             # CAMBIA: sustituye también la plataforma
├─ test_config.py          # CAMBIA: tests de log_level
├─ test_logging_config.py  # NUEVO
├─ test_mux_provider.py    # NUEVO
├─ test_video_provider_factory.py  # NUEVO
├─ test_video_service.py   # NUEVO
└─ test_videos.py          # NUEVO
.env.example               # CAMBIA: variables de Mux y LOG_LEVEL
```

> `providers/` tampoco tiene `__init__.py`, igual que `catalog/` y `videos/` (ver la nota de 7.2).

---

### 8.7 `src/vimeo_backend/core/config.py` — la configuración (CAMBIA)

```python
1  from functools import lru_cache
2  from typing import Literal
3
4  from pydantic_settings import BaseSettings, SettingsConfigDict
5
6
7  class Settings(BaseSettings):
8      model_config = SettingsConfigDict(env_file=".env", extra="ignore")
9
10     database_url: str
11     log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
12     video_provider: Literal["mux"] = "mux"
13     video_upload_cors_origin: str = "*"
14     mux_token_id: str | None = None
15     mux_token_secret: str | None = None
16     mux_test_mode: bool = False
17
18     @property
19     def async_database_url(self) -> str:
20         """Return DATABASE_URL using the asyncpg driver required by SQLAlchemy."""
21         for prefix in ("postgresql://", "postgres://"):
22             if self.database_url.startswith(prefix):
23                 return "postgresql+asyncpg://" + self.database_url.removeprefix(prefix)
24         return self.database_url
25
26
27 @lru_cache
28 def get_settings() -> Settings:
29     return Settings()
```

Solo se explican las líneas nuevas. El resto está en 5.6 (allí con otros números de línea).

| Línea | Qué hace y por qué |
|---|---|
| 2 | Trae `Literal`, que sirve para decir "este dato solo puede tener uno de estos valores exactos". |
| 11 | `LOG_LEVEL`: solo admite `DEBUG`, `INFO`, `WARNING` o `ERROR`. Con cualquier otro valor (por ejemplo, `LOUD`), la API no arranca y dice qué valores se aceptan. Si no se pone, vale `INFO`. |
| 12 | `VIDEO_PROVIDER`: de momento solo admite `mux`. Cuando llegue Vimeo, se añadirá aquí: `Literal["mux", "vimeo"]`. |
| 13 | `VIDEO_UPLOAD_CORS_ORIGIN`: texto; por defecto `*` (desde cualquier web). |
| 14-15 | Las claves de Mux. Son **opcionales aquí** (`\| None = None`) porque solo hacen falta cuando la plataforma es Mux. Es `factory.py` (8.12) quien comprueba que estén al arrancar. Así, el día que se use Vimeo, no habrá que rellenar claves de Mux. |
| 16 | `MUX_TEST_MODE`: sí/no. pydantic-settings convierte el texto del `.env` (`true`, `false`, `1`, `0`…) en un valor sí/no. |

---

### 8.8 `src/vimeo_backend/core/logging_config.py` — mensajes en la consola (NUEVO)

```python
1  import logging
2
3  APP_LOGGER = "vimeo_backend"
4  LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
5
6
7  def configure_logging(level: str) -> None:
8      """Print the app's log messages in the console, from `level` upwards."""
9      logging.basicConfig(format=LOG_FORMAT)
10     logging.getLogger(APP_LOGGER).setLevel(level)
```

Dos ideas antes de leerlo:

- **Logger:** el "altavoz" con el que una parte del código escribe mensajes. Cada archivo crea el suyo con `logging.getLogger(__name__)`, y `__name__` es el nombre del archivo como se importa, por ejemplo `vimeo_backend.videos.router`.
- **Los loggers forman un árbol por su nombre.** `vimeo_backend.videos.router` cuelga de `vimeo_backend`. Si se configura `vimeo_backend`, todos los archivos de la aplicación heredan esa configuración.

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `logging`, la herramienta de mensajes que viene incluida en Python (no hay que instalar nada). |
| 3 | El nombre del logger "padre" de toda la aplicación. **Tiene que coincidir con el nombre del paquete** (`vimeo_backend`); si no, los mensajes de los archivos no colgarían de él. Un test lo comprueba (8.17). |
| 4 | El formato de cada mensaje: fecha y hora (`asctime`), importancia (`levelname`), quién lo escribe (`name`) y el texto (`message`). |
| 7 | Define `configure_logging`, que recibe el nivel (`INFO`, `WARNING`…). |
| 8 | Comentario de documentación. |
| 9 | `basicConfig` prepara la salida de los mensajes por la consola con el formato de la línea 4. Si alguien ya la había preparado antes, no hace nada. |
| 10 | Pone el nivel **solo** al logger de la aplicación. Las librerías (httpx, SQLAlchemy…) se quedan en su nivel por defecto, `WARNING`, así que sus mensajes informativos no llenan la consola. |

Un mensaje real se ve así:

```
2026-12-16 13:51:02,478 WARNING vimeo_backend.videos.router: Video platform failed: Mux responded 401 to POST /video/v1/uploads (cause: None)
```

> `fastapi dev` solo configura sus propios mensajes (los de `uvicorn`), por eso `basicConfig` funciona y los dos tipos de mensaje conviven en la misma consola.

---

### 8.9 `src/vimeo_backend/videos/models.py` (capa 3, CAMBIA)

```python
1  from datetime import datetime
2
3  from sqlalchemy import (
4      BigInteger,
5      DateTime,
6      ForeignKey,
7      Identity,
8      Integer,
9      Text,
10     func,
11     true,
12 )
13 from sqlalchemy.orm import Mapped, mapped_column
14
15 from vimeo_backend.db.base import Base
16
17
18 class Video(Base):
19     __tablename__ = "videos"
20
21     id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
22     title: Mapped[str] = mapped_column(Text)
23     description: Mapped[str | None] = mapped_column(Text)
24     artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="RESTRICT"), index=True)
25     style_id: Mapped[int] = mapped_column(ForeignKey("styles.id", ondelete="RESTRICT"), index=True)
26     class_type_id: Mapped[int] = mapped_column(ForeignKey("class_types.id", ondelete="RESTRICT"), index=True)
27     branding_id: Mapped[int] = mapped_column(ForeignKey("brandings.id", ondelete="RESTRICT"), index=True)
28     provider: Mapped[str] = mapped_column(Text)
29     provider_upload_id: Mapped[str | None] = mapped_column(Text, unique=True)
30     provider_video_id: Mapped[str | None] = mapped_column(Text, unique=True)
31     playback_id: Mapped[str | None] = mapped_column(Text)
32     thumbnail_url: Mapped[str | None] = mapped_column(Text)
33     is_published: Mapped[bool] = mapped_column(server_default=true())
34     status: Mapped[str] = mapped_column(Text, server_default="uploading")
35     duration_seconds: Mapped[int | None] = mapped_column(Integer)
36     size_bytes: Mapped[int] = mapped_column(BigInteger)
37     created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
38     updated_at: Mapped[datetime] = mapped_column(
39         DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
40     )
```

Solo se explican las líneas que cambian respecto a 7.5. Cada una corresponde a una columna del SQL de 8.3.

| Línea | Qué hace y por qué |
|---|---|
| 8 | Nuevo import: `Integer`, el número entero normal de PostgreSQL (`integer`), para la duración. |
| 28 | `provider`: texto obligatorio (`mux` o `vimeo`). Quien comprueba que el valor es válido es la base de datos (el `check` de 8.3). |
| 29 | `provider_upload_id`: texto opcional y único. |
| 30 | `provider_video_id`: sustituye a `vimeo_id`. Ahora es **opcional** (`\| None`) porque con Mux no existe hasta que termina la subida. |
| 31 | `playback_id`: texto opcional. |
| 35 | `duration_seconds`: número entero opcional. |
| 36 | `size_bytes`: número grande **obligatorio** (`Mapped[int]`, sin `\| None`). |

---

### 8.10 `src/vimeo_backend/videos/providers/base.py` — la "forma del enchufe" (NUEVO)

```python
1  from dataclasses import dataclass
2  from enum import StrEnum
3  from typing import Protocol
4
5
6  class VideoStatus(StrEnum):
7      UPLOADING = "uploading"
8      PROCESSING = "processing"
9      READY = "ready"
10     ERROR = "error"
11
12
13 @dataclass(frozen=True)
14 class PreparedUpload:
15     upload_url: str
16     upload_id: str | None = None
17     video_id: str | None = None
18
19
20 @dataclass(frozen=True)
21 class ProviderVideoState:
22     status: VideoStatus
23     video_id: str | None = None
24     playback_id: str | None = None
25     duration_seconds: int | None = None
26     thumbnail_url: str | None = None
27
28
29 class VideoProviderError(Exception):
30     pass
31
32
33 class VideoProvider(Protocol):
34     name: str
35
36     async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload: ...
37     async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState: ...
38     async def update_title(self, video_id: str, title: str) -> None: ...
39     async def delete(self, video_id: str) -> None: ...
```

Este archivo **no habla con ninguna plataforma**. Solo define el "idioma común" entre el servicio y cualquier plataforma: qué estados existen, qué datos se intercambian y qué operaciones hay.

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `dataclass`, que crea "cajas de datos" sin escribir código repetitivo. |
| 2 | Trae `StrEnum`, una lista cerrada de valores que además se comportan como texto. |
| 3 | Trae `Protocol`, que sirve para describir una forma (ver línea 33). |
| 6-10 | `VideoStatus`: los 4 estados posibles de un vídeo. Son los mismos que admite el `check` de la columna `status`. Como es un `StrEnum`, `VideoStatus.READY` **es** el texto `"ready"`: se guarda tal cual en la base de datos y se compara directamente con lo leído de ella. Así se evitan erratas al escribir el texto a mano. |
| 13 | `@dataclass(frozen=True)`: convierte la clase de debajo en una caja de datos. `frozen=True` hace que, una vez creada, no se pueda modificar. |
| 14-17 | `PreparedUpload`: lo que devuelve una plataforma al preparar una subida. El enlace (`upload_url`) siempre existe. `upload_id` y `video_id` son opcionales porque cada plataforma da uno u otro: Mux da el de la subida (el vídeo aún no existe); otras plataformas pueden dar ya el del vídeo. |
| 20-26 | `ProviderVideoState`: lo que devuelve una plataforma al preguntarle cómo va un vídeo. Solo `status` es obligatorio; el resto llega cuando el vídeo está listo. |
| 29-30 | `VideoProviderError`: **el único error** que puede salir de una plataforma. Cualquier fallo de Mux (no responde, responde 401, 500…) se convierte en este error. Así el servicio y el router solo tienen que vigilar uno, sea cual sea la plataforma. |
| 33 | `VideoProvider(Protocol)`: la forma del enchufe. Cualquier clase que tenga lo que se lista debajo **encaja**, sin tener que heredar de esta. `MuxProvider` encaja porque tiene todo lo que pide. |
| 34 | Toda plataforma tiene un nombre (`"mux"`). Es lo que se guarda en la columna `provider`. |
| 36 | Preparar una subida: recibe el título y el tamaño y devuelve un `PreparedUpload`. El tamaño no lo usa Mux, pero está en la forma común porque Vimeo lo necesita. |
| 37 | Consultar el estado: recibe el identificador de la subida y/o el del vídeo (el que se tenga) y devuelve un `ProviderVideoState`. |
| 38 | Cambiar el título en la plataforma. |
| 39 | Borrar el vídeo de la plataforma. |
| 36-39 | `async`: son operaciones que esperan respuesta de internet. Los `...` significan "aquí no hay código": solo se describe la forma, cada plataforma pone el suyo. |

---

### 8.11 `src/vimeo_backend/videos/providers/mux.py` — el adaptador de Mux (NUEVO)

Es el único archivo del proyecto que sabe hablar con Mux. Traduce las 4 operaciones de la "forma del enchufe" (8.10) a peticiones a la API de Mux, y traduce las respuestas de Mux a nuestro idioma común (`VideoStatus`, `PreparedUpload`, `ProviderVideoState`).

```python
1  from typing import Any
2
3  import httpx
4
5  from vimeo_backend.videos.providers.base import (
6      PreparedUpload,
7      ProviderVideoState,
8      VideoProviderError,
9      VideoStatus,
10 )
11
12 MUX_API_URL = "https://api.mux.com"
13 MUX_TITLE_MAX_LENGTH = 512
14 UPLOAD_FAILED_STATUSES = {"errored", "cancelled", "timed_out"}
15
16
17 def create_mux_client(token_id: str, token_secret: str) -> httpx.AsyncClient:
18     return httpx.AsyncClient(base_url=MUX_API_URL, auth=(token_id, token_secret), timeout=10.0)
19
20
21 class MuxProvider:
22     name = "mux"
23
24     def __init__(self, client: httpx.AsyncClient, cors_origin: str, test_mode: bool = False) -> None:
25         self._client = client
26         self._cors_origin = cors_origin
27         self._test_mode = test_mode
28
29     async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload:
30         body = {
31             "cors_origin": self._cors_origin,
32             "test": self._test_mode,
33             "new_asset_settings": {"playback_policies": ["public"], "meta": {"title": title[:MUX_TITLE_MAX_LENGTH]}},
34         }
35         upload = await self._request("POST", "/video/v1/uploads", body=body)
36         return PreparedUpload(upload_url=upload["url"], upload_id=upload["id"])
37
38     async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState:
39         if video_id is None:
40             if upload_id is None:
41                 raise VideoProviderError("Mux needs an upload id or an asset id")
42             upload = await self._request("GET", f"/video/v1/uploads/{upload_id}")
43             if upload["status"] in UPLOAD_FAILED_STATUSES:
44                 return ProviderVideoState(status=VideoStatus.ERROR)
45             if upload["status"] != "asset_created":
46                 return ProviderVideoState(status=VideoStatus.UPLOADING)
47             video_id = upload["asset_id"]
48
49         asset = await self._request("GET", f"/video/v1/assets/{video_id}")
50         return _asset_to_state(asset)
51
52     async def update_title(self, video_id: str, title: str) -> None:
53         body = {"meta": {"title": title[:MUX_TITLE_MAX_LENGTH]}}
54         await self._request("PATCH", f"/video/v1/assets/{video_id}", body=body)
55
56     async def delete(self, video_id: str) -> None:
57         await self._request("DELETE", f"/video/v1/assets/{video_id}", allow_not_found=True)
58
59     async def _request(
60         self, method: str, path: str, body: dict[str, Any] | None = None, allow_not_found: bool = False
61     ) -> dict[str, Any]:
62         try:
63             response = await self._client.request(method, path, json=body)
64         except httpx.HTTPError as error:
65             raise VideoProviderError(f"Mux request failed: {method} {path}") from error
66         if allow_not_found and response.status_code == httpx.codes.NOT_FOUND:
67             return {}
68         if response.is_error:
69             raise VideoProviderError(f"Mux responded {response.status_code} to {method} {path}")
70         if response.status_code == httpx.codes.NO_CONTENT:
71             return {}
72         return response.json()["data"]
73
74
75 def _asset_to_state(asset: dict[str, Any]) -> ProviderVideoState:
76     asset_id = asset["id"]
77     if asset["status"] == "errored":
78         return ProviderVideoState(status=VideoStatus.ERROR, video_id=asset_id)
79     if asset["status"] != "ready":
80         return ProviderVideoState(status=VideoStatus.PROCESSING, video_id=asset_id)
81
82     playback_id = asset["playback_ids"][0]["id"]
83     duration = asset.get("duration")
84     return ProviderVideoState(
85         status=VideoStatus.READY,
86         video_id=asset_id,
87         playback_id=playback_id,
88         duration_seconds=round(duration) if duration is not None else None,
89         thumbnail_url=f"https://image.mux.com/{playback_id}/thumbnail.jpg",
90     )
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `Any` ("cualquier tipo"), para describir las respuestas JSON de Mux, que pueden traer de todo. |
| 3 | Trae `httpx`, la librería con la que se hacen las peticiones a internet. |
| 5-10 | Trae del archivo `base.py` las piezas del idioma común. |
| 12 | La dirección de la API de Mux. |
| 13 | El título más largo que Mux admite en `meta.title`. Nuestros títulos ya están limitados a 255 (ver 8.13), así que el recorte de las líneas 33 y 53 es solo una red de seguridad. |
| 14 | Los estados con los que Mux indica que una **subida** ha fallado: con error, cancelada o caducada. |
| 17-18 | `create_mux_client` crea el "navegador" que habla con Mux. `base_url` evita repetir la dirección en cada petición. `auth=(token_id, token_secret)` envía las claves en cada petición, como pide Mux. `timeout=10.0`: si Mux tarda más de 10 segundos, se abandona la petición en vez de dejarla colgada (y acaba en un 502). |
| 21 | `MuxProvider` no hereda de `VideoProvider`: simplemente tiene todo lo que la forma pide, y con eso encaja. |
| 22 | Su nombre: `"mux"`. Es lo que se guarda en la columna `provider`. |
| 24-27 | Al crearlo, guarda el navegador, el origen permitido para subir y si se usa el modo de prueba. El guion bajo delante (`_client`) indica "uso interno de la clase". |
| 29 | Preparar una subida. Recibe `size_bytes` porque la forma común lo pide, pero Mux no lo necesita y no lo usa. |
| 30-34 | Los datos que se envían a Mux: desde qué web se permite subir (`cors_origin`), si es de prueba (`test`) y cómo debe crear el vídeo cuando llegue el archivo (`new_asset_settings`): reproducción pública (`playback_policies: ["public"]`, cualquiera con el `playback_id` puede verlo) y el título que se verá en el panel de Mux. |
| 35 | Pide a Mux una subida nueva (`POST /video/v1/uploads`). |
| 36 | Devuelve el enlace de subida y el identificador de la subida. No hay identificador de vídeo: Mux aún no lo ha creado. |
| 38 | Consultar el estado. Recibe lo que tengamos guardado: el identificador de la subida, el del vídeo o los dos. |
| 39-41 | Si no se tiene el del vídeo ni el de la subida, no hay nada que consultar: es un error. |
| 42 | Si aún no se tiene el identificador del vídeo, pregunta por la subida. |
| 43-44 | Si la subida ha fallado → estado `error`. |
| 45-46 | Si Mux todavía no ha creado el vídeo (por ejemplo, sigue esperando el archivo) → estado `uploading`. |
| 47 | Si ya lo ha creado (`asset_created`), la subida dice cuál es su identificador. |
| 49-50 | Pregunta por el vídeo (el *asset*) y traduce la respuesta con `_asset_to_state` (línea 75). |
| 52-54 | Cambiar el título: envía a Mux solo el título nuevo (`PATCH`). |
| 56-57 | Borrar el vídeo. `allow_not_found=True`: si Mux responde que no existe (por ejemplo, un vídeo de prueba que Mux ya borró a las 24 horas), se da por borrado y no es un error. |
| 59-61 | `_request` es la única función que hace peticiones a Mux. Así, todo el manejo de errores está en un solo sitio. |
| 62-63 | Hace la petición con el método (`GET`, `POST`…), la dirección y los datos en JSON. |
| 64-65 | Si ni siquiera hubo respuesta (sin conexión, se agotaron los 10 segundos…), lanza nuestro `VideoProviderError`. `from error` guarda el fallo original como **causa**: es lo que aparece en el mensaje de la consola como `(cause: ...)`. |
| 66-67 | Si se permitió el "no existe" y Mux responde 404, devuelve un resultado vacío. |
| 68-69 | Si Mux responde con un error (códigos 400 a 599), lanza `VideoProviderError` con el código y la petición, por ejemplo: `Mux responded 401 to POST /video/v1/uploads`. Aquí no hay causa, por eso en la consola sale `(cause: None)`. |
| 70-71 | Si Mux responde 204 ("hecho, sin contenido", lo que responde al borrar), devuelve un resultado vacío. |
| 72 | Mux envuelve sus respuestas en `{"data": {...}}`. Se devuelve solo lo de dentro. |
| 75 | `_asset_to_state` traduce un vídeo de Mux a nuestro `ProviderVideoState`. El guion bajo indica que solo se usa en este archivo. |
| 76 | El identificador del vídeo en Mux. |
| 77-78 | Si Mux no pudo procesarlo → estado `error`. |
| 79-80 | Si aún no está listo → estado `processing`. |
| 82 | El primer `playback_id` del vídeo (se pidió uno público en la línea 33). |
| 83 | La duración. Se lee con `.get(...)` porque podría no venir; en ese caso, `None`. |
| 84-90 | El vídeo está listo: devuelve el estado `ready` con todos sus datos. La duración se **redondea** a segundos enteros (Mux la da con decimales, por ejemplo `9.97`). La miniatura se construye con el `playback_id` y el servicio de imágenes de Mux: `https://image.mux.com/{playback_id}/thumbnail.jpg`. |

---

### 8.12 `src/vimeo_backend/videos/providers/factory.py` — preparar la plataforma (NUEVO)

```python
1  from collections.abc import AsyncGenerator
2  from contextlib import asynccontextmanager
3  from typing import Annotated
4
5  from fastapi import Depends, Request
6
7  from vimeo_backend.core.config import Settings
8  from vimeo_backend.videos.providers.base import VideoProvider
9  from vimeo_backend.videos.providers.mux import MuxProvider, create_mux_client
10
11
12 @asynccontextmanager
13 async def open_video_provider(settings: Settings) -> AsyncGenerator[VideoProvider]:
14     if not settings.mux_token_id or not settings.mux_token_secret:
15         raise RuntimeError("MUX_TOKEN_ID and MUX_TOKEN_SECRET are required when VIDEO_PROVIDER=mux")
16     async with create_mux_client(settings.mux_token_id, settings.mux_token_secret) as client:
17         yield MuxProvider(client, cors_origin=settings.video_upload_cors_origin, test_mode=settings.mux_test_mode)
18
19
20 def get_video_provider(request: Request) -> VideoProvider:
21     return request.app.state.video_provider
22
23
24 VideoProviderDep = Annotated[VideoProvider, Depends(get_video_provider)]
```

| Línea | Qué hace y por qué |
|---|---|
| 1-3 | Traen los mismos tipos y herramientas que `session.py` y `main.py`: `AsyncGenerator`, `asynccontextmanager` y `Annotated`. |
| 5 | Trae `Depends` y `Request` de FastAPI. |
| 7-9 | Trae la configuración, la forma del enchufe y las piezas de Mux. |
| 12-13 | `open_video_provider` es un bloque con un "antes" y un "después", como `lifespan` (ver 5.8): antes de entregar la plataforma la prepara, y al apagar la cierra. Devuelve un `VideoProvider` (la forma), no un `MuxProvider`: quien la recibe no sabe que es Mux. |
| 14-15 | Si faltan las claves de Mux, lanza un error y **la API no arranca**. Es mejor enterarse al arrancar que en la primera subida. |
| 16 | Abre el navegador de httpx. `async with` garantiza que sus conexiones se cierran al apagar la aplicación. |
| 17 | Crea el `MuxProvider` con la configuración y lo entrega con `yield`. Aquí es donde, al añadir Vimeo, se elegirá uno u otro según `settings.video_provider`. |
| 20-21 | `get_video_provider` recoge la plataforma que se guardó en la aplicación al arrancar (ver 8.16). Es igual que `get_session` con la fábrica de sesiones. |
| 24 | `VideoProviderDep` es un atajo, como `SessionDep`: en una ruta, escribir `provider: VideoProviderDep` hace que FastAPI entregue la plataforma. En los tests de las rutas se sustituye por `None`, porque allí el servicio también es falso; los tests del servicio usan una plataforma falsa (ver 8.17). |

---

### 8.13 `src/vimeo_backend/videos/schemas.py` (capa 2, NUEVO)

```python
1  from datetime import datetime
2  from typing import Annotated, Self
3
4  from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
5
6  VideoTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
7  NULLABLE_FIELDS = {"description"}
8
9
10 class VideoCreateIn(BaseModel):
11     title: VideoTitle
12     description: str | None = None
13     artist_id: int
14     style_id: int
15     class_type_id: int
16     branding_id: int
17     size_bytes: int = Field(gt=0)
18     is_published: bool = True
19
20
21 class VideoUpdateIn(BaseModel):
22     title: VideoTitle | None = None
23     description: str | None = None
24     artist_id: int | None = None
25     style_id: int | None = None
26     class_type_id: int | None = None
27     branding_id: int | None = None
28     is_published: bool | None = None
29
30     @model_validator(mode="after")
31     def reject_null_values(self) -> Self:
32         for field in self.model_fields_set - NULLABLE_FIELDS:
33             if getattr(self, field) is None:
34                 raise ValueError(f"{field} cannot be null")
35         return self
36
37
38 class VideoFilters(BaseModel):
39     artist_id: int | None = None
40     style_id: int | None = None
41     class_type_id: int | None = None
42     branding_id: int | None = None
43
44
45 class VideoOut(BaseModel):
46     model_config = ConfigDict(from_attributes=True)
47
48     id: int
49     title: str
50     description: str | None
51     artist_id: int
52     style_id: int
53     class_type_id: int
54     branding_id: int
55     provider: str
56     status: str
57     is_published: bool
58     playback_id: str | None
59     thumbnail_url: str | None
60     duration_seconds: int | None
61     size_bytes: int
62     created_at: datetime
63     updated_at: datetime
64
65
66 class PublicVideoOut(BaseModel):
67     model_config = ConfigDict(from_attributes=True)
68
69     id: int
70     title: str
71     description: str | None
72     artist_id: int
73     style_id: int
74     class_type_id: int
75     branding_id: int
76     provider: str
77     playback_id: str
78     thumbnail_url: str | None
79     duration_seconds: int | None
80     created_at: datetime
81
82
83 class VideoUploadOut(BaseModel):
84     video: VideoOut
85     upload_url: str
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `datetime`, para las fechas de las respuestas. |
| 2 | Trae `Annotated` y `Self` ("la propia clase", para el validador). |
| 4 | Trae de Pydantic: `BaseModel` (la base de todos los schemas), `ConfigDict` (opciones), `Field` (reglas de un campo), `StringConstraints` (reglas de un texto) y `model_validator` (una comprobación propia). |
| 6 | `VideoTitle`: un tipo de texto reutilizable. Quita los espacios del principio y del final, y después exige entre 1 y 255 caracteres. Un título de solo espacios se queda vacío y se rechaza. |
| 7 | Los campos que **sí** se pueden vaciar (poner a `null`) al editar: solo la descripción. |
| 10-18 | `VideoCreateIn`: lo que se envía para crear un vídeo. El tamaño tiene que ser mayor que 0 (`Field(gt=0)`, como el `check` de la base de datos). Si no se dice nada, el vídeo se publica (`is_published = True`). No hay `status` ni `provider`: esos los pone el backend. |
| 21-28 | `VideoUpdateIn`: lo que se envía para editar. Todo es opcional porque con `PATCH` solo se envía lo que cambia. |
| 30-31 | `@model_validator(mode="after")`: una comprobación propia que se ejecuta **después** de las normales. |
| 32 | `model_fields_set` son los campos que **de verdad venían** en el JSON. Se recorren todos menos los que se pueden vaciar. |
| 33-34 | Si alguno venía con `null`, se rechaza con un 422, por ejemplo `title cannot be null`. Sin esto, `{"title": null}` intentaría guardar un título vacío en una columna obligatoria y la base de datos daría un error 500. |
| 35 | Si todo está bien, devuelve los datos. |
| 38-42 | `VideoFilters`: los 4 filtros opcionales de la lista pública. Se leen de la dirección (`?style_id=2`). |
| 45-46 | `VideoOut`: lo que devuelven las rutas de administración. `from_attributes=True` permite crearlo directamente a partir de un `Video` de la base de datos. |
| 48-63 | Sus campos: todos los del vídeo, menos los identificadores de la subida y del vídeo en la plataforma, que son internos. |
| 66-80 | `PublicVideoOut`: lo que ve el público. Sin estado, tamaño ni `is_published`. `playback_id` es **obligatorio** (`str`, sin `\| None`), porque solo se muestran vídeos listos y esos siempre lo tienen. Si alguno no lo tuviera, fallaría en vez de enviar un vídeo que no se puede reproducir. |
| 83-85 | `VideoUploadOut`: la respuesta al crear un vídeo, con el vídeo y el enlace de subida. |

---

### 8.14 `src/vimeo_backend/videos/service.py` (capa 4, NUEVO)

Aquí están las reglas de negocio. Como en el catálogo, este archivo no sabe nada de HTTP: lanza sus propios errores y es el router quien los convierte en códigos (404, 409…).

```python
1   import logging
2   from collections.abc import Mapping, Sequence
3
4   from sqlalchemy import select
5   from sqlalchemy.ext.asyncio import AsyncSession
6
7   from vimeo_backend.catalog.schemas import CatalogKind
8   from vimeo_backend.catalog.service import MODELS
9   from vimeo_backend.videos.models import Video
10  from vimeo_backend.videos.providers.base import VideoProvider, VideoProviderError, VideoStatus
11  from vimeo_backend.videos.schemas import VideoCreateIn, VideoFilters, VideoUpdateIn
12
13  logger = logging.getLogger(__name__)
14
15  CATALOG_FIELDS: dict[CatalogKind, str] = {
16      CatalogKind.ARTIST: "artist_id",
17      CatalogKind.STYLE: "style_id",
18      CatalogKind.CLASS_TYPE: "class_type_id",
19      CatalogKind.BRANDING: "branding_id",
20  }
21  FINAL_STATUSES = {VideoStatus.READY, VideoStatus.ERROR}
22
23
24  class VideoNotFoundError(Exception):
25      pass
26
27
28  class CatalogItemMissingError(Exception):
29      def __init__(self, field: str) -> None:
30          super().__init__(field)
31          self.field = field
32
33
34  class ProviderMismatchError(Exception):
35      pass
36
37
38  async def create_video(session: AsyncSession, provider: VideoProvider, data: VideoCreateIn) -> tuple[Video, str]:
39      await _ensure_catalog_items_exist(session, data.model_dump())
40      prepared = await provider.create_upload(data.title, data.size_bytes)
41      video = Video(
42          **data.model_dump(),
43          provider=provider.name,
44          provider_upload_id=prepared.upload_id,
45          provider_video_id=prepared.video_id,
46          status=VideoStatus.UPLOADING,
47      )
48      session.add(video)
49      await session.commit()
50      await session.refresh(video)
51      return video, prepared.upload_url
52
53
54  async def refresh_status(session: AsyncSession, provider: VideoProvider, video_id: int) -> Video:
55      video = await get_video(session, video_id)
56      _ensure_same_provider(video, provider)
57      if video.status in FINAL_STATUSES:
58          return video
59
60      await _sync_with_provider(video, provider)
61      await session.commit()
62      await session.refresh(video)
63      return video
64
65
66  async def get_video(session: AsyncSession, video_id: int) -> Video:
67      video = await session.get(Video, video_id)
68      if video is None:
69          raise VideoNotFoundError
70      return video
71
72
73  async def list_admin_videos(session: AsyncSession, provider: VideoProvider) -> Sequence[Video]:
74      result = await session.scalars(select(Video).order_by(Video.created_at.desc()))
75      videos = result.all()
76
77      synced: list[Video] = []
78      for video in videos:
79          if video.provider == provider.name and video.status not in FINAL_STATUSES:
80              try:
81                  await _sync_with_provider(video, provider)
82              except VideoProviderError as error:
83                  logger.warning("Could not sync video %s: %s (cause: %r)", video.id, error, error.__cause__)
84              else:
85                  synced.append(video)
86      if synced:
87          await session.commit()
88          for video in synced:
89              await session.refresh(video)
90      return videos
91
92
93  async def update_video(session: AsyncSession, provider: VideoProvider, video_id: int, data: VideoUpdateIn) -> Video:
94      video = await get_video(session, video_id)
95      changes = data.model_dump(exclude_unset=True)
96      await _ensure_catalog_items_exist(session, changes)
97
98      new_title = changes.get("title")
99      if new_title is not None and new_title != video.title and video.provider_video_id is not None:
100         _ensure_same_provider(video, provider)
101         await provider.update_title(video.provider_video_id, new_title)
102
103     for field, value in changes.items():
104         setattr(video, field, value)
105     await session.commit()
106     await session.refresh(video)
107     return video
108
109
110 async def delete_video(session: AsyncSession, provider: VideoProvider, video_id: int) -> None:
111     video = await get_video(session, video_id)
112     _ensure_same_provider(video, provider)
113
114     provider_video_id = video.provider_video_id
115     if provider_video_id is None and video.provider_upload_id is not None:
116         state = await provider.get_state(video.provider_upload_id, None)
117         provider_video_id = state.video_id
118     if provider_video_id is not None:
119         await provider.delete(provider_video_id)
120
121     await session.delete(video)
122     await session.commit()
123
124
125 async def list_public_videos(session: AsyncSession, filters: VideoFilters) -> Sequence[Video]:
126     query = select(Video).where(Video.status == VideoStatus.READY, Video.is_published.is_(True))
127     for field, value in filters.model_dump(exclude_none=True).items():
128         query = query.where(getattr(Video, field) == value)
129     result = await session.scalars(query.order_by(Video.created_at.desc()))
130     return result.all()
131
132
133 async def get_public_video(session: AsyncSession, video_id: int) -> Video:
134     video = await get_video(session, video_id)
135     if video.status != VideoStatus.READY or not video.is_published:
136         raise VideoNotFoundError
137     return video
138
139
140 async def _sync_with_provider(video: Video, provider: VideoProvider) -> None:
141     state = await provider.get_state(video.provider_upload_id, video.provider_video_id)
142     video.status = state.status
143     if state.video_id is not None:
144         video.provider_video_id = state.video_id
145     if state.playback_id is not None:
146         video.playback_id = state.playback_id
147     if state.duration_seconds is not None:
148         video.duration_seconds = state.duration_seconds
149     if state.thumbnail_url is not None:
150         video.thumbnail_url = state.thumbnail_url
151
152
153 def _ensure_same_provider(video: Video, provider: VideoProvider) -> None:
154     if video.provider != provider.name:
155         raise ProviderMismatchError
156
157
158 async def _ensure_catalog_items_exist(session: AsyncSession, values: Mapping[str, object]) -> None:
159     for kind, field in CATALOG_FIELDS.items():
160         if field in values and await session.get(MODELS[kind], values[field]) is None:
161             raise CatalogItemMissingError(field)
```

| Línea | Qué hace y por qué |
|---|---|
| 1-2 | Trae `logging` y dos tipos: `Mapping` ("algo parecido a un diccionario") y `Sequence` ("una lista que solo se lee"). |
| 4-5 | Trae `select` (para hacer consultas) y el tipo de la sesión. |
| 7-8 | **Reutiliza** el catálogo: `CatalogKind` (los 4 tipos) y `MODELS` (qué modelo corresponde a cada tipo), del paso 3. |
| 9-11 | Trae el modelo `Video`, las piezas de la plataforma y los schemas. |
| 13 | El logger de este archivo (`vimeo_backend.videos.service`). |
| 15-20 | Qué columna del vídeo corresponde a cada tipo de catálogo. |
| 21 | Los estados finales: `ready` y `error`. |
| 24-35 | Los errores propios del servicio. `CatalogItemMissingError` guarda qué campo falla (`field`), para que el router pueda decir `artist_id does not exist`. |
| 38 | `create_video` devuelve dos cosas: el vídeo y el enlace de subida. |
| 39 | Comprueba **primero** que existen el artista, el estilo, el tipo de clase y el branding. Así no se pide una subida a Mux con datos que luego no se podrían guardar. |
| 40 | Pide a la plataforma una subida. Si falla, salta `VideoProviderError` y no se guarda nada. |
| 41-47 | Crea el vídeo. `**data.model_dump()` copia todos los datos recibidos (título, descripción, catálogo, tamaño, publicado); el resto lo pone el backend: la plataforma, los identificadores y el estado `uploading`. |
| 48-50 | Lo añade, lo guarda y lo vuelve a leer para tener lo que pone la base de datos (`id`, `created_at`…). |
| 51 | Devuelve el vídeo y el enlace. |
| 54-56 | `refresh_status`: busca el vídeo y comprueba que es de esta plataforma. |
| 57-58 | Si ya está en un estado final, lo devuelve sin preguntar a Mux. |
| 60-63 | Si no, pregunta a la plataforma, guarda los cambios y vuelve a leer el vídeo (`updated_at` lo pone la base de datos). |
| 66-70 | `get_video`: busca por `id`. Si no existe, `VideoNotFoundError`. |
| 73-75 | `list_admin_videos`: lee todos los vídeos, del más nuevo al más antiguo. |
| 77 | Una lista para apuntar los vídeos que se actualizan. |
| 78-79 | Solo se pregunta a la plataforma por los vídeos que son suyos y que aún no han terminado. |
| 80-85 | Si la plataforma falla con un vídeo, se escribe un aviso en la consola y **se sigue con los demás**: la lista se devuelve igualmente, con el último estado conocido de ese vídeo. Si no falla, se apunta como actualizado. |
| 86-89 | Si se actualizó alguno, se guarda todo de una vez y se vuelven a leer. |
| 90 | Devuelve todos los vídeos. Esta es la **opción B** (ver 8.18). |
| 93-95 | `update_video`: busca el vídeo. `exclude_unset=True` deja solo los campos que venían en el JSON. |
| 96 | Si se cambia algún elemento del catálogo, comprueba que existe. |
| 98-101 | Si llega un título nuevo, distinto del actual, y el vídeo ya existe en la plataforma: comprueba que es de esta plataforma y cambia el título **primero en Mux**. Si Mux falla, salta el error antes de tocar la base de datos, así las dos siguen coincidiendo. |
| 103-104 | Aplica los cambios al vídeo, campo a campo (`setattr` cambia un dato por su nombre). |
| 105-107 | Guarda, vuelve a leer y devuelve. |
| 110-112 | `delete_video`: busca el vídeo y comprueba que es de esta plataforma. |
| 114-117 | Si aún no se sabe el identificador del vídeo en Mux pero sí el de la subida, pregunta a Mux: puede que ya haya creado el vídeo y el backend todavía no se haya enterado. |
| 118-119 | Si hay vídeo en Mux, lo borra. |
| 121-122 | Borra el vídeo de la base de datos. Si Mux falló antes, no se llega aquí: el vídeo se queda y se puede volver a intentar. |
| 125-126 | `list_public_videos`: solo vídeos listos y publicados. `.is_(True)` es la forma de SQLAlchemy de escribir `is true` en SQL. |
| 127-128 | `exclude_none=True` deja solo los filtros que se han enviado. Por cada uno, añade una condición. `getattr(Video, field)` es la columna con ese nombre. |
| 129-130 | Ordena del más nuevo al más antiguo y devuelve. |
| 133-137 | `get_public_video`: si el vídeo existe pero no está listo o no está publicado, responde **igual que si no existiera** (404). Así el público no sabe que hay vídeos ocultos. |
| 140-141 | `_sync_with_provider`: pregunta a la plataforma con los identificadores guardados. |
| 142 | Copia el estado. |
| 143-150 | Copia el resto de datos **solo si han llegado**. Así no se borra un dato que ya se tenía con un `None`. |
| 153-155 | `_ensure_same_provider`: si el vídeo es de otra plataforma, `ProviderMismatchError` (el router responde 409). |
| 158-161 | `_ensure_catalog_items_exist`: por cada tipo de catálogo, si su campo viene en los datos y no existe una fila con ese `id`, lanza el error con el nombre del campo. Sirve para crear (vienen los 4) y para editar (solo los que se cambien). |

> Si se cambia el título de un vídeo que aún se está subiendo (sin identificador en Mux), solo cambia en la base de datos. El vídeo que cree Mux después llevará en su panel el título original. No afecta a la web, que usa el título de la base de datos.

---

### 8.15 `src/vimeo_backend/videos/router.py` (capa 1, NUEVO)

Sigue el mismo patrón que el router del catálogo (7.8): recibe la petición, llama al servicio y convierte cada error del servicio en un código HTTP.

```python
1   import logging
2   from typing import Annotated
3
4   from fastapi import APIRouter, HTTPException, Query, status
5
6   from vimeo_backend.db.session import SessionDep
7   from vimeo_backend.videos import service
8   from vimeo_backend.videos.providers.base import VideoProviderError
9   from vimeo_backend.videos.providers.factory import VideoProviderDep
10  from vimeo_backend.videos.schemas import (
11      PublicVideoOut,
12      VideoCreateIn,
13      VideoFilters,
14      VideoOut,
15      VideoUpdateIn,
16      VideoUploadOut,
17  )
18
19  logger = logging.getLogger(__name__)
20
21  public_router = APIRouter(prefix="/videos", tags=["Videos"])
22  admin_router = APIRouter(prefix="/admin/videos", tags=["Admin Videos"])
23
24  PROVIDER_UNAVAILABLE = "Video platform is not available"
25  VIDEO_NOT_FOUND = "Video not found"
26  PROVIDER_MISMATCH = "Video belongs to another platform"
27
28
29  def _provider_unavailable(error: VideoProviderError) -> HTTPException:
30      logger.warning("Video platform failed: %s (cause: %r)", error, error.__cause__)
31      return HTTPException(status.HTTP_502_BAD_GATEWAY, PROVIDER_UNAVAILABLE)
32
33
34  @public_router.get("")
35  async def list_videos(filters: Annotated[VideoFilters, Query()], session: SessionDep) -> list[PublicVideoOut]:
36      videos = await service.list_public_videos(session, filters)
37      return [PublicVideoOut.model_validate(video) for video in videos]
38
39
40  @public_router.get("/{video_id}")
41  async def get_video(video_id: int, session: SessionDep) -> PublicVideoOut:
42      try:
43          video = await service.get_public_video(session, video_id)
44      except service.VideoNotFoundError:
45          raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
46      return PublicVideoOut.model_validate(video)
47
48
49  @admin_router.get("")
50  async def list_admin_videos(session: SessionDep, provider: VideoProviderDep) -> list[VideoOut]:
51      videos = await service.list_admin_videos(session, provider)
52      return [VideoOut.model_validate(video) for video in videos]
53
54
55  @admin_router.get("/{video_id}")
56  async def get_admin_video(video_id: int, session: SessionDep) -> VideoOut:
57      try:
58          video = await service.get_video(session, video_id)
59      except service.VideoNotFoundError:
60          raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
61      return VideoOut.model_validate(video)
62
63
64  @admin_router.post("", status_code=status.HTTP_201_CREATED)
65  async def create_video(payload: VideoCreateIn, session: SessionDep, provider: VideoProviderDep) -> VideoUploadOut:
66      try:
67          video, upload_url = await service.create_video(session, provider, payload)
68      except service.CatalogItemMissingError as error:
69          raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{error.field} does not exist") from None
70      except VideoProviderError as error:
71          raise _provider_unavailable(error) from None
72      return VideoUploadOut(video=VideoOut.model_validate(video), upload_url=upload_url)
73
74
75  @admin_router.post("/{video_id}/refresh-status")
76  async def refresh_video_status(video_id: int, session: SessionDep, provider: VideoProviderDep) -> VideoOut:
77      try:
78          video = await service.refresh_status(session, provider, video_id)
79      except service.VideoNotFoundError:
80          raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
81      except service.ProviderMismatchError:
82          raise HTTPException(status.HTTP_409_CONFLICT, PROVIDER_MISMATCH) from None
83      except VideoProviderError as error:
84          raise _provider_unavailable(error) from None
85      return VideoOut.model_validate(video)
86
87
88  @admin_router.patch("/{video_id}")
89  async def update_video(
90      video_id: int, payload: VideoUpdateIn, session: SessionDep, provider: VideoProviderDep
91  ) -> VideoOut:
92      try:
93          video = await service.update_video(session, provider, video_id, payload)
94      except service.VideoNotFoundError:
95          raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
96      except service.CatalogItemMissingError as error:
97          raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{error.field} does not exist") from None
98      except service.ProviderMismatchError:
99          raise HTTPException(status.HTTP_409_CONFLICT, PROVIDER_MISMATCH) from None
100     except VideoProviderError as error:
101         raise _provider_unavailable(error) from None
102     return VideoOut.model_validate(video)
103
104
105 @admin_router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
106 async def delete_video(video_id: int, session: SessionDep, provider: VideoProviderDep) -> None:
107     try:
108         await service.delete_video(session, provider, video_id)
109     except service.VideoNotFoundError:
110         raise HTTPException(status.HTTP_404_NOT_FOUND, VIDEO_NOT_FOUND) from None
111     except service.ProviderMismatchError:
112         raise HTTPException(status.HTTP_409_CONFLICT, PROVIDER_MISMATCH) from None
113     except VideoProviderError as error:
114         raise _provider_unavailable(error) from None
```

| Línea | Qué hace y por qué |
|---|---|
| 1-2 | Trae `logging` y `Annotated`. |
| 4 | Trae de FastAPI: `APIRouter` (grupo de rutas), `HTTPException` (responder con un error), `Query` (leer datos de la dirección) y `status` (los códigos con nombre, como `HTTP_404_NOT_FOUND`). |
| 6 | El atajo para pedir una sesión de base de datos. |
| 7 | Trae el **módulo** del servicio entero. Las llamadas se escriben `service.create_video(...)`, así se ve claramente qué viene de la capa 4. |
| 8-9 | El error de la plataforma y el atajo para pedir la plataforma. |
| 10-17 | Los schemas de entrada y de salida. |
| 19 | El logger de este archivo (`vimeo_backend.videos.router`). |
| 21-22 | Dos grupos de rutas: el público (`/videos`) y el de administración (`/admin/videos`). `tags` los agrupa en la documentación de `/docs`. |
| 24-26 | Los mensajes de error, escritos una sola vez y usados en varias rutas. |
| 29-31 | `_provider_unavailable`: escribe en la consola el detalle del fallo (el mensaje y su causa; `%r` muestra también el tipo de la causa) como aviso (`WARNING`), y prepara un 502 con un mensaje corto para el navegador. **Devuelve** el error en vez de lanzarlo, para que en cada ruta se lea `raise _provider_unavailable(error)`: así queda claro que la ruta termina ahí. |
| 34-35 | `GET /videos`. `Annotated[VideoFilters, Query()]` le dice a FastAPI que lea los 4 filtros de la dirección y los junte en un solo objeto. |
| 36-37 | Pide la lista al servicio y convierte cada vídeo en su forma pública. |
| 40-46 | `GET /videos/{video_id}`: si el servicio dice que no existe, 404. |
| 49-52 | `GET /admin/videos`: necesita la plataforma porque actualiza los vídeos pendientes. |
| 55-61 | `GET /admin/videos/{video_id}`: no necesita la plataforma porque no pregunta a Mux. |
| 64 | `POST /admin/videos` responde 201 ("creado"). |
| 65-67 | Recibe los datos, la sesión y la plataforma, y llama al servicio. |
| 68-69 | Elemento del catálogo que no existe → 422 con el campo, por ejemplo `artist_id does not exist`. |
| 70-71 | La plataforma falla → se escribe en la consola y se responde 502. |
| 72 | Responde con el vídeo y el enlace de subida. |
| 75-85 | `POST /admin/videos/{video_id}/refresh-status`: 404 si no existe, 409 si es de otra plataforma, 502 si la plataforma falla. |
| 88-102 | `PATCH /admin/videos/{video_id}`: los mismos errores, más el 422 del catálogo. |
| 105-114 | `DELETE /admin/videos/{video_id}`: responde 204 ("hecho, sin contenido"), por eso no devuelve nada. |
| — | `from None` en cada `raise`: el error del servicio ya se ha convertido (y, si es de la plataforma, ya se ha escrito en la consola), así que se oculta para que no aparezca dos veces. |

---

### 8.16 Cambios en `src/vimeo_backend/main.py`

```python
1  from collections.abc import AsyncGenerator
2  from contextlib import asynccontextmanager
3
4  from fastapi import FastAPI
5  from sqlalchemy import text
6  from sqlalchemy.ext.asyncio import async_sessionmaker
7
8  from vimeo_backend.catalog.router import admin_router as catalog_admin_router
9  from vimeo_backend.catalog.router import public_router as catalog_public_router
10 from vimeo_backend.core.config import get_settings
11 from vimeo_backend.core.logging_config import configure_logging
12 from vimeo_backend.db.session import SessionDep, create_engine
13 from vimeo_backend.videos.providers.factory import open_video_provider
14 from vimeo_backend.videos.router import admin_router as videos_admin_router
15 from vimeo_backend.videos.router import public_router as videos_public_router
16
17
18 @asynccontextmanager
19 async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
20     settings = get_settings()
21     configure_logging(settings.log_level)
22     engine = create_engine(settings)
23     app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
24     async with open_video_provider(settings) as video_provider:
25         app.state.video_provider = video_provider
26         yield
27     await engine.dispose()
28
29
30 app = FastAPI(title="Vimeo Backend", lifespan=lifespan)
31
32 app.include_router(catalog_public_router)
33 app.include_router(catalog_admin_router)
34 app.include_router(videos_public_router)
35 app.include_router(videos_admin_router)
36
37
38 @app.get("/health")
39 async def health() -> dict[str, str]:
40     return {"status": "ok"}
41
42
43 @app.get("/health/db")
44 async def health_db(session: SessionDep) -> dict[str, str]:
45     await session.execute(text("select 1"))
46     return {"status": "ok"}
```

Solo se explican las líneas que cambian respecto a 5.8 y 7.10.

| Línea | Qué hace y por qué |
|---|---|
| 11 | Trae `configure_logging` (8.8). |
| 13 | Trae `open_video_provider` (8.12). |
| 14-15 | Traen los dos grupos de rutas de vídeos con nombres distintos de los del catálogo. |
| 20 | Lee la configuración una vez y la guarda, porque ahora se usa en tres sitios. |
| 21 | Prepara los mensajes de consola **lo primero**, para que cualquier mensaje del arranque ya salga con el formato correcto. |
| 22 | Crea el engine con esa configuración. |
| 24 | Abre la plataforma de vídeo. Si faltan las claves de Mux, aquí salta el error y la API no arranca. |
| 25 | La guarda en `app.state` para que `get_video_provider` la encuentre (igual que la fábrica de sesiones). |
| 26 | El `yield` está **dentro** del `async with`: la plataforma está abierta mientras la aplicación funciona. Al apagar, se sale del bloque y se cierran sus conexiones. |
| 27 | Después, se cierran las conexiones con la base de datos, como antes. |
| 34-35 | Registran las rutas de vídeos. |

### 8.17 Tests

En total hay **92 tests**: los 14 de antes del paso 5 más **78 nuevos**. Ninguno se conecta a Supabase ni a Mux: cada archivo sustituye por una pieza falsa justo lo que hay alrededor de lo que prueba.

| Archivo | Qué prueba | Qué se sustituye | Tests |
|---|---|---|---|
| `conftest.py` | Nada: prepara piezas para los demás | — | — |
| `test_config.py` | La configuración (8.7) | Nada | 5 (2 de antes + 3 nuevos) |
| `test_logging_config.py` | Los mensajes en la consola (8.8) | Las funciones de `logging` | 1 |
| `test_video_provider_factory.py` | La fábrica (8.12) | Nada (crearla no se conecta a Mux) | 4 |
| `test_mux_provider.py` | El adaptador de Mux (8.11) | La conexión a internet | 14 |
| `test_video_service.py` | El servicio, capa 4 (8.14) | La base de datos y la plataforma | 24 |
| `test_videos.py` | Las rutas, capa 1 (8.15) | El servicio | 32 |

Los 92 salen de sumar estos 80 con los 11 de `test_catalog.py` y el de `test_health.py`, que no cambian.

**Tres herramientas nuevas**

- **Tests asíncronos (`pytest.mark.anyio`)**: el servicio y el adaptador de Mux son funciones `async`, y un test normal no puede esperarlas. `anyio` es una librería que ya llega instalada con FastAPI y trae un complemento para pytest: marcando el test, pytest lo ejecuta como función `async`. Los tests de rutas no lo necesitan, porque el `TestClient` se encarga solo.
- **`caplog`**: una fixture que trae pytest. Recoge los mensajes de `logging` que se escriben durante el test, para comprobar que se avisó de un fallo y con qué texto.
- **`httpx.MockTransport`**: una "red falsa". El adaptador de Mux cree que habla con internet, pero cada petición llega a una función nuestra que devuelve la respuesta que hayamos preparado.

#### `tests/conftest.py` (CAMBIA)

```python
1  from collections.abc import Iterator
2
3  import pytest
4  from fastapi.testclient import TestClient
5
6  from vimeo_backend.db.session import get_session
7  from vimeo_backend.main import app
8  from vimeo_backend.videos.providers.factory import get_video_provider
9
10
11 @pytest.fixture
12 def client() -> Iterator[TestClient]:
13     app.dependency_overrides[get_session] = lambda: None
14     app.dependency_overrides[get_video_provider] = lambda: None
15     yield TestClient(app)
16     app.dependency_overrides.clear()
17
18
19 @pytest.fixture
20 def anyio_backend() -> str:
21     return "asyncio"
```

| Línea | Qué hace y por qué |
|---|---|
| 1-7 | Igual que en el paso 3 (ver 7.11). |
| 8 | **Nuevo:** trae `get_video_provider`, la función que entrega la plataforma a las rutas (ver 8.12). |
| 14 | **Nuevo:** igual que con la sesión (línea 13), le dice a FastAPI "cuando una ruta pida la plataforma, dale `None`". Los tests de rutas sustituyen el servicio por funciones falsas, así que la plataforma nunca se llega a usar. Sin esta línea, FastAPI buscaría `app.state.video_provider`, que solo existe si la aplicación arranca de verdad, y daría error. |
| 15-16 | Igual que antes. `clear()` deshace las dos sustituciones. |
| 19-21 | **Nueva fixture `anyio_backend`:** los tests marcados con `anyio` piden esta pieza para saber con qué motor ejecutarse. Por defecto, `anyio` ejecuta cada test una vez **por cada motor que encuentre instalado**. Hoy solo está `asyncio` (el que trae Python y usa FastAPI), pero si algún día se instalara otro, como `trio`, cada test se ejecutaría dos veces. Devolver `"asyncio"` fija el motor y evita esa sorpresa. |

#### `tests/test_config.py` (CAMBIA)

```python
1  import pytest
2  from pydantic import ValidationError
3
4  from vimeo_backend.core.config import Settings
5
6
7  def test_async_database_url_uses_asyncpg_driver() -> None:
8      settings = Settings(database_url="postgresql://user:pass@host:5432/db")
9
10     assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"
11
12
13 def test_async_database_url_accepts_postgres_scheme() -> None:
14     settings = Settings(database_url="postgres://user:pass@host:5432/db")
15
16     assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"
17
18
19 def test_unknown_video_provider_is_rejected() -> None:
20     with pytest.raises(ValidationError):
21         Settings(database_url="postgresql://user:pass@host:5432/db", video_provider="youtube")
22
23
24 def test_log_level_defaults_to_info() -> None:
25     settings = Settings(_env_file=None, database_url="postgresql://user:pass@host:5432/db")
26
27     assert settings.log_level == "INFO"
28
29
30 def test_unknown_log_level_is_rejected() -> None:
31     with pytest.raises(ValidationError):
32         Settings(database_url="postgresql://user:pass@host:5432/db", log_level="LOUD")
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | **Nuevo:** trae pytest, para usar `pytest.raises`. |
| 2 | **Nuevo:** trae `ValidationError`, el error que lanza Pydantic cuando un valor no es válido. |
| 7-16 | Los dos tests del paso 2 (ver 5.9). |
| 19 | Test: una plataforma desconocida tiene que rechazarse. |
| 20 | `with pytest.raises(ValidationError):` significa "lo que va dentro **tiene que** lanzar este error". Si no lo lanza, el test falla. |
| 21 | Crea una configuración con `video_provider="youtube"`. Como el campo solo admite `mux` (ver 8.7), Pydantic lanza el error. |
| 24 | Test: si no se indica `log_level`, vale `INFO`. |
| 25 | `_env_file=None` hace que esta configuración **no lea el `.env`**. Sin esto, si en tu `.env` pusieras `LOG_LEVEL=DEBUG`, el test fallaría aunque el código estuviera bien. |
| 27 | Comprueba el valor por defecto. |
| 30-32 | Un nivel que no existe (`"LOUD"`) tiene que rechazarse. |

> `_env_file=None` evita el `.env`, pero no las variables de la terminal. Si tienes puesto `$env:LOG_LEVEL` en esa terminal, el test de la línea 24 falla. Se quita con `Remove-Item Env:LOG_LEVEL`.

#### `tests/test_logging_config.py` (NUEVO)

```python
1  import logging
2
3  import pytest
4
5  from vimeo_backend.core import logging_config
6
7
8  def test_configure_logging_sets_format_and_app_level(monkeypatch: pytest.MonkeyPatch) -> None:
9      basic_config_calls: list[dict[str, object]] = []
10     levels: list[str] = []
11     monkeypatch.setattr(logging, "basicConfig", lambda **kwargs: basic_config_calls.append(kwargs))
12     monkeypatch.setattr(logging.getLogger(logging_config.APP_LOGGER), "setLevel", levels.append)
13
14     logging_config.configure_logging("DEBUG")
15
16     assert basic_config_calls == [{"format": logging_config.LOG_FORMAT}]
17     assert levels == ["DEBUG"]
18     assert logging_config.__name__.startswith(logging_config.APP_LOGGER + ".")
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `logging`, para poder sustituir sus funciones. |
| 3 | Trae pytest. |
| 5 | Trae el **archivo** `logging_config` entero (no solo la función), para usar también sus constantes `APP_LOGGER` y `LOG_FORMAT`. |
| 8 | El test pide `monkeypatch`, que sirve para sustituir funciones durante el test (ver 7.11). |
| 9-10 | Dos listas vacías donde se apuntarán las llamadas: qué se pasó a `basicConfig` y qué nivel se puso. |
| 11 | Sustituye `logging.basicConfig` por una función de una línea que solo apunta lo que recibe. Así el test no cambia de verdad la configuración de mensajes de pytest. `**kwargs` recoge los argumentos con nombre, por ejemplo `format=...`. |
| 12 | Sustituye `setLevel`, pero **solo en el logger de la aplicación**: lo que se le pase se añade a la lista `levels`. Si el código pusiera el nivel en otro logger, la lista se quedaría vacía y el test fallaría. |
| 14 | Llama a la función que se prueba, con el nivel `DEBUG`. |
| 16 | Comprueba que `basicConfig` se llamó una sola vez y solo con el formato. |
| 17 | Comprueba que el logger de la aplicación recibió el nivel `DEBUG`. |
| 18 | `logging_config.__name__` es el nombre con el que se importa el archivo: `vimeo_backend.core.logging_config`. Comprueba que empieza por `APP_LOGGER` más un punto. Si algún día se cambia el nombre del paquete y no el de `APP_LOGGER`, los mensajes de los archivos dejarían de colgar de él (ver 8.8) y este test avisaría. |

#### `tests/test_video_provider_factory.py` (NUEVO)

```python
1  import pytest
2
3  from vimeo_backend.core.config import Settings
4  from vimeo_backend.videos.providers.factory import open_video_provider
5  from vimeo_backend.videos.providers.mux import MuxProvider
6
7  pytestmark = pytest.mark.anyio
8
9  DATABASE_URL = "postgresql://user:pass@host:5432/db"
10
11
12 async def test_open_video_provider_creates_mux_provider() -> None:
13     settings = Settings(database_url=DATABASE_URL, mux_token_id="id", mux_token_secret="secret")
14
15     async with open_video_provider(settings) as provider:
16         assert isinstance(provider, MuxProvider)
17         assert provider.name == "mux"
18
19
20 @pytest.mark.parametrize(("token_id", "token_secret"), [(None, "secret"), ("id", None), ("", "")])
21 async def test_open_video_provider_requires_mux_tokens(token_id: str | None, token_secret: str | None) -> None:
22     settings = Settings(database_url=DATABASE_URL, mux_token_id=token_id, mux_token_secret=token_secret)
23
24     with pytest.raises(RuntimeError, match="MUX_TOKEN_ID"):
25         async with open_video_provider(settings):
26             pass
```

| Línea | Qué hace y por qué |
|---|---|
| 1-5 | Traen pytest, la configuración, la fábrica y la clase `MuxProvider`. |
| 7 | `pytestmark` es un nombre especial: la marca que se le asigna se aplica a **todos los tests del archivo**. Con `pytest.mark.anyio`, todos se ejecutan como funciones `async`. |
| 9 | Una dirección de base de datos inventada, para no repetirla. La configuración la exige, aunque aquí no se usa. |
| 12 | Test: con las dos claves, la fábrica crea el adaptador de Mux. Es `async def` porque la fábrica es asíncrona. |
| 13 | Configuración con claves inventadas. |
| 15 | Abre la fábrica igual que hace `main.py` al arrancar (ver 8.16). Crear el navegador de httpx **no hace ninguna petición**, así que no hace falta internet. |
| 16-17 | Comprueba que lo que entrega es un `MuxProvider` y que se llama `"mux"`, el valor que se guardará en la columna `provider`. |
| 20 | Se ejecuta 3 veces: sin `token_id`, sin `token_secret`, y con los dos vacíos (`""`). El tercer caso comprueba que un `MUX_TOKEN_ID=` sin valor en el `.env` también cuenta como "falta". |
| 21-22 | El test recibe los dos valores de la fila y crea la configuración con ellos. Los valores que se pasan así tienen prioridad sobre el `.env`, por eso el test no depende de tus claves reales. |
| 24 | Exige un `RuntimeError` cuyo mensaje contenga `MUX_TOKEN_ID`. `match` busca ese texto dentro del mensaje. |
| 25-26 | Intenta abrir la fábrica. `pass` significa "no hacer nada": no se llega a esa línea, porque el error salta antes. |

#### `tests/test_mux_provider.py` (NUEVO)

```python
1   import json
2
3   import httpx
4   import pytest
5
6   from vimeo_backend.videos.providers.base import ProviderVideoState, VideoProviderError, VideoStatus
7   from vimeo_backend.videos.providers.mux import MuxProvider
8
9   pytestmark = pytest.mark.anyio
10
11  Responses = dict[tuple[str, str], httpx.Response]
12
13
14  def make_provider(responses: Responses, sent: list[httpx.Request], test_mode: bool = False) -> MuxProvider:
15      def handler(request: httpx.Request) -> httpx.Response:
16          sent.append(request)
17          return responses[(request.method, request.url.path)]
18
19      client = httpx.AsyncClient(base_url="https://api.mux.com", transport=httpx.MockTransport(handler))
20      return MuxProvider(client, cors_origin="http://localhost:5173", test_mode=test_mode)
21
22
23  async def test_create_upload_sends_settings_and_returns_upload() -> None:
24      sent: list[httpx.Request] = []
25      responses = {
26          ("POST", "/video/v1/uploads"): httpx.Response(
27              201, json={"data": {"id": "up1", "url": "https://storage.example/up1", "status": "waiting"}}
28          )
29      }
30      provider = make_provider(responses, sent, test_mode=True)
31
32      prepared = await provider.create_upload("Bachata combo", size_bytes=1000)
33
34      assert prepared.upload_url == "https://storage.example/up1"
35      assert prepared.upload_id == "up1"
36      assert prepared.video_id is None
37      assert json.loads(sent[0].content) == {
38          "cors_origin": "http://localhost:5173",
39          "test": True,
40          "new_asset_settings": {"playback_policies": ["public"], "meta": {"title": "Bachata combo"}},
41      }
42
43
44  async def test_get_state_while_upload_is_waiting() -> None:
45      sent: list[httpx.Request] = []
46      responses = {("GET", "/video/v1/uploads/up1"): httpx.Response(200, json={"data": {"status": "waiting"}})}
47      provider = make_provider(responses, sent)
48
49      state = await provider.get_state(upload_id="up1", video_id=None)
50
51      assert state == ProviderVideoState(status=VideoStatus.UPLOADING)
52      assert len(sent) == 1
53
54
55  @pytest.mark.parametrize("upload_status", ["errored", "cancelled", "timed_out"])
56  async def test_get_state_when_upload_failed(upload_status: str) -> None:
57      responses = {("GET", "/video/v1/uploads/up1"): httpx.Response(200, json={"data": {"status": upload_status}})}
58      provider = make_provider(responses, [])
59
60      state = await provider.get_state(upload_id="up1", video_id=None)
61
62      assert state == ProviderVideoState(status=VideoStatus.ERROR)
63
64
65  async def test_get_state_follows_upload_to_asset() -> None:
66      responses = {
67          ("GET", "/video/v1/uploads/up1"): httpx.Response(
68              200, json={"data": {"status": "asset_created", "asset_id": "as1"}}
69          ),
70          ("GET", "/video/v1/assets/as1"): httpx.Response(200, json={"data": {"id": "as1", "status": "preparing"}}),
71      }
72      provider = make_provider(responses, [])
73
74      state = await provider.get_state(upload_id="up1", video_id=None)
75
76      assert state == ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1")
77
78
79  async def test_get_state_when_asset_is_ready() -> None:
80      asset = {"id": "as1", "status": "ready", "duration": 125.4, "playback_ids": [{"id": "pb1", "policy": "public"}]}
81      responses = {("GET", "/video/v1/assets/as1"): httpx.Response(200, json={"data": asset})}
82      provider = make_provider(responses, [])
83
84      state = await provider.get_state(upload_id="up1", video_id="as1")
85
86      assert state == ProviderVideoState(
87          status=VideoStatus.READY,
88          video_id="as1",
89          playback_id="pb1",
90          duration_seconds=125,
91          thumbnail_url="https://image.mux.com/pb1/thumbnail.jpg",
92      )
93
94
95  async def test_get_state_when_asset_errored() -> None:
96      responses = {
97          ("GET", "/video/v1/assets/as1"): httpx.Response(200, json={"data": {"id": "as1", "status": "errored"}})
98      }
99      provider = make_provider(responses, [])
100
101     state = await provider.get_state(upload_id=None, video_id="as1")
102
103     assert state == ProviderVideoState(status=VideoStatus.ERROR, video_id="as1")
104
105
106 async def test_get_state_without_ids_raises() -> None:
107     provider = make_provider({}, [])
108
109     with pytest.raises(VideoProviderError):
110         await provider.get_state(upload_id=None, video_id=None)
111
112
113 async def test_update_title_patches_asset_meta() -> None:
114     sent: list[httpx.Request] = []
115     responses = {("PATCH", "/video/v1/assets/as1"): httpx.Response(200, json={"data": {"id": "as1"}})}
116     provider = make_provider(responses, sent)
117
118     await provider.update_title("as1", "New title")
119
120     assert json.loads(sent[0].content) == {"meta": {"title": "New title"}}
121
122
123 @pytest.mark.parametrize("status_code", [204, 404])
124 async def test_delete_accepts_deleted_or_missing_asset(status_code: int) -> None:
125     sent: list[httpx.Request] = []
126     responses = {("DELETE", "/video/v1/assets/as1"): httpx.Response(status_code)}
127     provider = make_provider(responses, sent)
128
129     await provider.delete("as1")
130
131     assert len(sent) == 1
132
133
134 async def test_mux_error_response_raises_provider_error() -> None:
135     responses = {("GET", "/video/v1/assets/as1"): httpx.Response(500)}
136     provider = make_provider(responses, [])
137
138     with pytest.raises(VideoProviderError):
139         await provider.get_state(upload_id=None, video_id="as1")
140
141
142 async def test_network_error_raises_provider_error() -> None:
143     def handler(request: httpx.Request) -> httpx.Response:
144         raise httpx.ConnectError("Mux is unreachable", request=request)
145
146     client = httpx.AsyncClient(base_url="https://api.mux.com", transport=httpx.MockTransport(handler))
147     provider = MuxProvider(client, cors_origin="*")
148
149     with pytest.raises(VideoProviderError):
150         await provider.delete("as1")
```

**Cómo funciona la red falsa (líneas 11-20)**

Cada test prepara un diccionario con las respuestas que daría Mux: la clave es el método y la dirección (`("GET", "/video/v1/uploads/up1")`) y el valor, la respuesta. Si el adaptador pide algo que no está en el diccionario, el test falla con `KeyError`. Así cada test comprueba también **qué direcciones de Mux se piden**, y no solo el resultado.

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `json`, para leer el contenido que el adaptador envía a Mux. |
| 3-4 | Traen httpx y pytest. |
| 6-7 | Traen las piezas comunes (ver 8.10) y el adaptador. |
| 9 | Todos los tests del archivo son asíncronos. |
| 11 | `Responses` es un nombre corto para el tipo "diccionario de (método, dirección) a respuesta". |
| 14 | `make_provider` crea un `MuxProvider` conectado a la red falsa. Recibe las respuestas preparadas, una lista `sent` donde se apuntará cada petición y, opcionalmente, el modo de prueba. |
| 15-17 | `handler` recibe cada petición del adaptador en lugar de internet: la apunta en `sent` y devuelve la respuesta preparada para ese método y esa dirección. |
| 19 | Un navegador de httpx con la misma dirección base que el real, pero con `transport=httpx.MockTransport(handler)`: nada sale a internet. |
| 20 | Crea el adaptador con ese navegador. |
| 23 | Test de `create_upload`. |
| 24 | Lista para apuntar las peticiones. |
| 25-29 | La respuesta que daría Mux al crear la subida: código 201 y los datos dentro de `"data"`, como hace la API real. |
| 30 | Adaptador en modo de prueba. |
| 32 | Pide preparar una subida. |
| 34-36 | Comprueba el resultado: el enlace, el id de la subida y que todavía **no hay** id del vídeo (Mux lo crea cuando termina la subida). |
| 37-41 | Comprueba el contenido exacto enviado a Mux: el origen permitido, `"test": True` (porque se creó en modo de prueba), reproducción pública y el título. Si alguien cambia lo que se envía, este test lo detecta. |
| 44-52 | Si la subida sigue esperando (`waiting`), el estado es "subiendo". La línea 52 comprueba que se hizo **una sola** petición: todavía no hay vídeo, así que no tiene sentido preguntar por él. |
| 55-62 | Se ejecuta 3 veces: si la subida falló, se canceló o caducó, el estado es `error`. Se pasa `[]` como `sent` porque aquí no se revisan las peticiones. |
| 65-76 | Si la subida ya creó el vídeo (`asset_created`), el adaptador **sigue** al vídeo: lee su id (`as1`) y lo consulta. Como el vídeo aún se está preparando (`preparing`), el estado es "procesando" y ya trae el id del vídeo. Hay dos respuestas preparadas porque se hacen dos peticiones. |
| 79-92 | Vídeo listo. Solo está preparada la respuesta del vídeo: como ya se conoce su id, el adaptador no pregunta por la subida (si lo hiciera, el test fallaría con `KeyError`). Comprueba que la duración `125.4` se redondea a `125`, que coge el `playback_id` y que la miniatura se construye con él. |
| 95-103 | Si Mux no pudo procesar el vídeo (`errored`), el estado es `error` y se conserva su id. |
| 106-110 | Sin id de subida ni de vídeo no hay nada que consultar: tiene que lanzar `VideoProviderError`. El diccionario vacío (`{}`) confirma que ni lo intenta. |
| 113-120 | Cambiar el título envía un `PATCH` con `{"meta": {"title": ...}}`. |
| 123-131 | Se ejecuta 2 veces. Borrar acepta tanto 204 ("borrado") como 404 ("ya no existía"): si alguien borró el vídeo a mano en el panel de Mux, borrarlo desde la API no tiene que fallar. |
| 134-139 | Si Mux responde con un error (500), el adaptador lanza `VideoProviderError`. Esto es lo que el router convierte en 502. |
| 142-150 | Si no se puede ni conectar (como cuando no hay internet), también lanza `VideoProviderError`. Aquí `handler` **lanza** un error de conexión en vez de devolver una respuesta, por eso el navegador se crea a mano en lugar de con `make_provider`. |

#### `tests/test_video_service.py` (NUEVO)

```python
1   import logging
2
3   import pytest
4   from sqlalchemy import Select
5
6   from vimeo_backend.catalog.models import Artist, Branding, ClassType, Style
7   from vimeo_backend.videos import service
8   from vimeo_backend.videos.models import Video
9   from vimeo_backend.videos.providers.base import PreparedUpload, ProviderVideoState, VideoProviderError, VideoStatus
10  from vimeo_backend.videos.schemas import VideoCreateIn, VideoFilters, VideoUpdateIn
11
12  pytestmark = pytest.mark.anyio
13
14
15  class FakeResult:
16      def __init__(self, rows: list[object]) -> None:
17          self.rows = rows
18
19      def all(self) -> list[object]:
20          return self.rows
21
22
23  class FakeSession:
24      def __init__(self, rows: list[object]) -> None:
25          self.rows = {(type(row), row.id): row for row in rows}
26          self.added: list[object] = []
27          self.deleted: list[object] = []
28          self.refreshed: list[object] = []
29          self.queries: list[Select] = []
30          self.commits = 0
31
32      async def get(self, model: type, key: int) -> object | None:
33          return self.rows.get((model, key))
34
35      async def scalars(self, query: Select) -> FakeResult:
36          self.queries.append(query)
37          return FakeResult([row for row in self.rows.values() if isinstance(row, Video)])
38
39      def add(self, row: object) -> None:
40          self.added.append(row)
41
42      async def delete(self, row: object) -> None:
43          self.deleted.append(row)
44
45      async def commit(self) -> None:
46          self.commits += 1
47
48      async def refresh(self, row: object) -> None:
49          self.refreshed.append(row)
50
51
52  class FakeProvider:
53      name = "mux"
54
55      def __init__(self, state: ProviderVideoState | None = None, error: Exception | None = None) -> None:
56          self.state = state
57          self.error = error
58          self.calls: list[tuple[object, ...]] = []
59
60      async def create_upload(self, title: str, size_bytes: int) -> PreparedUpload:
61          self.calls.append(("create_upload", title, size_bytes))
62          return PreparedUpload(upload_url="https://upload.example/up1", upload_id="up1")
63
64      async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState:
65          self.calls.append(("get_state", upload_id, video_id))
66          if self.error is not None:
67              raise self.error
68          assert self.state is not None
69          return self.state
70
71      async def update_title(self, video_id: str, title: str) -> None:
72          self.calls.append(("update_title", video_id, title))
73
74      async def delete(self, video_id: str) -> None:
75          self.calls.append(("delete", video_id))
76
77
78  def to_sql(query: Select) -> str:
79      return str(query.compile(compile_kwargs={"literal_binds": True}))
80
81
82  def catalog_rows() -> list[object]:
83      return [Artist(id=1, name="A"), Style(id=2, name="S"), ClassType(id=3, name="C"), Branding(id=4, name="B")]
84
85
86  def video_input() -> VideoCreateIn:
87      return VideoCreateIn(
88          title="Bachata combo", artist_id=1, style_id=2, class_type_id=3, branding_id=4, size_bytes=5000
89      )
90
91
92  def saved_video(**changes: object) -> Video:
93      fields: dict[str, object] = {"id": 7, "provider": "mux", "provider_upload_id": "up1", "status": "uploading"}
94      return Video(**(fields | changes))
95
96
97  async def test_create_video_prepares_upload_and_saves_video() -> None:
98      session = FakeSession(catalog_rows())
99      provider = FakeProvider()
100
101     video, upload_url = await service.create_video(session, provider, video_input())
102
103     assert upload_url == "https://upload.example/up1"
104     assert provider.calls == [("create_upload", "Bachata combo", 5000)]
105     assert session.added == [video]
106     assert session.commits == 1
107     assert video.title == "Bachata combo"
108     assert video.artist_id == 1
109     assert video.size_bytes == 5000
110     assert video.provider == "mux"
111     assert video.provider_upload_id == "up1"
112     assert video.provider_video_id is None
113     assert video.status == VideoStatus.UPLOADING
114
115
116 async def test_create_video_with_missing_catalog_item_does_not_call_provider() -> None:
117     rows = [row for row in catalog_rows() if not isinstance(row, Style)]
118     session = FakeSession(rows)
119     provider = FakeProvider()
120
121     with pytest.raises(service.CatalogItemMissingError) as error:
122         await service.create_video(session, provider, video_input())
123
124     assert error.value.field == "style_id"
125     assert provider.calls == []
126     assert session.added == []
127
128
129 async def test_refresh_status_saves_provider_state() -> None:
130     video = saved_video()
131     session = FakeSession([video])
132     provider = FakeProvider(
133         ProviderVideoState(
134             status=VideoStatus.READY,
135             video_id="as1",
136             playback_id="pb1",
137             duration_seconds=125,
138             thumbnail_url="https://image.mux.com/pb1/thumbnail.jpg",
139         )
140     )
141
142     result = await service.refresh_status(session, provider, 7)
143
144     assert result is video
145     assert provider.calls == [("get_state", "up1", None)]
146     assert video.status == VideoStatus.READY
147     assert video.provider_video_id == "as1"
148     assert video.playback_id == "pb1"
149     assert video.duration_seconds == 125
150     assert video.thumbnail_url == "https://image.mux.com/pb1/thumbnail.jpg"
151     assert session.commits == 1
152
153
154 async def test_refresh_status_keeps_known_ids_when_state_has_none() -> None:
155     video = saved_video(provider_video_id="as1", status="processing")
156     session = FakeSession([video])
157     provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING))
158
159     await service.refresh_status(session, provider, 7)
160
161     assert provider.calls == [("get_state", "up1", "as1")]
162     assert video.provider_video_id == "as1"
163     assert video.status == VideoStatus.PROCESSING
164
165
166 @pytest.mark.parametrize("final_status", ["ready", "error"])
167 async def test_refresh_status_skips_provider_for_final_status(final_status: str) -> None:
168     video = saved_video(status=final_status)
169     session = FakeSession([video])
170     provider = FakeProvider()
171
172     result = await service.refresh_status(session, provider, 7)
173
174     assert result is video
175     assert provider.calls == []
176     assert session.commits == 0
177
178
179 async def test_refresh_status_rejects_video_from_another_provider() -> None:
180     session = FakeSession([saved_video(provider="vimeo")])
181     provider = FakeProvider()
182
183     with pytest.raises(service.ProviderMismatchError):
184         await service.refresh_status(session, provider, 7)
185
186     assert provider.calls == []
187
188
189 async def test_refresh_status_of_missing_video_raises() -> None:
190     with pytest.raises(service.VideoNotFoundError):
191         await service.refresh_status(FakeSession([]), FakeProvider(), 99)
192
193
194 async def test_list_admin_videos_syncs_only_pending_videos_of_current_provider() -> None:
195     pending = saved_video(id=1)
196     ready = saved_video(id=2, status="ready")
197     from_vimeo = saved_video(id=3, provider="vimeo", provider_upload_id="up3")
198     session = FakeSession([pending, ready, from_vimeo])
199     provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1"))
200
201     videos = await service.list_admin_videos(session, provider)
202
203     assert videos == [pending, ready, from_vimeo]
204     assert provider.calls == [("get_state", "up1", None)]
205     assert pending.status == VideoStatus.PROCESSING
206     assert pending.provider_video_id == "as1"
207     assert session.commits == 1
208     assert session.refreshed == [pending]
209     assert "ORDER BY videos.created_at DESC" in to_sql(session.queries[0])
210
211
212 async def test_list_admin_videos_still_lists_when_provider_fails(caplog: pytest.LogCaptureFixture) -> None:
213     video = saved_video()
214     session = FakeSession([video])
215     provider = FakeProvider(error=VideoProviderError("Mux responded 500 to GET /video/v1/uploads/up1"))
216
217     videos = await service.list_admin_videos(session, provider)
218
219     assert videos == [video]
220     assert video.status == "uploading"
221     assert session.commits == 0
222     assert caplog.record_tuples == [
223         (
224             "vimeo_backend.videos.service",
225             logging.WARNING,
226             "Could not sync video 7: Mux responded 500 to GET /video/v1/uploads/up1 (cause: None)",
227         )
228     ]
229
230
231 async def test_update_video_saves_changes_and_renames_in_provider() -> None:
232     video = saved_video(title="Old", description="Text", provider_video_id="as1")
233     session = FakeSession([video, *catalog_rows()])
234     provider = FakeProvider()
235     data = VideoUpdateIn(title="New", description=None, style_id=2, is_published=False)
236
237     result = await service.update_video(session, provider, 7, data)
238
239     assert result is video
240     assert provider.calls == [("update_title", "as1", "New")]
241     assert video.title == "New"
242     assert video.description is None
243     assert video.style_id == 2
244     assert video.is_published is False
245     assert session.commits == 1
246
247
248 @pytest.mark.parametrize(
249     ("title", "provider_video_id"),
250     [("Same", "as1"), ("New", None)],
251 )
252 async def test_update_video_skips_provider_when_not_needed(title: str, provider_video_id: str | None) -> None:
253     video = saved_video(title="Same", provider_video_id=provider_video_id)
254     session = FakeSession([video])
255     provider = FakeProvider()
256
257     await service.update_video(session, provider, 7, VideoUpdateIn(title=title))
258
259     assert provider.calls == []
260     assert video.title == title
261     assert session.commits == 1
262
263
264 async def test_update_video_with_missing_catalog_item_changes_nothing() -> None:
265     video = saved_video(title="Old", provider_video_id="as1")
266     session = FakeSession([video])
267     provider = FakeProvider()
268
269     with pytest.raises(service.CatalogItemMissingError) as error:
270         await service.update_video(session, provider, 7, VideoUpdateIn(title="New", artist_id=99))
271
272     assert error.value.field == "artist_id"
273     assert provider.calls == []
274     assert video.title == "Old"
275     assert session.commits == 0
276
277
278 async def test_update_video_of_missing_video_raises() -> None:
279     with pytest.raises(service.VideoNotFoundError):
280         await service.update_video(FakeSession([]), FakeProvider(), 99, VideoUpdateIn(title="New"))
281
282
283 async def test_delete_video_removes_it_from_provider_and_database() -> None:
284     video = saved_video(provider_video_id="as1")
285     session = FakeSession([video])
286     provider = FakeProvider()
287
288     await service.delete_video(session, provider, 7)
289
290     assert provider.calls == [("delete", "as1")]
291     assert session.deleted == [video]
292     assert session.commits == 1
293
294
295 async def test_delete_video_looks_up_asset_created_from_upload() -> None:
296     video = saved_video()
297     session = FakeSession([video])
298     provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1"))
299
300     await service.delete_video(session, provider, 7)
301
302     assert provider.calls == [("get_state", "up1", None), ("delete", "as1")]
303     assert session.deleted == [video]
304
305
306 async def test_delete_video_without_asset_only_removes_database_row() -> None:
307     video = saved_video()
308     session = FakeSession([video])
309     provider = FakeProvider(ProviderVideoState(status=VideoStatus.UPLOADING))
310
311     await service.delete_video(session, provider, 7)
312
313     assert provider.calls == [("get_state", "up1", None)]
314     assert session.deleted == [video]
315
316
317 async def test_delete_video_keeps_row_when_provider_fails() -> None:
318     video = saved_video(provider_video_id="as1")
319     session = FakeSession([video])
320
321     class FailingProvider(FakeProvider):
322         async def delete(self, video_id: str) -> None:
323             raise VideoProviderError
324
325     with pytest.raises(VideoProviderError):
326         await service.delete_video(session, FailingProvider(), 7)
327
328     assert session.deleted == []
329     assert session.commits == 0
330
331
332 async def test_delete_video_from_another_provider_raises() -> None:
333     video = saved_video(provider="vimeo", provider_video_id="v1")
334     session = FakeSession([video])
335     provider = FakeProvider()
336
337     with pytest.raises(service.ProviderMismatchError):
338         await service.delete_video(session, provider, 7)
339
340     assert provider.calls == []
341     assert session.deleted == []
342
343
344 async def test_list_public_videos_filters_ready_published_and_selected_ids() -> None:
345     session = FakeSession([])
346
347     await service.list_public_videos(session, VideoFilters(artist_id=1, branding_id=4))
348
349     sql = to_sql(session.queries[0])
350     assert "videos.status = 'ready'" in sql
351     assert "videos.is_published IS true" in sql
352     assert "videos.artist_id = 1" in sql
353     assert "videos.branding_id = 4" in sql
354     assert "style_id =" not in sql
355     assert "ORDER BY videos.created_at DESC" in sql
356
357
358 @pytest.mark.parametrize("changes", [{"status": "processing"}, {"is_published": False}])
359 async def test_get_public_video_hides_unavailable_videos(changes: dict[str, object]) -> None:
360     session = FakeSession([saved_video(**{"status": "ready", "is_published": True} | changes)])
361
362     with pytest.raises(service.VideoNotFoundError):
363         await service.get_public_video(session, 7)
364
365
366 async def test_get_public_video_returns_ready_published_video() -> None:
367     video = saved_video(status="ready", is_published=True)
368
369     assert await service.get_public_video(FakeSession([video]), 7) is video
```

**Las piezas falsas (líneas 15-94)**

- **`FakeSession`** imita la sesión de la base de datos. Guarda las filas en memoria y apunta lo que se le pide: qué se añade, qué se borra, qué se refresca, qué consultas se hacen y cuántas veces se guarda (`commit`).
- **`FakeProvider`** imita la plataforma. Tiene las mismas 4 operaciones que la "forma del enchufe" (ver 8.10), apunta cada llamada en `calls` y devuelve el estado que se le indique. Gracias a esa forma común, el servicio la acepta sin saber que es falsa.

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `logging`, para comparar el nivel del mensaje (`logging.WARNING`). |
| 3-4 | Traen pytest y `Select`, el tipo de una consulta de SQLAlchemy. |
| 6-10 | Traen los modelos del catálogo y de vídeos, el servicio, las piezas comunes de la plataforma y los schemas. |
| 12 | Todos los tests del archivo son asíncronos. |
| 15-20 | `FakeResult` imita el resultado de una consulta: `all()` devuelve las filas. |
| 23-25 | `FakeSession` recibe filas de ejemplo y las guarda en un diccionario cuya clave es **(tipo, id)**, por ejemplo `(Style, 2)`. Así un artista y un estilo con el mismo id no se pisan. |
| 26-30 | Las listas y el contador donde se apunta lo que hace el servicio. |
| 32-33 | `get` busca una fila por tipo e id, como el `session.get` real. Si no está, devuelve `None`. |
| 35-37 | `scalars` apunta la consulta y devuelve **todos** los vídeos guardados. No filtra: los tests que prueban filtros revisan la consulta apuntada (ver líneas 344-355). |
| 39-49 | `add`, `delete`, `commit` y `refresh` solo apuntan. |
| 52-53 | `FakeProvider` se llama `"mux"`, como el de verdad. |
| 55-58 | Recibe el estado que devolverá `get_state` o, en su lugar, un error que lanzará. `calls` apunta cada llamada en orden. |
| 60-62 | `create_upload` apunta la llamada y devuelve una subida de ejemplo (`up1`). |
| 64-69 | `get_state` apunta la llamada y lanza el error, si lo hay, o devuelve el estado. El `assert` de la línea 68 hace que el test falle con claridad si se llama sin haberle dado un estado. |
| 71-75 | `update_title` y `delete` solo apuntan. |
| 78-79 | `to_sql` convierte una consulta de SQLAlchemy en texto SQL con los valores escritos (`literal_binds`), por ejemplo `videos.artist_id = 1`, para poder buscar trozos en él. |
| 82-83 | Un elemento de cada tipo del catálogo, con ids del 1 al 4. |
| 86-89 | Los datos de un vídeo nuevo que usan esos 4 elementos. |
| 92-94 | `saved_video` crea un vídeo "ya guardado" (id 7, de Mux, subiendo). Se le pueden cambiar campos: `saved_video(status="ready")`. `fields \| changes` junta los dos diccionarios; si una clave está en los dos, gana la de `changes`. |
| 97-113 | **Crear:** pide la subida a la plataforma con el título y el tamaño, añade el vídeo, guarda una vez, y el vídeo queda de Mux, con el id de la subida, sin id del vídeo y "subiendo". |
| 116-126 | Si falta un elemento del catálogo (aquí se quita el estilo), lanza `CatalogItemMissingError` indicando el campo (`style_id`), **no** llama a la plataforma y no añade nada. Así no se crean subidas en Mux para vídeos que no se van a guardar. |
| 129-151 | **Consultar el estado:** pregunta a la plataforma con el id de la subida (aún no hay id del vídeo), copia en el vídeo el estado, los ids, la duración y la miniatura, y guarda. |
| 154-163 | Si la plataforma no trae el id del vídeo, se **conserva** el que ya había. La línea 161 comprueba además que se pregunta con los dos ids. |
| 166-176 | Se ejecuta 2 veces. Si el vídeo ya está `ready` o `error` (estados finales), devuelve el vídeo sin preguntar a la plataforma y sin guardar. |
| 179-186 | Un vídeo de Vimeo con el backend configurado con Mux: lanza `ProviderMismatchError` y no llama a la plataforma. |
| 189-191 | Un vídeo que no existe (id 99) lanza `VideoNotFoundError`. |
| 194-209 | **Lista de administración:** de tres vídeos (uno subiendo, uno listo y uno de Vimeo), solo pregunta por el primero. Devuelve los tres, guarda una vez, refresca solo el que cambió y la consulta los ordena del más nuevo al más antiguo. |
| 212-228 | Si la plataforma falla, la lista **se devuelve igualmente**, el vídeo no cambia, no se guarda nada y se escribe un aviso. `caplog.record_tuples` es la lista de mensajes como (quién lo escribe, nivel, texto). `(cause: None)` aparece porque este error de prueba no viene de otro error. |
| 231-245 | **Editar:** el vídeo ya tiene id en la plataforma y el título cambia, así que se cambia también allí. Se aplican todos los cambios, incluido borrar la descripción (`None`), y se guarda una vez. |
| 248-261 | Se ejecuta 2 veces. No se llama a la plataforma si el título es el mismo, ni si el vídeo aún no tiene id en ella (sigue subiendo). En los dos casos se guarda igual. |
| 264-275 | Si el artista no existe, lanza el error con `artist_id`, no llama a la plataforma, **no cambia nada** del vídeo y no guarda. La comprobación se hace antes de tocar nada. |
| 278-280 | Editar un vídeo que no existe lanza `VideoNotFoundError`. |
| 283-292 | **Borrar:** borra en la plataforma con el id del vídeo, borra la fila y guarda. |
| 295-303 | Si la fila aún no tiene id del vídeo, primero pregunta a la plataforma si la subida ya lo creó (`as1`) y luego lo borra. Así no quedan vídeos huérfanos en Mux. |
| 306-314 | Si la subida todavía no creó el vídeo, no hay nada que borrar en la plataforma: solo se borra la fila. |
| 317-329 | Si la plataforma falla al borrar, **se conserva la fila**. Mejor un vídeo que se puede volver a intentar borrar que uno que sigue en Mux sin que la base de datos lo sepa. `FailingProvider` es un `FakeProvider` con `delete` cambiado para que lance el error. |
| 332-341 | Borrar un vídeo de otra plataforma lanza `ProviderMismatchError` sin tocar nada. |
| 344-355 | **Lista pública:** revisa el SQL de la consulta. Solo vídeos `ready` y publicados, con los dos filtros pedidos (artista y branding), **sin** el de estilo (no se pidió) y del más nuevo al más antiguo. |
| 358-363 | Se ejecuta 2 veces. Un vídeo que no está listo o que no está publicado no se muestra al público: lanza `VideoNotFoundError` (que el router convierte en 404). |
| 366-369 | Un vídeo listo y publicado sí se devuelve. |

> En las líneas 166-176 el estado se da como texto (`"ready"`) y el servicio lo compara con `VideoStatus.READY`. Funciona porque `VideoStatus` es un `StrEnum` (ver 8.10): sus valores son textos, y `"ready"` y `VideoStatus.READY` se consideran iguales.

#### `tests/test_videos.py` (NUEVO)

Sigue la misma idea que `test_catalog.py` (ver 7.11): el servicio se sustituye por funciones falsas y se prueba solo la capa del router.

```python
1   import logging
2   from datetime import UTC, datetime
3   from typing import NoReturn
4
5   import pytest
6   from fastapi.testclient import TestClient
7
8   from vimeo_backend.videos import service
9   from vimeo_backend.videos.models import Video
10  from vimeo_backend.videos.providers.base import VideoProviderError
11  from vimeo_backend.videos.schemas import VideoCreateIn, VideoFilters, VideoUpdateIn
12
13  NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
14  VIDEO_PAYLOAD = {
15      "title": "  Bachata combo  ",
16      "artist_id": 1,
17      "style_id": 2,
18      "class_type_id": 3,
19      "branding_id": 4,
20      "size_bytes": 5000,
21  }
22
23
24  def make_video(**changes: object) -> Video:
25      fields: dict[str, object] = {
26          "id": 7,
27          "title": "Bachata combo",
28          "description": None,
29          "artist_id": 1,
30          "style_id": 2,
31          "class_type_id": 3,
32          "branding_id": 4,
33          "provider": "mux",
34          "status": "uploading",
35          "is_published": True,
36          "playback_id": None,
37          "thumbnail_url": None,
38          "duration_seconds": None,
39          "size_bytes": 5000,
40          "created_at": NOW,
41          "updated_at": NOW,
42      }
43      return Video(**(fields | changes))
44
45
46  def raise_error(error: Exception):
47      async def fake(*args: object, **kwargs: object) -> NoReturn:
48          raise error
49
50      return fake
51
52
53  def test_create_video_returns_201_with_upload_url(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
54      received: list[VideoCreateIn] = []
55
56      async def fake_create_video(session: object, provider: object, data: VideoCreateIn) -> tuple[Video, str]:
57          received.append(data)
58          return make_video(), "https://upload.example/up1"
59
60      monkeypatch.setattr(service, "create_video", fake_create_video)
61
62      response = client.post("/admin/videos", json=VIDEO_PAYLOAD)
63
64      assert response.status_code == 201
65      body = response.json()
66      assert body["upload_url"] == "https://upload.example/up1"
67      assert body["video"]["id"] == 7
68      assert body["video"]["status"] == "uploading"
69      assert received[0].title == "Bachata combo"
70      assert received[0].is_published is True
71
72
73  @pytest.mark.parametrize(
74      "changes",
75      [{"title": "   "}, {"size_bytes": 0}, {"artist_id": "abc"}],
76  )
77  def test_create_video_rejects_invalid_payload(client: TestClient, changes: dict[str, object]) -> None:
78      response = client.post("/admin/videos", json=VIDEO_PAYLOAD | changes)
79
80      assert response.status_code == 422
81
82
83  def test_refresh_status_returns_updated_video(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
84      calls: list[int] = []
85
86      async def fake_refresh_status(session: object, provider: object, video_id: int) -> Video:
87          calls.append(video_id)
88          return make_video(status="ready", playback_id="pb1", duration_seconds=125)
89
90      monkeypatch.setattr(service, "refresh_status", fake_refresh_status)
91
92      response = client.post("/admin/videos/7/refresh-status")
93
94      assert response.status_code == 200
95      assert response.json()["status"] == "ready"
96      assert response.json()["playback_id"] == "pb1"
97      assert calls == [7]
98
99
100 @pytest.mark.parametrize(
101     ("url", "service_function", "error", "expected_status", "expected_detail"),
102     [
103         (
104             "/admin/videos",
105             "create_video",
106             service.CatalogItemMissingError("style_id"),
107             422,
108             "style_id does not exist",
109         ),
110         ("/admin/videos", "create_video", VideoProviderError(), 502, "Video platform is not available"),
111         ("/admin/videos/99/refresh-status", "refresh_status", service.VideoNotFoundError(), 404, "Video not found"),
112         (
113             "/admin/videos/7/refresh-status",
114             "refresh_status",
115             service.ProviderMismatchError(),
116             409,
117             "Video belongs to another platform",
118         ),
119         (
120             "/admin/videos/7/refresh-status",
121             "refresh_status",
122             VideoProviderError(),
123             502,
124             "Video platform is not available",
125         ),
126     ],
127 )
128 def test_service_errors_are_translated_to_http_status(
129     client: TestClient,
130     monkeypatch: pytest.MonkeyPatch,
131     url: str,
132     service_function: str,
133     error: Exception,
134     expected_status: int,
135     expected_detail: str,
136 ) -> None:
137     monkeypatch.setattr(service, service_function, raise_error(error))
138
139     response = client.post(url, json=VIDEO_PAYLOAD)
140
141     assert response.status_code == expected_status
142     assert response.json() == {"detail": expected_detail}
143
144
145 def test_list_public_videos_passes_filters(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
146     received: list[VideoFilters] = []
147
148     async def fake_list_public_videos(session: object, filters: VideoFilters) -> list[Video]:
149         received.append(filters)
150         return [make_video(status="ready", playback_id="pb1")]
151
152     monkeypatch.setattr(service, "list_public_videos", fake_list_public_videos)
153
154     response = client.get("/videos", params={"artist_id": 1, "style_id": 2})
155
156     assert response.status_code == 200
157     body = response.json()
158     assert [video["id"] for video in body] == [7]
159     assert body[0]["playback_id"] == "pb1"
160     assert "size_bytes" not in body[0]
161     assert "status" not in body[0]
162     assert received == [VideoFilters(artist_id=1, style_id=2)]
163
164
165 def test_list_public_videos_rejects_invalid_filter(client: TestClient) -> None:
166     response = client.get("/videos", params={"artist_id": "abc"})
167
168     assert response.status_code == 422
169
170
171 def test_get_public_video(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
172     async def fake_get_public_video(session: object, video_id: int) -> Video:
173         return make_video(id=video_id, status="ready", playback_id="pb1")
174
175     monkeypatch.setattr(service, "get_public_video", fake_get_public_video)
176
177     response = client.get("/videos/12")
178
179     assert response.status_code == 200
180     assert response.json()["id"] == 12
181
182
183 def test_list_admin_videos(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
184     async def fake_list_admin_videos(session: object, provider: object) -> list[Video]:
185         return [make_video(id=2), make_video(id=1)]
186
187     monkeypatch.setattr(service, "list_admin_videos", fake_list_admin_videos)
188
189     response = client.get("/admin/videos")
190
191     assert response.status_code == 200
192     assert [video["id"] for video in response.json()] == [2, 1]
193     assert response.json()[0]["status"] == "uploading"
194
195
196 def test_get_admin_video(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
197     async def fake_get_video(session: object, video_id: int) -> Video:
198         return make_video(id=video_id)
199
200     monkeypatch.setattr(service, "get_video", fake_get_video)
201
202     response = client.get("/admin/videos/7")
203
204     assert response.status_code == 200
205     assert response.json()["size_bytes"] == 5000
206
207
208 def test_update_video_sends_only_received_fields(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
209     received: list[VideoUpdateIn] = []
210
211     async def fake_update_video(session: object, provider: object, video_id: int, data: VideoUpdateIn) -> Video:
212         received.append(data)
213         return make_video(title="New title", is_published=False)
214
215     monkeypatch.setattr(service, "update_video", fake_update_video)
216
217     response = client.patch("/admin/videos/7", json={"title": " New title ", "is_published": False})
218
219     assert response.status_code == 200
220     assert response.json()["title"] == "New title"
221     assert received[0].model_dump(exclude_unset=True) == {"title": "New title", "is_published": False}
222
223
224 @pytest.mark.parametrize(
225     "payload",
226     [{"title": None}, {"title": "  "}, {"artist_id": None}, {"is_published": None}],
227 )
228 def test_update_video_rejects_invalid_payload(client: TestClient, payload: dict[str, object]) -> None:
229     response = client.patch("/admin/videos/7", json=payload)
230
231     assert response.status_code == 422
232
233
234 def test_update_video_allows_clearing_description(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
235     async def fake_update_video(session: object, provider: object, video_id: int, data: VideoUpdateIn) -> Video:
236         return make_video()
237
238     monkeypatch.setattr(service, "update_video", fake_update_video)
239
240     response = client.patch("/admin/videos/7", json={"description": None})
241
242     assert response.status_code == 200
243
244
245 def test_delete_video_returns_204(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
246     calls: list[int] = []
247
248     async def fake_delete_video(session: object, provider: object, video_id: int) -> None:
249         calls.append(video_id)
250
251     monkeypatch.setattr(service, "delete_video", fake_delete_video)
252
253     response = client.delete("/admin/videos/7")
254
255     assert response.status_code == 204
256     assert calls == [7]
257
258
259 @pytest.mark.parametrize(
260     ("method", "url", "service_function", "error", "expected_status", "expected_detail"),
261     [
262         ("GET", "/videos/99", "get_public_video", service.VideoNotFoundError(), 404, "Video not found"),
263         ("GET", "/admin/videos/99", "get_video", service.VideoNotFoundError(), 404, "Video not found"),
264         ("PATCH", "/admin/videos/99", "update_video", service.VideoNotFoundError(), 404, "Video not found"),
265         (
266             "PATCH",
267             "/admin/videos/7",
268             "update_video",
269             service.CatalogItemMissingError("artist_id"),
270             422,
271             "artist_id does not exist",
272         ),
273         (
274             "PATCH",
275             "/admin/videos/7",
276             "update_video",
277             service.ProviderMismatchError(),
278             409,
279             "Video belongs to another platform",
280         ),
281         ("PATCH", "/admin/videos/7", "update_video", VideoProviderError(), 502, "Video platform is not available"),
282         ("DELETE", "/admin/videos/99", "delete_video", service.VideoNotFoundError(), 404, "Video not found"),
283         (
284             "DELETE",
285             "/admin/videos/7",
286             "delete_video",
287             service.ProviderMismatchError(),
288             409,
289             "Video belongs to another platform",
290         ),
291         ("DELETE", "/admin/videos/7", "delete_video", VideoProviderError(), 502, "Video platform is not available"),
292     ],
293 )
294 def test_read_update_delete_errors_are_translated(
295     client: TestClient,
296     monkeypatch: pytest.MonkeyPatch,
297     method: str,
298     url: str,
299     service_function: str,
300     error: Exception,
301     expected_status: int,
302     expected_detail: str,
303 ) -> None:
304     monkeypatch.setattr(service, service_function, raise_error(error))
305
306     response = client.request(method, url, json={"title": "New"} if method == "PATCH" else None)
307
308     assert response.status_code == expected_status
309     assert response.json() == {"detail": expected_detail}
310
311
312 def test_provider_error_is_logged(
313     client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
314 ) -> None:
315     error = VideoProviderError("Mux responded 404 to PATCH /video/v1/assets/as1")
316     monkeypatch.setattr(service, "update_video", raise_error(error))
317
318     response = client.patch("/admin/videos/7", json={"title": "New"})
319
320     assert response.status_code == 502
321     assert caplog.record_tuples == [
322         (
323             "vimeo_backend.videos.router",
324             logging.WARNING,
325             "Video platform failed: Mux responded 404 to PATCH /video/v1/assets/as1 (cause: None)",
326         )
327     ]
```

| Línea | Qué hace y por qué |
|---|---|
| 1-3 | Traen `logging`, fechas con zona horaria y `NoReturn`. |
| 5-11 | Traen pytest, el navegador falso, el servicio, el modelo, el error de la plataforma y los schemas. |
| 13 | Una fecha fija para los ejemplos. |
| 14-21 | Los datos de un vídeo nuevo. El título lleva espacios a propósito, para comprobar que se limpian. |
| 24-43 | `make_video` crea un vídeo de ejemplo con **todos** los campos que devuelve la API (también las fechas). La ruta convierte el vídeo en JSON y, si faltara uno obligatorio (por ejemplo, las fechas), daría error. Se le pueden cambiar campos, igual que a `saved_video`. |
| 46-50 | Igual que `raise_error` en `test_catalog.py`, pero recibe el error **ya creado** en lugar del tipo, porque `CatalogItemMissingError` necesita saber qué campo falta (`CatalogItemMissingError("style_id")`). |
| 53-70 | **Crear:** responde 201 con el enlace de subida y el vídeo. Las líneas 69-70 comprueban que el servicio recibió el título **sin espacios** y que `is_published` vale `True` aunque no se envió. |
| 73-80 | Se ejecuta 3 veces. Título de solo espacios, tamaño 0 o un artista que no es un número: 422 sin llegar al servicio. |
| 83-97 | **Consultar el estado:** responde 200 con el vídeo actualizado, y el servicio recibió el id `7` como número. |
| 100-142 | Se ejecuta 5 veces. Cada error del servicio se convierte en su código y su mensaje: elemento del catálogo que falta → 422 `"style_id does not exist"`; plataforma caída → 502; vídeo que no existe → 404; otra plataforma → 409. La línea 139 envía siempre los datos de un vídeo nuevo; la ruta `refresh-status` simplemente los ignora. La línea 142 comprueba el JSON **completo**, para que no se cuele ningún detalle interno. |
| 145-162 | **Lista pública:** pasa los filtros al servicio y la respuesta **no incluye** datos internos como `size_bytes` o `status`. La línea 162 comprueba que el servicio recibió los filtros convertidos a números y los demás vacíos. |
| 165-168 | Un filtro que no es un número (`artist_id=abc`) da 422. |
| 171-180 | **Un vídeo público:** el id de la dirección (`12`) llega al servicio como número. |
| 183-193 | **Lista de administración:** devuelve los vídeos en el orden que da el servicio y con el estado (que la lista pública no lleva). |
| 196-205 | **Un vídeo de administración:** la respuesta sí incluye `size_bytes`. |
| 208-221 | **Editar:** el servicio recibe **solo** los campos enviados (`exclude_unset=True` quita los que no venían) y el título ya limpio. |
| 224-231 | Se ejecuta 4 veces. `null` en el título, en el artista o en `is_published`, o un título de solo espacios: 422. |
| 234-242 | En cambio, `null` en la descripción sí se acepta: sirve para borrarla (ver `NULLABLE_FIELDS` en 8.13). |
| 245-256 | **Borrar:** 204, y el servicio recibió el id `7`. |
| 259-309 | Se ejecuta 9 veces: los errores de ver, editar y borrar, con su código y su mensaje. La línea 306 solo envía datos en el `PATCH`. |
| 312-327 | Cuando la plataforma falla, además de responder 502, el router escribe en la consola un aviso con el detalle. El mensaje que se comprueba es el mismo formato que el real de 8.8. |

---

### 8.18 Cómo se entera el backend de que un vídeo está listo (opciones A, B y C)

**El problema:** después de la subida, Mux procesa el vídeo por su cuenta. Nuestra base de datos no se entera sola: el vídeo se queda en `uploading` hasta que **alguien le pregunte a Mux** (ver el paso 7 de la tabla de 8.1). Hay tres formas de hacerlo:

| Opción | Cómo funciona | Estado | A favor | En contra |
|---|---|---|---|---|
| **A** | Tras subir el archivo, la zona de administración llama cada pocos segundos a `POST /admin/videos/{video_id}/refresh-status` hasta que el estado sea `ready` o `error`. | La ruta ya existe; falta el frontend | El administrador ve el cambio enseguida. | Solo funciona mientras la página sigue abierta, y hace muchas peticiones. |
| **B** | `GET /admin/videos`, antes de responder, pregunta a Mux por los vídeos que aún no han terminado y guarda su estado. | **Hecha** | No necesita nada más: basta con abrir la lista. | Solo se actualiza cuando alguien abre la lista. Además, cada vídeo pendiente es una pregunta a Mux, así que con muchos pendientes la lista tarda más. |
| **C** | **Webhook:** es Mux quien avisa. Cuando el vídeo cambia de estado, Mux envía un mensaje a una dirección de nuestro backend, por ejemplo con el evento `video.asset.ready`. | **Hecha** (paso 6, ver 10.5) | Automático, aunque no haya nadie conectado. | Necesita que el backend tenga una dirección pública en internet (Railway). Desde `localhost`, Mux no puede llegar. |

**El plan:** A y B en el paso 5, y C en el paso 6 (hecho). Ahora A y B se quedan como plan de respaldo, por si algún aviso de Mux se pierde.

> ⚠️ La lista pública (`GET /videos`) **no** pregunta a Mux: solo muestra lo que ya pone `ready` en la base de datos. Desde el paso 6, el webhook pone `ready` en cuanto Mux termina, así que el vídeo aparece al público sin que nadie haga nada (ver 10.1).

### 8.19 Comprobar el paso 5

```powershell
uv run ruff check --fix .
uv run ruff format .
uv run ruff check .
uv run pytest
```

Lo esperado: Ruff sin errores y **92 passed** (los 14 de antes + 78 nuevos, ver 8.17).

**Prueba real con Mux.** Hace falta un vídeo corto en el ordenador. Para no gastar, se usa el modo de prueba **solo en esta terminal**, sin tocar el `.env`:

```powershell
$env:MUX_TEST_MODE="true"
uv run fastapi dev src/vimeo_backend/main.py
```

Con la API arrancada, en **otra** terminal:

| # | Prueba | Resultado esperado |
|---|---|---|
| 1 | `curl.exe http://127.0.0.1:8000/catalog` | Las 4 listas. Apunta un id existente de cada una para la prueba 2. |
| 2 | Crear el vídeo (comando 2, abajo) | 201 con el vídeo en `uploading` y un `upload_url`. Apunta el `id` del vídeo. |
| 3 | Subir el archivo a ese enlace (comando 3) | Termina sin mensajes de error. En el panel de Mux aparece el vídeo en la lista de *assets*. |
| 4 | `curl.exe http://127.0.0.1:8000/admin/videos` (opción B) | Primero `processing`; al cabo de unos segundos, `ready`, con `playback_id`, `duration_seconds` y `thumbnail_url`. |
| 5 | `curl.exe -X POST http://127.0.0.1:8000/admin/videos/ID/refresh-status` (opción A) | 200 con el vídeo y su estado. Cambia `ID` por el número de la prueba 2. |
| 6 | `curl.exe http://127.0.0.1:8000/videos` | El vídeo aparece, **sin** `status` ni `size_bytes`. |
| 7 | Cambiar el título (comando 7) | 200 con el título nuevo. En el panel de Mux, el vídeo también cambia de título. |
| 8 | `curl.exe -i -X DELETE http://127.0.0.1:8000/admin/videos/ID` | `204 No Content`. El vídeo desaparece de las listas y del panel de Mux. |
| 9 | Repetir la prueba 8 | 404 `{"detail":"Video not found"}`. |

Los comandos largos (cambia los ids, la ruta del archivo y el enlace):

```powershell
# 2. Crear el vídeo
curl.exe -X POST http://127.0.0.1:8000/admin/videos -H "Content-Type: application/json" -d '{\"title\": \"Prueba paso 5\", \"artist_id\": 2, \"style_id\": 2, \"class_type_id\": 2, \"branding_id\": 2, \"size_bytes\": 1000}'

# 3. Subir el archivo
curl.exe -X PUT -T "C:\ruta\a\tu-video.mp4" "PEGA_AQUI_EL_UPLOAD_URL"

# 7. Cambiar el título
curl.exe -X PATCH http://127.0.0.1:8000/admin/videos/ID -H "Content-Type: application/json" -d '{\"title\": \"Titulo cambiado\"}'
```

- Se escribe `curl.exe` y no `curl` porque, en Windows PowerShell, `curl` es otro comando con el mismo nombre que funciona distinto.
- Las `\"` dentro del JSON hacen falta en Windows PowerShell 5.1: sin ellas, las comillas no llegan a `curl.exe`.
- El enlace de subida va **entre comillas** porque lleva caracteres como `&`, que PowerShell interpretaría.
- `size_bytes` es el tamaño que dice el administrador. De momento solo se guarda en la base de datos: no se envía a Mux ni se compara con el archivo real.

> Los vídeos de prueba de Mux llevan el **logo de Mux**, duran como máximo **10 segundos** y Mux los **borra a las 24 horas**. Si se borran así, la fila sigue en la base de datos como `ready`. Se puede borrar con `DELETE` sin problema: el 404 de Mux se acepta (ver 8.17).

**Prueba del error de la plataforma (502 y mensaje en la consola).** Para la API (`Ctrl+C`) y, en esa misma terminal:

```powershell
$env:MUX_TOKEN_SECRET="wrong"
uv run fastapi dev src/vimeo_backend/main.py
```

Repite el comando 2. Lo esperado:

- La respuesta es `{"detail":"Video platform is not available"}`, con código 502.
- En la consola de la API aparece una línea como esta:

```
2026-12-16 13:51:02,478 WARNING vimeo_backend.videos.router: Video platform failed: Mux responded 401 to POST /video/v1/uploads (cause: None)
```

`401` significa que Mux no aceptó las claves. Al terminar, para la API y quita las dos variables de la terminal:

```powershell
Remove-Item Env:MUX_TOKEN_SECRET
Remove-Item Env:MUX_TEST_MODE
```

### 8.20 Qué queda pendiente de los vídeos

| Tema | Qué falta | Cuándo |
|---|---|---|
| ~~Proteger las rutas~~ | Hecho en el paso 4: solo el administrador puede usar las rutas `/admin/...` (ver 9.12). | Hecho |
| ~~Aviso automático de Mux~~ | Hecho en el paso 6: `POST /webhooks/mux` con firma comprobada (ver 10.5). | Hecho |
| Producción | Las claves de Mux ya están en Railway (paso 6, ver 10.2.3). Falta `VIDEO_UPLOAD_CORS_ORIGIN` con la dirección del frontend, y un entorno de Mux propio con `MUX_TEST_MODE=false` (ver 10.20). | Parcial |
| Subir desde el navegador | La zona de administración tendrá que subir el archivo al `upload_url`. Para archivos grandes, Mux admite la subida por trozos, que se puede reanudar si se corta. | Frontend |
| Vimeo | Crear `providers/vimeo.py` con las 4 operaciones, admitir `vimeo` en `video_provider` (ver 8.7) y elegirlo en la fábrica (ver 8.12). La base de datos ya admite `vimeo` (ver 8.3). | Después del frontend |
| Enlazar con Mux | Guardar en Mux nuestro id del vídeo en `meta.external_id` (hasta 128 caracteres), para encontrarlo fácilmente desde su panel. Hoy la subida se pide **antes** de guardar la fila, así que el id aún no existe: habría que añadirlo después. | Opcional |
| Calidad máxima | Mux procesa los vídeos como mucho a 1080p (`max_resolution_tier`). Admite `1440p` y `2160p` (4K), con un precio distinto. | Opcional |

> Mux avisa de que los datos de `meta` pueden verse desde el reproductor. Ahí no se deben poner datos personales.

---

## 9. Paso 4 — Login del administrador (Supabase Auth)

Objetivo: que **solo el administrador** pueda usar las rutas `/admin/...`. El público sigue viendo `/catalog` y `/videos` sin iniciar sesión.

### 9.1 Qué se ha construido

- El **login lo hace Supabase Auth**, el servicio de usuarios que ya viene con nuestro proyecto de Supabase. Nuestro backend **no tiene ruta de login** y no ve nunca la contraseña.
- El backend solo **comprueba el "pase"** (el token) que da Supabase: que sea auténtico, que no haya caducado, que sea del administrador y, si así está configurado, que haya entrado con **verificación en dos pasos** (el código de 6 cifras del móvil).
- Una ruta nueva, `GET /admin/me`, que dice quién es el administrador del token. Sirve para comprobar que un login funciona.
- **Todas** las rutas `/admin/...` (catálogo y vídeos) quedan protegidas.
- En el panel de Supabase: el usuario administrador, el **registro cerrado** (nadie puede crearse una cuenta desde fuera) y la verificación en dos pasos dada de alta.

#### La taquilla y el portero

Una forma fácil de entenderlo:

- **Supabase Auth es la taquilla.** Comprueba el email y la contraseña (y el código del móvil) y entrega una **entrada**: el token.
- **Nuestro backend es el portero.** No vende entradas: solo mira que la entrada tenga el sello auténtico de Supabase, que sea para este evento, que no esté caducada y que lleve el nombre del administrador.

| # | Quién | Qué pasa |
|---|---|---|
| 1 | Zona de administración → Supabase | Envía el email y la contraseña **directamente a Supabase**, no a nuestro backend. |
| 2 | Supabase | Si son correctos, devuelve un token (`access_token`) que dura 1 hora. Si el administrador tiene la verificación en dos pasos, hay que enviar además el código del móvil para conseguir un token "reforzado" (`aal2`). |
| 3 | Zona de administración → backend | Llama a `/admin/...` con la cabecera `Authorization: Bearer <token>`. |
| 4 | Backend | Comprueba el token con la **clave pública** de Supabase (ver 9.8). No necesita ningún secreto. |
| 5 | Backend | Si todo está bien, ejecuta la ruta. Si no, responde 401, 403 o 503 (tabla de abajo). |

| Situación | Respuesta |
|---|---|
| Token válido del administrador | La ruta funciona con normalidad (200, 201, 204…) |
| Sin token, o token mal formado, caducado, de otro proyecto o firmado con otra clave o con otro método | **401** y la cabecera `WWW-Authenticate: Bearer` |
| Token válido, pero de otro usuario | **403** `"Admin access required"` |
| `ADMIN_REQUIRE_MFA=true` y el administrador entró solo con contraseña | **403** `"Two-step verification required"` |
| El backend no puede descargar las claves públicas de Supabase | **503** y un aviso en la consola |

> **Token / JWT:** el token de Supabase es un **JWT**, un texto largo en tres partes separadas por puntos. La del medio lleva los datos (*claims*): quién es (`sub`), quién lo emitió (`iss`), para quién es (`aud`), cuándo caduca (`exp`) y cómo entró (`aal`). La última es la **firma**: si alguien cambia un solo dato, la firma deja de cuadrar.

### 9.2 Por qué Supabase Auth y no un login propio

Al principio (ver sección 3) el plan era un login propio, con la contraseña del administrador en la configuración. Antes de hacerlo se compararon las dos opciones:

| | Login propio | Supabase Auth |
|---|---|---|
| Dónde está la contraseña | En el `.env` y en Railway | Solo en Supabase, cifrada. El backend no la ve nunca. |
| Protección contra quien prueba contraseñas sin parar | Ninguna; habría que programarla | Incluida |
| Verificación en dos pasos (código del móvil) | No | Sí, gratis, con cualquier app de códigos |
| Duración de la sesión | Hay que volver a entrar cuando caduca | El token dura 1 hora, pero la librería del frontend (`supabase-js`) lo renueva sola |
| Contraseña olvidada | Cambiarla en el `.env` y en Railway | Supabase envía un email |
| Código en el backend | Ruta de login, crear y comprobar tokens | Solo comprobar tokens |
| Librerías nuevas | Ninguna | `pyjwt[crypto]` (ver 9.13) |

**Se eligió Supabase Auth** porque es más seguro: el administrador puede subir y borrar los vídeos del cliente, y así no hay contraseñas en el `.env`, hay protección contra ataques y existe la verificación en dos pasos. Además, ya usamos Supabase para la base de datos, así que no se añade ningún servicio nuevo.

**Se acepta solo ES256.** Supabase firma los tokens con una **clave asimétrica** (ES256, "ECC P-256"): Supabase firma con una clave privada que solo tiene él, y cualquiera puede comprobar la firma con la **clave pública**, que Supabase publica en internet. Es el método que recomienda Supabase. El método antiguo (HS256) usa un mismo secreto para firmar y comprobar, y obligaría a guardar ese secreto en el backend.

### 9.3 Configurar Supabase (en el panel)

> Todo esto se hace en el panel web de Supabase, no con archivos del repositorio. Hay que repetirlo en cada proyecto nuevo de Supabase.

#### 9.3.1 Crear el usuario administrador

1. **Authentication → Users → Add user → Create new user.**
2. **Email:** el del administrador.
3. **Contraseña:** larga y única (16 caracteres o más), guardada en un gestor de contraseñas. Solo la tiene Supabase: **no** va en el `.env` ni en Railway.
4. Marcar la casilla de **confirmar el usuario automáticamente** ("Auto Confirm User"). Según la documentación de Supabase, en los proyectos alojados el email tiene que estar confirmado para poder iniciar sesión.
5. En la lista de *Users*, copiar el **ID** del usuario (un UUID con forma `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`) en `ADMIN_USER_ID` del `.env` (ver 9.4).

> ⚠️ **No crear usuarios con SQL** insertando filas en `auth.users`. Esa tabla la gestiona Supabase y cada usuario necesita más cosas que una fila (la contraseña cifrada, su "identidad"…). Siempre con **Add user**.

#### 9.3.2 Las claves de firma (solo mirar)

En **Project Settings → JWT Keys** (enlace directo: `https://supabase.com/dashboard/project/_/settings/jwt`) se comprobó, **sin tocar nada**, que el proyecto ya firma con ES256:

| Lo que se ve | Qué significa |
|---|---|
| **Current: ECC (P-256)** | La clave con la que Supabase firma los tokens nuevos. Es la que comprueba el backend. |
| **Previous: HS256 (Shared Secret)** | La clave antigua. Ya no firma tokens nuevos. El backend rechaza los tokens HS256. |
| **Legacy JWT secret (still used)** | La siguen usando las claves de API antiguas `anon` y `service_role`. **No revocarla** ni pulsar "Reveal": el backend no la usa, pero revocarla podría romper esas claves. |

Los identificadores de las claves (el `kid`) no son secretos: van dentro de cada token para saber qué clave lo firmó.

#### 9.3.3 Cerrar el registro

Sin esto, cualquiera que conozca la dirección del proyecto y la clave publishable (que es pública, ver 9.15) podría **crearse una cuenta**. El backend le respondería 403 en las rutas de administración, pero no tiene sentido dejar entrar a desconocidos en la taquilla.

1. **Authentication → Sign In / Providers.**
2. Desactivar **"Allow new users to sign up"**.
3. Guardar.

**Qué deja de funcionar y qué no** (comprobado en el código del servidor de Supabase Auth):

| Cómo se crea o se usa una cuenta | Con el registro cerrado |
|---|---|
| Alguien desde fuera, con `/auth/v1/signup` | ❌ Error 422 `signup_disabled`: "Signups not allowed for this instance" |
| El administrador del proyecto, en el panel con **Add user** | ✅ Sigue funcionando |
| Iniciar sesión con un usuario que ya existe | ✅ Sigue funcionando |

**Quién crea las cuentas:** solo hace falta la del administrador, y la crea quien gestiona el proyecto desde el panel. El público no necesita cuenta. Si algún día la necesitara (por ejemplo, para vídeos de pago), sería una decisión nueva que habría que diseñar.

#### 9.3.4 Verificación en dos pasos (MFA)

**MFA** (*multi-factor authentication*) significa pedir algo más que la contraseña. Aquí es **TOTP**: un código de 6 cifras que cambia cada 30 segundos y que genera una app del móvil (Google Authenticator, Microsoft Authenticator, la de 1Password o Bitwarden…).

- En **Authentication → MFA**, TOTP está **Enabled** (activado por defecto) y admite hasta 10 factores por usuario.
- **Supabase solo permite el MFA, no lo exige.** Un usuario sin MFA dado de alta recibe un token `aal1` y nadie le pide nada más. **Quien lo exige es nuestro backend**, con `ADMIN_REQUIRE_MFA=true` (ver 9.4).
- Cada usuario lo da de alta una vez (ver 9.16, prueba 3). Mientras no haya frontend, se hace con PowerShell. Cuando exista, la zona de administración mostrará el código QR o pedirá el código.
- El panel de **Users** no muestra quién tiene MFA. Para verlo, en el **SQL Editor** (es solo una consulta de lectura):

```sql
select u.email, f.friendly_name, f.factor_type, f.status, f.created_at
from auth.mfa_factors f
join auth.users u on u.id = f.user_id
order by u.email;
```

| Columna | Qué significa |
|---|---|
| `email` | De qué usuario es. |
| `friendly_name` | El nombre que se le puso al darlo de alta (por ejemplo, "Admin phone"). |
| `factor_type` | `totp` para los códigos del móvil. |
| `status` | `verified` si ya está activo; `unverified` si se empezó a dar de alta y no se terminó. |

> No usar `select *` en esa tabla: tiene una columna `secret` con el secreto de cada app de códigos.

### 9.4 Las variables nuevas de `.env.example`

```env
# Supabase project URL, without a trailing slash (used to verify admin logins)
SUPABASE_URL=https://<project-id>.supabase.co
# Supabase Auth user ID (UUID) of the only administrator (Authentication → Users)
ADMIN_USER_ID=
# true (default) = admin routes also require two-step verification (Supabase MFA); false only for local tests
ADMIN_REQUIRE_MFA=true
```

| Variable | Qué significa |
|---|---|
| `SUPABASE_URL` | La dirección del proyecto de Supabase. El `<project-id>` es el mismo que aparece en `DATABASE_URL` después de `postgres.`. Tiene que empezar por `https://` y **no** llevar nada detrás (ni barra final ni `/auth/v1`); si no, la API no arranca. Es obligatoria. |
| `ADMIN_USER_ID` | El ID (UUID) del administrador, copiado del panel (ver 9.3.1). Si se pega otra cosa, como un email, la API no arranca. Es obligatoria. |
| `ADMIN_REQUIRE_MFA` | Si se exige la verificación en dos pasos. Si no se pone, vale `true`. Poner `false` **solo en local**, por comodidad, mientras no haya pantalla de MFA en el frontend. En producción, siempre `true`. |

> Ninguna de las tres es un secreto: el backend ya no guarda ningún secreto del login. Aun así, el `.env` nunca se sube a git.

### 9.5 Archivos nuevos y modificados

```
src/vimeo_backend/
├─ auth/                   # NUEVO: el "portero"
│  ├─ schemas.py           #   la ficha del administrador (capa 2)
│  ├─ service.py           #   la comprobación del token (capa 4)
│  ├─ dependencies.py      #   lo que usan las rutas para pedir "solo el administrador"
│  └─ router.py            #   GET /admin/me (capa 1)
├─ core/
│  └─ config.py            # CAMBIA: SUPABASE_URL, ADMIN_USER_ID, ADMIN_REQUIRE_MFA
├─ catalog/
│  └─ router.py            # CAMBIA: rutas de administración protegidas
├─ videos/
│  └─ router.py            # CAMBIA: rutas de administración protegidas
└─ main.py                 # CAMBIA: cliente de claves y ruta /admin/me
tests/
├─ conftest.py             # CAMBIA: make_settings y un administrador falso
├─ test_auth.py            # NUEVO
├─ test_config.py          # CAMBIA: tests de las variables nuevas
└─ test_video_provider_factory.py  # CAMBIA: usa make_settings
.env.example               # CAMBIA: variables de Supabase Auth
pyproject.toml / uv.lock   # CAMBIAN: pyjwt[crypto] y sin pwdlib
```

> `auth/` tampoco tiene `__init__.py`, igual que `catalog/` y `videos/` (ver la nota de 7.2).

No hay `auth/models.py` (capa 3): los usuarios los guarda Supabase en su propia tabla, `auth.users`. Nuestro backend no la lee.

---

### 9.6 `src/vimeo_backend/core/config.py` — la configuración (CAMBIA)

```python
1  from functools import lru_cache
2  from typing import Literal
3  from uuid import UUID
4
5  from pydantic import Field
6  from pydantic_settings import BaseSettings, SettingsConfigDict
7
8
9  class Settings(BaseSettings):
10     model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
11
12     database_url: str
13     log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
14     video_provider: Literal["mux"] = "mux"
15     video_upload_cors_origin: str = "*"
16     mux_token_id: str | None = None
17     mux_token_secret: str | None = None
18     mux_test_mode: bool = False
19     supabase_url: str = Field(pattern=r"^https://[^/\s]+$")
20     admin_user_id: UUID
21     admin_require_mfa: bool = True
22
23     @property
24     def async_database_url(self) -> str:
25         """Return DATABASE_URL using the asyncpg driver required by SQLAlchemy."""
26         for prefix in ("postgresql://", "postgres://"):
27             if self.database_url.startswith(prefix):
28                 return "postgresql+asyncpg://" + self.database_url.removeprefix(prefix)
29         return self.database_url
30
31     @property
32     def supabase_auth_url(self) -> str:
33         """Return the Supabase Auth base URL, which is also the `iss` claim of its access tokens."""
34         return f"{self.supabase_url}/auth/v1"
35
36     @property
37     def supabase_jwks_url(self) -> str:
38         """Return the URL of the public keys that verify Supabase Auth access tokens."""
39         return f"{self.supabase_auth_url}/.well-known/jwks.json"
40
41
42 @lru_cache
43 def get_settings() -> Settings:
44     return Settings()
```

Solo se explican las líneas nuevas. El resto está en 5.6 y 8.7.

| Línea | Qué hace y por qué |
|---|---|
| 3 | Trae `UUID`, el tipo de los identificadores de usuario de Supabase. |
| 5 | Trae `Field`, para ponerle una regla a un dato. |
| 10 | **Nuevo `hide_input_in_errors=True`.** Si un valor no es válido al arrancar, el mensaje de error dice **qué** variable falla, pero **no muestra su valor**. Sin esto, en la consola (y en los logs de Railway) podrían aparecer la `DATABASE_URL` con su contraseña o las claves de Mux. |
| 19 | `SUPABASE_URL`: obligatoria. `pattern` es una regla: empezar por `https://` y no tener ninguna `/` ni espacios después del dominio. Así, si alguien pega `https://xxx.supabase.co/` o `.../auth/v1`, la API no arranca y se ve enseguida, en vez de fallar más tarde en cada login. |
| 20 | `ADMIN_USER_ID`: obligatoria y tiene que ser un UUID válido. Pydantic convierte el texto del `.env` en un `UUID`. |
| 21 | `ADMIN_REQUIRE_MFA`: sí/no. Por defecto `True`: si alguien olvida ponerla, se queda la opción **más segura**. |
| 31-34 | `supabase_auth_url` monta `https://xxx.supabase.co/auth/v1`. Según la documentación de Supabase, ese mismo texto va dentro de cada token, en `iss` (quién lo emitió). El backend lo usa para rechazar tokens de **otros** proyectos de Supabase. |
| 36-39 | `supabase_jwks_url` monta la dirección donde Supabase publica sus **claves públicas**: `https://xxx.supabase.co/auth/v1/.well-known/jwks.json`. **JWKS** (*JSON Web Key Set*) es el nombre estándar de esa lista de claves. |

---

### 9.7 `src/vimeo_backend/auth/schemas.py` — la ficha del administrador (NUEVO)

```python
1 from uuid import UUID
2
3 from pydantic import BaseModel
4
5
6 class AdminOut(BaseModel):
7     user_id: UUID
8     aal: str
```

| Línea | Qué hace y por qué |
|---|---|
| 6 | `AdminOut` es lo que devuelve la comprobación del token. El nombre `...Out` sigue la convención de `VideoOut`. |
| 7 | `user_id`: el ID del administrador en Supabase. |
| 8 | `aal` (*Authenticator Assurance Level*, "nivel de seguridad del login"): `aal1` si entró solo con contraseña, `aal2` si además usó el código del móvil. |

---

### 9.8 `src/vimeo_backend/auth/service.py` — la comprobación del token (NUEVO)

Es la capa 4: la lógica. No sabe nada de HTTP; solo dice si el token es bueno y, si no, **qué** le pasa.

```python
1  import jwt
2  from jwt import PyJWKClient
3  from jwt.exceptions import InvalidTokenError, PyJWKClientConnectionError, PyJWKClientError, PyJWKSetError
4
5  from vimeo_backend.auth.schemas import AdminOut
6  from vimeo_backend.core.config import Settings
7
8  SUPABASE_AUDIENCE = "authenticated"
9  ALLOWED_ALGORITHMS = ["ES256"]
10 REQUIRED_CLAIMS = ["exp", "iss", "aud", "sub"]
11
12
13 class AuthError(Exception):
14     """Base error for admin authentication problems."""
15
16
17 class InvalidAccessTokenError(AuthError):
18     """The token is missing, malformed, expired or not signed by our Supabase project."""
19
20
21 class NotAdminError(AuthError):
22     """The token is valid, but it does not belong to the administrator."""
23
24
25 class MfaRequiredError(NotAdminError):
26     """The administrator logged in without the required two-step verification."""
27
28
29 class AuthUnavailableError(AuthError):
30     """The Supabase public keys could not be loaded."""
31
32
33 def verify_admin_token(token: str, jwks_client: PyJWKClient, settings: Settings) -> AdminOut:
34     """Check a Supabase Auth access token and return the administrator it belongs to."""
35     try:
36         signing_key = jwks_client.get_signing_key_from_jwt(token)
37         claims = jwt.decode(
38             token,
39             signing_key.key,
40             algorithms=ALLOWED_ALGORITHMS,
41             audience=SUPABASE_AUDIENCE,
42             issuer=settings.supabase_auth_url,
43             options={"require": REQUIRED_CLAIMS},
44         )
45     except (PyJWKClientConnectionError, PyJWKSetError) as error:
46         raise AuthUnavailableError("Could not load the Supabase Auth public keys") from error
47     except (PyJWKClientError, InvalidTokenError) as error:
48         raise InvalidAccessTokenError("Invalid or expired access token") from error
49
50     if claims["sub"] != str(settings.admin_user_id):
51         raise NotAdminError("Admin access required")
52     aal = claims.get("aal", "aal1")
53     if settings.admin_require_mfa and aal != "aal2":
54         raise MfaRequiredError("Two-step verification required")
55     return AdminOut(user_id=claims["sub"], aal=aal)
```

| Línea | Qué hace y por qué |
|---|---|
| 1-3 | Traen PyJWT (`jwt`), su cliente de claves públicas (`PyJWKClient`) y los errores que puede lanzar. |
| 8 | `SUPABASE_AUDIENCE`: el valor de `aud` ("para quién es el token") que Supabase pone en los tokens de los usuarios que han iniciado sesión. |
| 9 | `ALLOWED_ALGORITHMS`: **solo ES256**. Así se rechazan los tokens firmados con el método antiguo HS256 o con `alg: none` (un truco conocido para colar tokens sin firma). Fijar la lista de métodos aceptados es lo que recomiendan las normas de JWT. |
| 10 | `REQUIRED_CLAIMS`: el token **tiene que** traer caducidad, emisor, audiencia y usuario. Sin esta opción, PyJWT aceptaría un token **sin** `exp` como si no caducara nunca. |
| 13-30 | Los 5 errores con nombre, igual que `VideoProviderError` en los vídeos. `AuthError` es el padre de todos. |
| 25 | `MfaRequiredError` hereda de `NotAdminError` porque los dos casos acaban en 403: la persona está identificada, pero no tiene permiso. |
| 36 | `get_signing_key_from_jwt` lee el `kid` (el identificador de la clave) de la cabecera del token y busca la clave pública con ese `kid` en la lista de Supabase. |
| 37-44 | `jwt.decode` comprueba **todo a la vez**: la firma, el método (39-40), que `aud` sea `authenticated` (41), que `iss` sea **nuestro** proyecto (42), que no haya caducado y que estén los datos obligatorios (43). Si todo va bien, devuelve los datos del token (`claims`). |
| 45-46 | Si no se pudieron **descargar** las claves (sin internet, o Supabase caído o pausado), la culpa no es del usuario: se lanza `AuthUnavailableError`. **Tiene que ir antes** que el siguiente `except`, porque `PyJWKClientConnectionError` es un caso particular de `PyJWKClientError`. `from error` guarda la causa original para el log. |
| 47-48 | Cualquier otro problema con el token (mal formado, caducado, firma falsa, `kid` desconocido…) es `InvalidAccessTokenError`. El mensaje es **siempre el mismo**, para no darle pistas a un atacante. |
| 50-51 | El token es auténtico, pero ¿es del administrador? `sub` es el ID del usuario. Supabase lo escribe en minúsculas y con guiones, igual que `str(UUID)`. |
| 52 | Si el token no trae `aal`, se trata como `aal1` (lo menos seguro). |
| 53-54 | Solo cuando `ADMIN_REQUIRE_MFA` está activado, se exige `aal2`. |
| 55 | Todo bien: devuelve la ficha del administrador. |

**Las claves públicas no se descargan en cada petición.** `PyJWKClient` las guarda en memoria 5 minutos (su valor por defecto). Si Supabase cambia de clave, la nueva lleva otro `kid`; al no encontrarlo, PyJWT vuelve a descargar la lista. Lo hace como mucho una vez cada 30 segundos, para que nadie pueda obligarle a descargar sin parar enviando tokens con `kid` inventados.

---

### 9.9 `src/vimeo_backend/auth/dependencies.py` — "solo el administrador" (NUEVO)

Es lo que usan las rutas. Traduce los errores del servicio a respuestas HTTP, como hace el router de vídeos con los errores de la plataforma.

```python
1  import logging
2  from typing import Annotated
3
4  from fastapi import Depends, HTTPException, Request, status
5  from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
6  from jwt import PyJWKClient
7
8  from vimeo_backend.auth import service
9  from vimeo_backend.auth.schemas import AdminOut
10 from vimeo_backend.core.config import Settings, get_settings
11
12 logger = logging.getLogger(__name__)
13
14 JWKS_TIMEOUT_SECONDS = 5
15
16 bearer_scheme = HTTPBearer()
17
18
19 def create_jwks_client(settings: Settings) -> PyJWKClient:
20     """Create the client that downloads (and caches) the Supabase Auth public keys."""
21     return PyJWKClient(settings.supabase_jwks_url, timeout=JWKS_TIMEOUT_SECONDS)
22
23
24 def get_jwks_client(request: Request) -> PyJWKClient:
25     return request.app.state.jwks_client
26
27
28 def require_admin(
29     credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
30     jwks_client: Annotated[PyJWKClient, Depends(get_jwks_client)],
31     settings: Annotated[Settings, Depends(get_settings)],
32 ) -> AdminOut:
33     """Let the request through only with a valid access token of the administrator."""
34     try:
35         return service.verify_admin_token(credentials.credentials, jwks_client, settings)
36     except service.InvalidAccessTokenError as error:
37         raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(error), headers={"WWW-Authenticate": "Bearer"}) from None
38     except service.NotAdminError as error:
39         raise HTTPException(status.HTTP_403_FORBIDDEN, str(error)) from None
40     except service.AuthUnavailableError as error:
41         logger.warning("Supabase Auth failed: %s (cause: %r)", error, error.__cause__)
42         raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from None
43
44
45 AdminDep = Annotated[AdminOut, Depends(require_admin)]
```

| Línea | Qué hace y por qué |
|---|---|
| 12 | El "registrador" de mensajes de este archivo (ver 8.8). |
| 14 | `JWKS_TIMEOUT_SECONDS = 5`: si Supabase no responde al pedir las claves, se deja de esperar a los 5 segundos. El valor por defecto de PyJWT es 30, demasiado tiempo con una petición colgada. |
| 16 | `HTTPBearer()` es la herramienta de FastAPI que lee la cabecera `Authorization: Bearer <token>`. Si falta, responde ella sola **401 "Not authenticated"** con `WWW-Authenticate: Bearer`. Además, hace que aparezca el botón **Authorize** y los candados en `/docs`. |
| 19-21 | `create_jwks_client` crea el cliente de claves públicas con la dirección de 9.6. **No se conecta todavía**: la primera descarga ocurre con el primer token que haya que comprobar. Se llama una vez, al arrancar (ver 9.11). |
| 24-25 | `get_jwks_client` entrega a cada petición el cliente creado al arrancar. Es el mismo truco que `get_video_provider` (8.12), y en los tests se sustituye por uno falso. |
| 28-32 | `require_admin` pide tres cosas a FastAPI: el token (de `HTTPBearer`), el cliente de claves y la configuración. |
| 28 | Es `def` y no `async def` **a propósito**: la descarga de claves de PyJWT es "bloqueante" (el programa se queda esperando). FastAPI ejecuta las funciones `def` en un hilo aparte, así que esa espera no frena las demás peticiones. |
| 35 | Llama al servicio. `credentials.credentials` es el token sin la palabra `Bearer`. |
| 36-37 | Token no válido → **401** con `WWW-Authenticate: Bearer`, la cabecera que pide el estándar HTTP para decir "aquí hace falta un token". `from None` evita que el error interno se mezcle con la respuesta. |
| 38-39 | No es el administrador, o le falta la verificación en dos pasos → **403**. Como `MfaRequiredError` es un `NotAdminError`, este `except` cubre los dos casos. |
| 40-42 | Supabase no disponible → se escribe en la consola el aviso **con la causa** (`%r`) y se responde **503** con un mensaje corto. |
| 45 | `AdminDep` es el atajo para pedir el administrador en una ruta, igual que `SessionDep`. |

---

### 9.10 `src/vimeo_backend/auth/router.py` — `GET /admin/me` (NUEVO)

```python
1  from fastapi import APIRouter
2
3  from vimeo_backend.auth.dependencies import AdminDep
4  from vimeo_backend.auth.schemas import AdminOut
5
6  router = APIRouter(prefix="/admin", tags=["Admin Auth"])
7
8
9  @router.get("/me")
10 def read_current_admin(admin: AdminDep) -> AdminOut:
11     """Return the administrator of the access token (useful to check that a login works)."""
12     return admin
```

| Línea | Qué hace y por qué |
|---|---|
| 6 | Va bajo `/admin`, así la regla es fácil de recordar: **todo lo que empieza por `/admin` necesita ser el administrador**. |
| 9-12 | Devuelve la ficha del administrador del token, por ejemplo `{"user_id": "…", "aal": "aal2"}`. Sirve para comprobar un login y, más adelante, para que el frontend sepa si la sesión sigue siendo válida. |
| 10 | Pedir `admin: AdminDep` es lo que protege esta ruta. |

---

### 9.11 Cambios en `src/vimeo_backend/main.py`

```python
1  from collections.abc import AsyncGenerator
2  from contextlib import asynccontextmanager
3
4  from fastapi import FastAPI
5  from sqlalchemy import text
6  from sqlalchemy.ext.asyncio import async_sessionmaker
7
8  from vimeo_backend.auth.dependencies import create_jwks_client
9  from vimeo_backend.auth.router import router as auth_router
10 from vimeo_backend.catalog.router import admin_router as catalog_admin_router
11 from vimeo_backend.catalog.router import public_router as catalog_public_router
12 from vimeo_backend.core.config import get_settings
13 from vimeo_backend.core.logging_config import configure_logging
14 from vimeo_backend.db.session import SessionDep, create_engine
15 from vimeo_backend.videos.providers.factory import open_video_provider
16 from vimeo_backend.videos.router import admin_router as videos_admin_router
17 from vimeo_backend.videos.router import public_router as videos_public_router
18
19
20 @asynccontextmanager
21 async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
22     settings = get_settings()
23     configure_logging(settings.log_level)
24     engine = create_engine(settings)
25     app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
26     app.state.jwks_client = create_jwks_client(settings)
27     async with open_video_provider(settings) as video_provider:
28         app.state.video_provider = video_provider
29         yield
30     await engine.dispose()
31
32
33 app = FastAPI(title="Vimeo Backend", lifespan=lifespan)
34
35 app.include_router(auth_router)
36 app.include_router(catalog_public_router)
37 app.include_router(catalog_admin_router)
38 app.include_router(videos_public_router)
39 app.include_router(videos_admin_router)
40
41
42 @app.get("/health")
43 async def health() -> dict[str, str]:
44     return {"status": "ok"}
45
46
47 @app.get("/health/db")
48 async def health_db(session: SessionDep) -> dict[str, str]:
49     await session.execute(text("select 1"))
50     return {"status": "ok"}
```

Solo se explican las líneas que cambian respecto a 8.16.

| Línea | Qué hace y por qué |
|---|---|
| 8 | Trae `create_jwks_client` (9.9). |
| 9 | Trae el router de `/admin/me` con el nombre `auth_router`. |
| 26 | Crea el cliente de claves públicas **una sola vez**, al arrancar, y lo guarda en `app.state`, como la fábrica de sesiones y la plataforma de vídeo. Así se aprovecha la memoria de 5 minutos de las claves. |
| 35 | Registra `GET /admin/me`. |

---

### 9.12 Proteger las rutas de administración

En `catalog/router.py` y `videos/router.py` cambian las mismas tres cosas:

```python
from fastapi import APIRouter, Depends, HTTPException, status

from vimeo_backend.auth.dependencies import require_admin

admin_router = APIRouter(prefix="/admin/catalog", tags=["Admin Catalog"], dependencies=[Depends(require_admin)])
```

```python
from fastapi import APIRouter, Depends, HTTPException, Query, status

from vimeo_backend.auth.dependencies import require_admin

admin_router = APIRouter(prefix="/admin/videos", tags=["Admin Videos"], dependencies=[Depends(require_admin)])
```

| Parte | Qué hace y por qué |
|---|---|
| `Depends` | Se añade al import de FastAPI. |
| `require_admin` | El "portero" de 9.9. |
| `dependencies=[Depends(require_admin)]` | Le dice a FastAPI: "antes de **cualquier** ruta de este grupo, ejecuta `require_admin`". Si falla, la petición se corta ahí con 401 o 403 y la función de la ruta ni se ejecuta. |

**Por qué en el grupo y no ruta a ruta:** es como poner la cerradura en la puerta de la sala y no en cada silla. Si mañana se añade una ruta nueva a `admin_router`, queda protegida sin tener que acordarse. Por eso, en el paso 3, las rutas de administración se separaron en su propio grupo (ver 7.8).

Los grupos públicos (`public_router`) **no se tocan**: `/catalog` y `/videos` siguen abiertos.

---

### 9.13 Librerías: `pyjwt[crypto]` entra y `pwdlib` sale

```powershell
uv add "pyjwt[crypto]"
uv remove pwdlib
```

| Comando | Qué hace y por qué |
|---|---|
| `uv add "pyjwt[crypto]"` | `pyjwt` ya estaba desde el paso 2. El extra `[crypto]` instala además `cryptography`, que hace falta para comprobar firmas **ES256**. En `pyproject.toml`, `"pyjwt>=2.15.1"` pasa a `"pyjwt[crypto]>=2.15.1"`. |
| `uv remove pwdlib` | `pwdlib[argon2]` se instaló en el paso 2 para guardar la contraseña cifrada de un login propio. Con Supabase Auth, las contraseñas las guarda Supabase, así que ya no se usa. Se quitan también `argon2-cffi` y `argon2-cffi-bindings`, que había traído ella. |

> Las librerías se añaden y se quitan **siempre con `uv`**, nunca editando `pyproject.toml` a mano: así `uv.lock` (la lista exacta de versiones) se actualiza a la vez.

---

### 9.14 Tests

En total hay **140 tests**: los 92 del paso 5 más **48 nuevos** (37 en `test_auth.py` y 11 en `test_config.py`). Ninguno se conecta a Supabase.

| Archivo | Qué prueba | Qué se sustituye | Tests |
|---|---|---|---|
| `conftest.py` | Nada: prepara piezas para los demás | — | — |
| `test_config.py` | La configuración (9.6) | Nada | 16 (5 de antes + 11 nuevos) |
| `test_auth.py` | La comprobación del token y la protección de todas las rutas `/admin` | La descarga de claves de Supabase | 37 |
| `test_video_provider_factory.py` | Igual que antes (8.17) | Nada | 4 |

**La idea clave de `test_auth.py`:** los tests crean su **propio par de claves** del mismo tipo que las de Supabase (P-256). Con la clave privada hacen de "Supabase falso" y firman tokens; la clave pública se la dan al backend en lugar de la de Supabase. Así se prueba **todo el código real** de PyJWT y del backend, sin internet.

#### `tests/conftest.py` (CAMBIA)

```python
1  from collections.abc import Callable, Iterator
2  from typing import Any
3
4  import pytest
5  from fastapi.testclient import TestClient
6
7  from vimeo_backend.auth.dependencies import require_admin
8  from vimeo_backend.auth.schemas import AdminOut
9  from vimeo_backend.core.config import Settings
10 from vimeo_backend.db.session import get_session
11 from vimeo_backend.main import app
12 from vimeo_backend.videos.providers.factory import get_video_provider
13
14 TEST_SETTINGS = {
15     "database_url": "postgresql://user:pass@host:5432/db",
16     "supabase_url": "https://test-project.supabase.co",
17     "admin_user_id": "3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f",
18 }
19
20 TEST_ADMIN = AdminOut(user_id=TEST_SETTINGS["admin_user_id"], aal="aal2")
21
22
23 @pytest.fixture
24 def make_settings() -> Callable[..., Settings]:
25     def _make_settings(**overrides: Any) -> Settings:
26         return Settings(_env_file=None, **{**TEST_SETTINGS, **overrides})
27
28     return _make_settings
29
30
31 @pytest.fixture
32 def client() -> Iterator[TestClient]:
33     app.dependency_overrides[get_session] = lambda: None
34     app.dependency_overrides[get_video_provider] = lambda: None
35     app.dependency_overrides[require_admin] = lambda: TEST_ADMIN
36     yield TestClient(app)
37     app.dependency_overrides.clear()
38
39
40 @pytest.fixture
41 def anyio_backend() -> str:
42     return "asyncio"
```

| Línea | Qué hace y por qué |
|---|---|
| 1-2 | Traen `Callable` y `Any`, para describir la fixture `make_settings`. |
| 7-9 | **Nuevo:** traen el portero real (`require_admin`), la ficha del administrador y `Settings`. |
| 14-18 | `TEST_SETTINGS`: los tres valores obligatorios con datos de mentira. `test-project` no existe y el UUID es inventado. |
| 20 | `TEST_ADMIN`: un administrador de mentira con ese UUID y `aal2`, como si hubiera entrado con verificación en dos pasos. |
| 23-28 | **Nueva fixture `make_settings`:** crea una configuración de prueba. Desde el paso 4, `SUPABASE_URL` y `ADMIN_USER_ID` son obligatorias, así que **todos** los tests que crean un `Settings` necesitan darlas. Esta fixture las pone una sola vez. |
| 25 | `**overrides` permite cambiar cualquier valor, por ejemplo `make_settings(log_level="LOUD")`. |
| 26 | `_env_file=None` hace que **no lea tu `.env`** (ver 8.17). `{**TEST_SETTINGS, **overrides}` junta los valores de prueba con los cambios; si un nombre se repite, gana el cambio. |
| 35 | **Nuevo:** "cuando una ruta pida al portero, dale directamente este administrador". Los tests del catálogo y de los vídeos llaman a `/admin/...` sin token; sin esta línea, todos darían 401. Así siguen probando lo suyo (crear, editar, borrar…) sin mezclarse con el login. |
| 37 | `clear()` deshace las tres sustituciones al terminar cada test. |

#### `tests/test_config.py` (CAMBIA)

```python
1  from collections.abc import Callable
2  from uuid import UUID
3
4  import pytest
5  from pydantic import ValidationError
6
7  from vimeo_backend.core.config import Settings
8
9  MakeSettings = Callable[..., Settings]
10
11
12 def test_async_database_url_uses_asyncpg_driver(make_settings: MakeSettings) -> None:
13     settings = make_settings(database_url="postgresql://user:pass@host:5432/db")
14
15     assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"
16
17
18 def test_async_database_url_accepts_postgres_scheme(make_settings: MakeSettings) -> None:
19     settings = make_settings(database_url="postgres://user:pass@host:5432/db")
20
21     assert settings.async_database_url == "postgresql+asyncpg://user:pass@host:5432/db"
22
23
24 def test_unknown_video_provider_is_rejected(make_settings: MakeSettings) -> None:
25     with pytest.raises(ValidationError):
26         make_settings(video_provider="youtube")
27
28
29 def test_log_level_defaults_to_info(make_settings: MakeSettings) -> None:
30     settings = make_settings()
31
32     assert settings.log_level == "INFO"
33
34
35 def test_unknown_log_level_is_rejected(make_settings: MakeSettings) -> None:
36     with pytest.raises(ValidationError):
37         make_settings(log_level="LOUD")
38
39
40 @pytest.mark.parametrize("missing", ["supabase_url", "admin_user_id"])
41 def test_auth_settings_are_required(missing: str) -> None:
42     values = {
43         "database_url": "postgresql://user:pass@host:5432/db",
44         "supabase_url": "https://test-project.supabase.co",
45         "admin_user_id": "3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f",
46     }
47     del values[missing]
48
49     with pytest.raises(ValidationError, match=missing):
50         Settings(_env_file=None, **values)
51
52
53 @pytest.mark.parametrize(
54     "url",
55     [
56         "http://test-project.supabase.co",
57         "https://test-project.supabase.co/",
58         "https://test-project.supabase.co/auth/v1",
59         "test-project.supabase.co",
60     ],
61 )
62 def test_invalid_supabase_url_is_rejected(make_settings: MakeSettings, url: str) -> None:
63     with pytest.raises(ValidationError, match="supabase_url"):
64         make_settings(supabase_url=url)
65
66
67 def test_supabase_auth_urls_are_built_from_project_url(make_settings: MakeSettings) -> None:
68     settings = make_settings(supabase_url="https://abc.supabase.co")
69
70     assert settings.supabase_auth_url == "https://abc.supabase.co/auth/v1"
71     assert settings.supabase_jwks_url == "https://abc.supabase.co/auth/v1/.well-known/jwks.json"
72
73
74 def test_admin_user_id_is_read_as_uuid(make_settings: MakeSettings) -> None:
75     settings = make_settings(admin_user_id="3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f")
76
77     assert settings.admin_user_id == UUID("3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f")
78
79
80 def test_invalid_admin_user_id_is_rejected(make_settings: MakeSettings) -> None:
81     with pytest.raises(ValidationError, match="admin_user_id"):
82         make_settings(admin_user_id="admin@example.com")
83
84
85 def test_admin_require_mfa_defaults_to_true(make_settings: MakeSettings) -> None:
86     settings = make_settings()
87
88     assert settings.admin_require_mfa is True
89
90
91 def test_settings_errors_do_not_show_values(make_settings: MakeSettings) -> None:
92     with pytest.raises(ValidationError) as error:
93         make_settings(database_url="postgresql://user:db-password@host:5432/db", supabase_url="not-a-url")
94
95     assert "db-password" not in str(error.value)
96     assert "not-a-url" not in str(error.value)
```

| Línea | Qué hace y por qué |
|---|---|
| 1-2 | Traen `Callable` (para `MakeSettings`) y `UUID`. |
| 9 | `MakeSettings` es un nombre corto para el tipo de la fixture: "una función que devuelve un `Settings`". |
| 12-37 | Los 5 tests de antes, iguales pero con `make_settings` en lugar de `Settings(...)`. Ya no hace falta escribir la `database_url` en cada uno. |
| 40 | Se ejecuta 2 veces: una sin `supabase_url` y otra sin `admin_user_id`. |
| 41-47 | Aquí **no** se usa `make_settings`, porque se quiere **quitar** un valor, no cambiarlo. `del values[missing]` borra el que toca en cada vuelta. |
| 49-50 | La configuración tiene que fallar, y el mensaje tiene que nombrar la variable que falta (`match=missing`). |
| 53-64 | Se ejecuta 4 veces: `http` en vez de `https`, con barra final, con `/auth/v1` y sin `https://`. Las cuatro tienen que rechazarse por la regla de la línea 19 de `config.py`. |
| 67-71 | Las dos direcciones que se montan a partir de `SUPABASE_URL` (9.6, líneas 31-39). |
| 74-77 | El texto del `.env` se convierte en un `UUID` de verdad. |
| 80-82 | Un email en lugar de un UUID se rechaza. |
| 85-88 | Si no se pone `ADMIN_REQUIRE_MFA`, vale `True`. Se usa `is True` y no `== True` porque Ruff lo exige. |
| 91-96 | **El test de `hide_input_in_errors`:** provoca un error con una contraseña de base de datos inventada (`db-password`) y una `supabase_url` mala, y comprueba que **ninguno de los dos valores** aparece en el mensaje. `as error` guarda el error para revisarlo. Si alguien quitara `hide_input_in_errors=True`, este test fallaría. |

#### `tests/test_video_provider_factory.py` (CAMBIA)

```python
1  from collections.abc import Callable
2
3  import pytest
4
5  from vimeo_backend.core.config import Settings
6  from vimeo_backend.videos.providers.factory import open_video_provider
7  from vimeo_backend.videos.providers.mux import MuxProvider
8
9  pytestmark = pytest.mark.anyio
10
11 MakeSettings = Callable[..., Settings]
12
13
14 async def test_open_video_provider_creates_mux_provider(make_settings: MakeSettings) -> None:
15     settings = make_settings(mux_token_id="id", mux_token_secret="secret")
16
17     async with open_video_provider(settings) as provider:
18         assert isinstance(provider, MuxProvider)
19         assert provider.name == "mux"
20
21
22 @pytest.mark.parametrize(("token_id", "token_secret"), [(None, "secret"), ("id", None), ("", "")])
23 async def test_open_video_provider_requires_mux_tokens(
24     make_settings: MakeSettings, token_id: str | None, token_secret: str | None
25 ) -> None:
26     settings = make_settings(mux_token_id=token_id, mux_token_secret=token_secret)
27
28     with pytest.raises(RuntimeError, match="MUX_TOKEN_ID"):
29         async with open_video_provider(settings):
30             pass
```

Comprueba lo mismo que en 8.17. Solo cambia que usa `make_settings` (líneas 14-15 y 23-26), por lo que desaparece la constante `DATABASE_URL` y aparece `MakeSettings` (líneas 1 y 11). La definición del segundo test ocupa tres líneas (23-25) porque Ruff la parte al pasar de 120 caracteres.

#### `tests/test_auth.py` (NUEVO)

```python
1   import time
2   from collections.abc import Callable, Iterator
3   from typing import Any
4
5   import jwt
6   import pytest
7   from cryptography.hazmat.primitives.asymmetric import ec
8   from fastapi.testclient import TestClient
9   from jwt import PyJWKClient
10  from jwt.algorithms import ECAlgorithm
11  from jwt.exceptions import PyJWKClientConnectionError
12
13  from vimeo_backend.auth.dependencies import create_jwks_client, get_jwks_client, require_admin
14  from vimeo_backend.core.config import Settings, get_settings
15  from vimeo_backend.main import app
16
17  MakeSettings = Callable[..., Settings]
18
19  KEY_ID = "test-key"
20  ADMIN_ID = "3f6c1d2e-8a4b-4c5d-9e7f-0a1b2c3d4e5f"
21  ISSUER = "https://test-project.supabase.co/auth/v1"
22  OTHER_USER_ID = "9b2e7c4a-1d3f-4e5a-8b6c-7d8e9f0a1b2c"
23
24  PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
25  OTHER_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
26
27  ADMIN_ROUTES = [
28      pytest.param(method.upper(), path, id=f"{method.upper()} {path}")
29      for path, operations in app.openapi()["paths"].items()
30      if path.startswith("/admin")
31      for method in operations
32  ]
33
34
35  class FakeJWKClient(PyJWKClient):
36      """JWKS client that returns our test public key instead of calling Supabase."""
37
38      def __init__(self) -> None:
39          super().__init__("https://test-project.supabase.co/auth/v1/.well-known/jwks.json")
40
41      def fetch_data(self) -> dict[str, Any]:
42          public_jwk = ECAlgorithm.to_jwk(PRIVATE_KEY.public_key(), as_dict=True)
43          return {"keys": [{**public_jwk, "kid": KEY_ID, "alg": "ES256", "use": "sig"}]}
44
45
46  class BrokenJWKClient(FakeJWKClient):
47      """JWKS client that behaves as if Supabase could not be reached."""
48
49      def fetch_data(self) -> dict[str, Any]:
50          raise PyJWKClientConnectionError("connection refused")
51
52
53  def make_token(*, key: Any = PRIVATE_KEY, algorithm: str = "ES256", kid: str = KEY_ID, **overrides: Any) -> str:
54      claims = {
55          "sub": ADMIN_ID,
56          "iss": ISSUER,
57          "aud": "authenticated",
58          "role": "authenticated",
59          "aal": "aal2",
60          "exp": int(time.time()) + 3600,
61          **overrides,
62      }
63      claims = {name: value for name, value in claims.items() if value is not None}
64      return jwt.encode(claims, key, algorithm=algorithm, headers={"kid": kid})
65
66
67  def auth_header(token: str) -> dict[str, str]:
68      return {"Authorization": f"Bearer {token}"}
69
70
71  @pytest.fixture
72  def auth_client(client: TestClient, make_settings: MakeSettings) -> Iterator[TestClient]:
73      app.dependency_overrides[get_settings] = lambda: make_settings()
74      app.dependency_overrides[get_jwks_client] = FakeJWKClient
75      del app.dependency_overrides[require_admin]
76      yield client
77
78
79  def test_admin_token_is_accepted(auth_client: TestClient) -> None:
80      response = auth_client.get("/admin/me", headers=auth_header(make_token()))
81
82      assert response.status_code == 200
83      assert response.json() == {"user_id": ADMIN_ID, "aal": "aal2"}
84
85
86  def test_missing_token_is_rejected(auth_client: TestClient) -> None:
87      response = auth_client.get("/admin/me")
88
89      assert response.status_code == 401
90      assert response.headers["WWW-Authenticate"] == "Bearer"
91
92
93  @pytest.mark.parametrize(
94      "token",
95      [
96          pytest.param("not-a-token", id="malformed"),
97          pytest.param(make_token(exp=int(time.time()) - 60), id="expired"),
98          pytest.param(make_token(exp=None), id="without-expiry"),
99          pytest.param(make_token(iss="https://other-project.supabase.co/auth/v1"), id="other-issuer"),
100         pytest.param(make_token(aud="anon"), id="other-audience"),
101         pytest.param(make_token(key=OTHER_PRIVATE_KEY), id="wrong-signature"),
102         pytest.param(make_token(kid="unknown-key"), id="unknown-key-id"),
103         pytest.param(make_token(key="legacy-shared-secret-of-32-bytes!", algorithm="HS256"), id="hs256"),
104     ],
105 )
106 def test_invalid_token_is_rejected(auth_client: TestClient, token: str) -> None:
107     response = auth_client.get("/admin/me", headers=auth_header(token))
108
109     assert response.status_code == 401
110     assert response.json() == {"detail": "Invalid or expired access token"}
111     assert response.headers["WWW-Authenticate"] == "Bearer"
112
113
114 def test_token_of_another_user_is_forbidden(auth_client: TestClient) -> None:
115     response = auth_client.get("/admin/me", headers=auth_header(make_token(sub=OTHER_USER_ID)))
116
117     assert response.status_code == 403
118     assert response.json() == {"detail": "Admin access required"}
119
120
121 @pytest.mark.parametrize("aal", [pytest.param("aal1", id="password-only"), pytest.param(None, id="without-aal")])
122 def test_mfa_is_required_by_default(auth_client: TestClient, aal: str | None) -> None:
123     response = auth_client.get("/admin/me", headers=auth_header(make_token(aal=aal)))
124
125     assert response.status_code == 403
126     assert response.json() == {"detail": "Two-step verification required"}
127
128
129 def test_password_only_login_is_accepted_when_mfa_disabled(
130     auth_client: TestClient, make_settings: MakeSettings
131 ) -> None:
132     app.dependency_overrides[get_settings] = lambda: make_settings(admin_require_mfa=False)
133
134     response = auth_client.get("/admin/me", headers=auth_header(make_token(aal="aal1")))
135
136     assert response.status_code == 200
137     assert response.json()["aal"] == "aal1"
138
139
140 def test_unreachable_supabase_returns_503(auth_client: TestClient) -> None:
141     app.dependency_overrides[get_jwks_client] = BrokenJWKClient
142
143     response = auth_client.get("/admin/me", headers=auth_header(make_token()))
144
145     assert response.status_code == 503
146     assert response.json() == {"detail": "Could not load the Supabase Auth public keys"}
147
148
149 def test_jwks_client_uses_project_keys_url(make_settings: MakeSettings) -> None:
150     jwks_client = create_jwks_client(make_settings())
151
152     assert jwks_client.uri == "https://test-project.supabase.co/auth/v1/.well-known/jwks.json"
153
154
155 def test_admin_routes_are_collected() -> None:
156     assert len(ADMIN_ROUTES) >= 10
157
158
159 @pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
160 def test_admin_routes_require_token(auth_client: TestClient, method: str, path: str) -> None:
161     response = auth_client.request(method, path)
162
163     assert response.status_code == 401
164     assert response.headers["WWW-Authenticate"] == "Bearer"
165
166
167 @pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
168 def test_admin_routes_reject_other_users(auth_client: TestClient, method: str, path: str) -> None:
169     response = auth_client.request(method, path, headers=auth_header(make_token(sub=OTHER_USER_ID)))
170
171     assert response.status_code == 403
172     assert response.json() == {"detail": "Admin access required"}
```

| Línea | Qué hace y por qué |
|---|---|
| 1-15 | Traen el reloj (`time`), PyJWT, la librería de claves (`cryptography`), el cliente de pruebas, el cliente de claves real y las piezas del backend. |
| 19 | `KEY_ID`: el `kid` de nuestra clave de prueba. |
| 20 | `ADMIN_ID`: el mismo UUID que `TEST_SETTINGS` en `conftest.py`. |
| 21 | `ISSUER`: el `iss` que esperará el backend con la `SUPABASE_URL` de prueba. |
| 22 | `OTHER_USER_ID`: un usuario que **no** es el administrador. |
| 24 | `PRIVATE_KEY`: nuestra clave privada P-256. Con ella hacemos de "Supabase falso". |
| 25 | `OTHER_PRIVATE_KEY`: la clave de un "falsificador". Sus tokens tienen buena pinta, pero no llevan la firma de "Supabase". |
| 27-32 | `ADMIN_ROUTES`: la lista de **todas** las rutas que empiezan por `/admin`, sacada de `app.openapi()` (lo mismo que se ve en `/docs`). Por cada ruta y método crea un caso de test, con un nombre como `GET /admin/videos`. Hoy salen 10: `/admin/me`, 3 de catálogo y 6 de vídeos. **Si algún día se añade una ruta `/admin/...` sin proteger, los tests de las líneas 159-172 fallan solos.** |
| 35-43 | `FakeJWKClient`: un cliente de claves **de verdad** al que solo se le cambia `fetch_data`, la parte que descarga la lista de internet. En su lugar devuelve nuestra clave pública con el `kid` de prueba. |
| 46-50 | `BrokenJWKClient`: simula que Supabase no responde. |
| 53-64 | `make_token` fabrica un token como los de Supabase: usuario, emisor, audiencia, rol, `aal2` y caducidad dentro de 1 hora. Con `**overrides` se cambia un dato para cada caso malo. |
| 63 | Un dato puesto a `None` se **quita** del token. Así se crean el token "sin caducidad" y el token "sin `aal`". |
| 67-68 | `auth_header` construye la cabecera `Authorization: Bearer ...`. |
| 71-76 | **Fixture `auth_client`**: parte del `client` de `conftest.py` (sin base de datos ni Mux) y prepara el portero **real**. |
| 73 | La configuración de prueba. Lleva `lambda:` porque, si se pasara `make_settings` directamente, FastAPI confundiría su `**overrides` con un dato de la petición y respondería 422. |
| 74 | El cliente de claves falso. |
| 75 | **Quita el administrador falso** que pone `client` (línea 35 de `conftest.py`). Sin esta línea, estos tests no probarían nada: el portero de mentira dejaría pasar todo. |
| 79-83 | El caso bueno: el token del administrador da 200 y devuelve su ID y `aal2`. |
| 86-90 | Sin cabecera: 401 y `WWW-Authenticate: Bearer`. |
| 93-111 | Se ejecuta 8 veces. Se rechazan con el **mismo** 401 y el mismo mensaje: texto que no es un token, caducado, **sin caducidad**, de **otro proyecto** de Supabase, con otra audiencia, firmado por el falsificador, con un `kid` que Supabase no tiene y firmado con **HS256** (el método antiguo). |
| 114-118 | Un token auténtico de otro usuario: 403. Está identificado, pero no es el administrador. |
| 121-126 | Se ejecuta 2 veces. Con la configuración por defecto (MFA exigido), un token `aal1` o un token sin `aal` dan 403 "Two-step verification required". |
| 129-137 | Con `admin_require_mfa=False`, un token `aal1` sí entra. La línea 132 cambia la configuración **solo para este test**. |
| 140-146 | Si Supabase no responde: 503. No es culpa del usuario, así que no se responde 401. |
| 149-152 | El cliente de claves real apunta a la dirección de claves del proyecto. |
| 155-156 | **El seguro del seguro:** si `ADMIN_ROUTES` saliera vacía, pytest se saltaría los dos tests siguientes y todo parecería en verde. Este test exige al menos 10 rutas. |
| 159-164 | Se ejecuta 10 veces, una por ruta: **sin token**, 401. Las rutas llevan `{kind}` o `{video_id}` sin rellenar a propósito: el portero actúa antes de mirar nada más, así que la respuesta es 401 y no 422. |
| 167-172 | Se ejecuta 10 veces: con el token válido de **otro** usuario, 403. Esto demuestra que en cada puerta está **nuestro** portero, y no solo algo que pide "un token cualquiera". |

> **Por qué `app.openapi()` y no `app.routes`:** en la versión de FastAPI del proyecto (0.165), los grupos de rutas incluidos aparecen en `app.routes` envueltos en una pieza interna y sus rutas no se ven. Con `app.routes`, la lista salía vacía y los tests salían "skipped". La lista de OpenAPI es pública y estable.

**Prueba de que los tests vigilan de verdad.** Al preparar el paso se quitó cada protección, una por una, en una copia: comprobar el emisor, exigir la caducidad, exigir el MFA, comprobar el usuario, el error de conexión y la protección del grupo de vídeos. Cada vez fallaron sus tests (por ejemplo, sin la protección de vídeos fallan exactamente 12: 6 rutas × 2 tests).

---

### 9.15 Seguridad: la clave publishable, RLS y los permisos

Para hablar con Supabase Auth (iniciar sesión, la verificación en dos pasos), el frontend usa la **clave publishable** del proyecto, la que empieza por `sb_publishable_`. Está en **Project Settings → API Keys**.

**Es pública por diseño.** Supabase la marca como *"Safe to expose online"*: va dentro de la web y cualquiera puede verla. Lo que protege los datos no es esconderla, sino dos cosas de la base de datos:

| Protección | Qué hace | Cómo se comprobó |
|---|---|---|
| **RLS** (*Row Level Security*) | Activada en las 5 tablas (`artists`, `brandings`, `class_types`, `styles` y `videos`) sin reglas: desde la API pública de Supabase no se ve ninguna fila. | En el panel, las 5 tablas tienen RLS activado. |
| **Permisos (grants)** | El rol `anon` (quien llega con la clave publishable sin iniciar sesión) **no tiene permiso** sobre las tablas. | `GET https://<project-id>.supabase.co/rest/v1/videos` con la clave publishable responde **42501 "permission denied for table videos"**. |

> ⚠️ Ese error 42501 trae una pista (*hint*) que sugiere ejecutar `GRANT SELECT ... TO anon`. **No hacerlo:** abriría las tablas a la API pública. El público ve los vídeos a través de **nuestro** backend (`/videos`), no directamente desde Supabase.

Nuestro backend no se ve afectado: entra con el usuario `postgres` de `DATABASE_URL`, que se salta RLS.

| Clave | ¿Se puede enseñar? |
|---|---|
| `sb_publishable_...` | Sí. Va en el frontend. |
| `sb_secret_...` (y la antigua `service_role`) | **Nunca.** Se salta RLS. El backend no la usa. |
| El token de un login (`access_token`) | **No.** Quien lo tenga puede actuar como el administrador durante 1 hora. |
| El secreto TOTP y los códigos del móvil | **No.** |

---

### 9.16 Comprobar el paso 4

```powershell
uv run ruff check --fix .
uv run ruff format .
uv run ruff check .
uv run pytest
```

Lo esperado: Ruff sin errores y **140 passed** (los 92 de antes + 48 nuevos, ver 9.14).

#### Prueba 1: la configuración se valida al arrancar

1. Poner `#` delante de `SUPABASE_URL` en el `.env` y arrancar la API. Tiene que fallar con `supabase_url … Field required`, **sin mostrar ningún valor**.
2. Quitar el `#` y añadir una `/` al final de la dirección. Tiene que fallar con `String should match pattern`.
3. Dejarla bien, arrancar y abrir http://127.0.0.1:8000/health: `{"status":"ok"}`.

#### Prueba 2: login con contraseña y rutas protegidas

Para esta prueba, `ADMIN_REQUIRE_MFA=false` en el `.env` y la API arrancada. En **otra** ventana de PowerShell, los comandos de uno en uno:

```powershell
$base = "https://<project-id>.supabase.co"
$key = "<la clave sb_publishable_...>"
$email = Read-Host "Email"
$password = Read-Host "Password" -AsSecureString
$body = @{ email = $email; password = [System.Net.NetworkCredential]::new("", $password).Password } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri "$base/auth/v1/token?grant_type=password" -Headers @{ apikey = $key } -ContentType "application/json" -Body $body
$login.access_token.Length
```

| Comando | Qué hace y por qué |
|---|---|
| `$base` / `$key` | La dirección del proyecto y la clave publishable (ver 9.15). Las dos son públicas. |
| `Read-Host "Email"` | Pregunta el email. |
| `Read-Host "Password" -AsSecureString` | Pregunta la contraseña sin que se vea (salen asteriscos) y sin guardarla en texto plano en la variable ni en el historial. |
| `$body = ...` | Monta el JSON del login. `[System.Net.NetworkCredential]::new("", $password).Password` saca la contraseña protegida solo en ese momento. |
| `$login = Invoke-RestMethod ...` | Le pide a **Supabase** (no a nuestro backend) un token. `grant_type=password` significa "con email y contraseña". |
| `$login.access_token.Length` | Tiene que salir un número grande. Si sale `0` o un error, el login no ha funcionado. |

> En la terminal de VS Code, `Get-Credential` no abre su ventana y deja la variable vacía; por eso se usa `Read-Host`. Si sale un error `NullReferenceException`, alguna variable (como `$key`) está vacía: volver a definirla.

Después:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/admin/videos"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/admin/videos" -Headers @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod -Uri "http://127.0.0.1:8000/videos"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/admin/me" -Headers @{ Authorization = "Bearer $($login.access_token)" }
```

| Comando | Lo esperado |
|---|---|
| `/admin/videos` sin token | Error **401** "Not authenticated" |
| `/admin/videos` con el token | La lista de vídeos (aunque esté vacía) |
| `/videos` | La lista pública, sin errores |
| `/admin/me` con el token | El `user_id` del administrador y `aal` = `aal1` |

En http://127.0.0.1:8000/docs, las rutas de administración tienen un **candado** y arriba aparece el botón **Authorize**, donde se puede pegar el token para probarlas desde ahí.

#### Prueba 3: la verificación en dos pasos

Hace falta una app de códigos en el móvil. Poner `ADMIN_REQUIRE_MFA=true` en el `.env`, reiniciar la API y hacer el login de la prueba 2. Entonces:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/admin/me" -Headers @{ Authorization = "Bearer $($login.access_token)" }
```

Lo esperado: **403 "Two-step verification required"**, porque ese token es `aal1`.

**Dar de alta la verificación (solo la primera vez).** Las direcciones y los datos se comprobaron en la especificación oficial de Supabase Auth y en el código de `supabase-js`:

```powershell
$auth = @{ apikey = $key; Authorization = "Bearer $($login.access_token)" }
$factor = Invoke-RestMethod -Method Post -Uri "$base/auth/v1/factors" -Headers $auth -ContentType "application/json" -Body (@{ factor_type = "totp"; friendly_name = "Admin phone" } | ConvertTo-Json)
$factor.totp.secret
```

| Comando | Qué hace y por qué |
|---|---|
| `$auth = ...` | Las dos cabeceras de las peticiones de MFA: la clave publishable ("para el proyecto X") y el token ("soy el usuario que acaba de iniciar sesión"). |
| `POST /auth/v1/factors` | **Enroll** (alta): crea la verificación, todavía **pendiente de confirmar** (`unverified`). `totp` = códigos basados en el tiempo. `friendly_name` es solo un nombre para reconocerla. |
| `$factor.totp.secret` | Muestra el **secreto** que comparten la app y Supabase. En la app, elegir "Introducir clave de configuración", pegarlo y elegir el tipo **basado en tiempo**. Guardarlo también en el gestor de contraseñas (sirve si se pierde el móvil). **No compartirlo nunca.** Después, `Clear-Host` limpia la pantalla. |

**Confirmar con un código (la primera vez y en cada login):**

```powershell
$factorId = $factor.id
$challenge = Invoke-RestMethod -Method Post -Uri "$base/auth/v1/factors/$factorId/challenge" -Headers $auth -ContentType "application/json" -Body "{}"
$code = Read-Host "Codigo de 6 cifras"
$mfa = Invoke-RestMethod -Method Post -Uri "$base/auth/v1/factors/$factorId/verify" -Headers $auth -ContentType "application/json" -Body (@{ challenge_id = $challenge.id; code = $code } | ConvertTo-Json)
Invoke-RestMethod -Uri "http://127.0.0.1:8000/admin/me" -Headers @{ Authorization = "Bearer $($mfa.access_token)" }
```

| Comando | Qué hace y por qué |
|---|---|
| `$factorId = $factor.id` | El ID de la verificación. En los logins siguientes (sin hacer el alta), es `$factorId = $login.user.factors[0].id`: según la especificación, la respuesta del login incluye las verificaciones del usuario. |
| `POST .../challenge` | **Challenge** (reto): es como si Supabase dijera "venga, dame un código". El reto caduca al poco tiempo, así que el siguiente paso hay que hacerlo enseguida. |
| `Read-Host "Codigo de 6 cifras"` | El código que muestra la app en ese momento. |
| `POST .../verify` | **Verify**: envía el reto y el código. Si es correcto, la verificación queda **activada** (la primera vez) y `$mfa` trae un token **nuevo**, ya con `aal2`. |
| `/admin/me` con `$mfa.access_token` | Lo esperado: el `user_id` del administrador y `aal` = **`aal2`**. |

> Si `verify` da error (código mal escrito, el código cambió justo al enviarlo o el reto caducó), repetir **solo** el reto y la verificación. No repetir el alta: se crearía una segunda verificación pendiente.

Al terminar, la consulta de 9.3.4 debe mostrar la verificación con `status` = `verified`. Si se quiere seguir trabajando en local solo con contraseña, volver a poner `ADMIN_REQUIRE_MFA=false` en el `.env` (la verificación sigue dada de alta en Supabase).

#### Prueba 4: el registro está cerrado

Con `$base` y `$key` definidos, y **solo con el registro ya cerrado** (ver 9.3.3):

```powershell
Invoke-RestMethod -Method Post -Uri "$base/auth/v1/signup" -Headers @{ apikey = $key } -ContentType "application/json" -Body (@{ email = "signup-test@example.com"; password = "Test-password-123!" } | ConvertTo-Json)
```

Lo esperado: error **422** con `error_code` `signup_disabled` y el mensaje "Signups not allowed for this instance". El email es inventado (`example.com` es un dominio reservado para ejemplos).

> ⚠️ Si el registro estuviera abierto, este comando **crearía ese usuario de verdad**. En ese caso, borrarlo en Authentication → Users.

También se puede probar con Postman: `POST` a `https://<project-id>.supabase.co/auth/v1/signup`, con la cabecera `apikey` = la clave `sb_publishable_...` (no el id del proyecto) y el mismo JSON en el cuerpo.

#### Prueba 5: la clave publishable no da acceso a las tablas

```powershell
Invoke-RestMethod -Uri "$base/rest/v1/videos" -Headers @{ apikey = $key }
```

Lo esperado: error **42501** "permission denied for table videos" (ver 9.15). Desde el paso 6 la Data API está apagada, y lo esperado es **503** con el código `PGRST002` (ver 10.4).

---

### 9.17 Qué queda pendiente del login

| Tema | Qué falta | Cuándo |
|---|---|---|
| Pantallas de login y de MFA | La zona de administración tendrá que iniciar sesión con `supabase-js`, mostrar el código QR la primera vez y pedir el código en cada login. Mientras tanto, se hace con PowerShell (9.16). | Frontend |
| Códigos de recuperación | Códigos de un solo uso por si se pierde el móvil. Aparecen en el código del servidor de Supabase, pero no se ha confirmado que estén disponibles en el proyecto. Hoy cubre ese caso el secreto guardado en el gestor de contraseñas. | Frontend |
| Varios administradores | Hoy hay **un único** administrador (`ADMIN_USER_ID`). Cambiar de administrador es crear el usuario nuevo y cambiar esa variable. Si hicieran falta varios, habría que cambiarla por una lista de IDs o por un rol. | Si el cliente lo pide |
| ~~Producción~~ | Hecho en el paso 6: `SUPABASE_URL`, `ADMIN_USER_ID` y `ADMIN_REQUIRE_MFA=true` en Railway (ver 10.2.3). | Hecho |
| ~~Apagar la Data API~~ | Hecho en el paso 6: apagada, y se comprobó que el login sigue funcionando (ver 10.4). | Hecho |

---

## 10. Paso 6 — Publicación en Railway, aviso automático de Mux y CI

Objetivo: tener la API **publicada en internet** y que el estado de los vídeos se actualice **solo**, porque es Mux quien avisa al backend. Además, GitHub comprueba el código (Ruff y tests) antes de cada publicación.

El paso se hizo en este orden: 6.1 Railway, 6.2 código del webhook y CI, 6.3 conectar Mux con Railway, 6.0 apagar la Data API de Supabase y 6.4 esta guía.

---

### 10.1 Qué se ha construido

Hasta el paso 5, un vídeo se quedaba en `uploading` hasta que **alguien preguntaba a Mux**: el administrador abría su lista (opción B de 8.18) o pulsaba "refrescar" (opción A). Ahora existe la **opción C**: Mux llama a nuestro backend cada vez que el vídeo cambia.

Es como pasar de llamar a la tintorería cada rato para preguntar si el traje está listo a que ellos te manden un SMS cuando lo está.

#### Un mismo ejemplo de principio a fin

En toda esta sección se usa el mismo vídeo de ejemplo, con los mismos datos que usan los tests:

| Dato | Valor de ejemplo | Dónde se guarda |
|---|---|---|
| Nuestro id del vídeo | `7` | `videos.id` |
| Título | `Bachata combo` | `videos.title` |
| Id de la subida en Mux | `up1` | `videos.provider_upload_id` |
| Id del vídeo en Mux (*asset*) | `as1` | `videos.provider_video_id` |
| Código para reproducir | `pb1` | `videos.playback_id` |

Lo que pasa, paso a paso:

| # | Quién | Qué pasa | Estado del vídeo 7 en Supabase |
|---|---|---|---|
| 1 | Administrador | `POST /admin/videos` con el título "Bachata combo". El backend pide a Mux una subida (`up1`) y guarda la fila. | `uploading`, `provider_upload_id = up1`, `provider_video_id` vacío |
| 2 | Navegador (hoy, Postman) | Sube el archivo directamente a Mux con el `upload_url` (`PUT`). | `uploading` |
| 3 | Mux → backend | Aviso `video.upload.asset_created` con `{"id": "up1", "asset_id": "as1"}`. El backend busca el vídeo por `up1`, **pregunta a Mux** su estado real y guarda. | `processing`, `provider_video_id = as1` |
| 4 | Mux → backend | Aviso `video.asset.created` con `{"id": "as1", "upload_id": "up1"}`. Se repite lo mismo. | `processing` |
| 5 | Mux → backend | Aviso `video.asset.ready`. El backend pregunta a Mux, que responde "listo". | `ready`, `playback_id = pb1`, duración y miniatura |
| 6 | Público | `GET /videos` ya muestra el vídeo, **sin que nadie haya pulsado nada**. | `ready` |
| 7 | Alguien en el panel de Mux | Borra el asset `as1`. Mux envía `video.asset.deleted`. El backend pregunta a Mux, que responde 404. | `error` (deja de salir al público) |

#### Antes y después

| Situación | Antes del paso 6 | Ahora |
|---|---|---|
| Dónde funciona la API | Solo en el ordenador (`http://127.0.0.1:8000`) | En internet: `https://vimeo-backend-production.up.railway.app` |
| Un vídeo termina de procesarse | Sigue en `uploading` hasta que el administrador abre su lista o refresca | Pasa a `ready` solo, en segundos |
| Alguien borra el vídeo en el panel de Mux | Sigue en `ready` y sale al público, pero no se puede reproducir | Pasa a `error` solo y deja de salir al público |
| Se sube código con un error a `master` | Railway lo publicaría y la API dejaría de funcionar | GitHub pasa los tests, salen en rojo y Railway **no publica** |
| La API automática de Supabase (`/rest/v1`) | Cerrada con llave (RLS y sin permisos) | Además, **apagada** |

Las opciones A y B del paso 5 **siguen funcionando**. Quedan como plan de respaldo por si algún aviso de Mux se perdiera.

---

### 10.2 Railway: el servicio

**Railway** es el servicio que ejecuta el backend en internet. **Desplegar** significa coger el código de GitHub, prepararlo (instalar Python y las librerías) y arrancarlo allí.

Todo se configura en el panel de Railway. No hay ningún archivo de Railway en el repositorio.

#### 10.2.1 Crear el servicio

En el proyecto **backendMRdigital** de Railway:

1. **+ Add → GitHub Repository** → elegir `diegomompo7/vimeo-backend`.
   - Si el repositorio no aparece, la app de Railway en GitHub no tiene acceso a él. Se le da en GitHub: **Settings → Applications → Railway → Configure**.
2. El servicio se llama `vimeo-backend`. Railway intenta desplegarlo enseguida y **falla**. Es normal: aún no tiene variables, y la configuración se valida al arrancar (ver 5.6).
3. El servicio de prueba `postgres` del paso 1 (ver 4.5) se **borró** al final, cuando el nuevo pasó todas las pruebas.

#### 10.2.2 Ajustes (pestaña Settings del servicio)

| Ajuste | Valor | Por qué | Qué pasaría si no |
|---|---|---|---|
| Región | **EU West Metal** (Ámsterdam) | Está cerca de Supabase, que está en Irlanda (`eu-west-1`). Cada consulta a la base de datos recorre menos distancia. | Funcionaría igual, pero cada consulta tardaría más (por ejemplo, desde Estados Unidos). |
| Custom Start Command | `fastapi run src/vimeo_backend/main.py` | Railway propone `uvicorn main:app`, que busca `main.py` en la raíz y no lo encuentra, porque el nuestro está en `src/vimeo_backend/`. `fastapi run` escucha en `0.0.0.0` y lee el puerto de la variable `PORT`, que pone Railway. | La app no arrancaría: "no se encuentra `main`". |
| Healthcheck Path | `/health` | Railway llama a esa ruta después de desplegar y solo da por bueno el despliegue si responde 2xx. `/health` no toca la base de datos (ver 5.8), así que solo dice "la app está viva". | Railway daría por bueno un despliegue que arranca y se cae enseguida, y dejaría de atender con la versión anterior. |
| Rama | `master` | Cada vez que algo entra en `master` (al fusionar una PR), Railway despliega solo. | Habría que desplegar a mano. |
| Wait for CI | **Activado** | Railway espera a que GitHub termine el CI y solo despliega si sale verde (ver 10.15). | Un error que se colara en `master` llegaría a producción. |

**Dirección pública:** **Settings → Networking → Public Networking → Generate Domain**. Railway dio `https://vimeo-backend-production.up.railway.app`.

**Python 3.15.** Railway prepara el proyecto con **Railpack**, que detecta uv por `pyproject.toml` y `uv.lock` y respeta `.python-version`. Su documentación no nombraba la versión 3.15. En el primer despliegue se comprobó que sí la tiene: el log muestra `/mise/installs/python/3.15.2`.

En el log de arranque también se ve que el comando funciona:

```
 🐍 Using import string: vimeo_backend.main:app
 🌐 Server started at http://0.0.0.0:8080
```

`8080` es el puerto que Railway puso en `PORT`. No hay que configurarlo.

#### 10.2.3 Variables (pestaña Variables del servicio)

Son las mismas que el `.env` local (ver `.env.example`), con algunos valores distintos. Se pegan en el **Raw Editor**, copiándolas del `.env`.

| Variable | Valor en Railway | ¿Sellada? | Nota |
|---|---|---|---|
| `DATABASE_URL` | La misma que en el `.env` | **Sí** | Lleva la contraseña de la base de datos |
| `MUX_TOKEN_ID` | La misma que en el `.env` | No | Es el "usuario" del token: sin el secreto no sirve |
| `MUX_TOKEN_SECRET` | La misma que en el `.env` | **Sí** | |
| `VIDEO_PROVIDER` | `mux` | No | |
| `VIDEO_UPLOAD_CORS_ORIGIN` | `*` | No | Hasta que exista el frontend (ver 10.20) |
| `MUX_TEST_MODE` | `true` | No | Vídeos gratis de 10 s como máximo, que Mux borra a las 24 h. Se usa mientras no haya vídeos de verdad |
| `MUX_WEBHOOK_SECRET` | El *Signing Secret* del webhook de Mux | **Sí** | Se añadió en el 6.3 (ver 10.17) |
| `LOG_LEVEL` | `INFO` | No | Exactamente así (ver el aviso de abajo) |
| `SUPABASE_URL` | `https://<project-id>.supabase.co` | No | Es pública |
| `ADMIN_USER_ID` | El UUID del administrador | No | |
| `ADMIN_REQUIRE_MFA` | `true` | No | En internet, el administrador **siempre** necesita el código del móvil |

**Sellar una variable** (menú ⋮ de la variable → **Seal**): Railway la sigue usando, pero ya no la vuelve a mostrar en el panel. Es **para siempre**: para cambiarla hay que escribirla de nuevo. No es un problema, porque los valores están en el `.env` local y en los paneles de Supabase y Mux.

> ⚠️ **Los valores van tal cual: sin comillas, sin espacios delante ni detrás y sin el comentario del `.env`.** En el primer despliegue la app no arrancó por esto:
>
> ```
> pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
> log_level
>   Input should be 'DEBUG', 'INFO', 'WARNING' or 'ERROR' [type=literal_error]
> ```
>
> `LOG_LEVEL` solo admite esas cuatro palabras, en mayúsculas ([config.py:13](../src/vimeo_backend/core/config.py#L13)). El error **no muestra el valor** porque lo ocultamos a propósito (`hide_input_in_errors`, ver 9.6), así que hay que revisar a ojo si lleva comillas, minúsculas o un espacio. Con `INFO` arrancó.
>
> Con `DATABASE_URL` es peor: una comilla de más **no** da error al arrancar (es un texto libre), sino al conectar. Por eso se prueba siempre `GET /health/db`.

#### 10.2.4 Comprobar el despliegue

| Llamada (navegador o Postman) | Lo esperado | Qué demuestra |
|---|---|---|
| `GET https://vimeo-backend-production.up.railway.app/health` | 200 `{"status":"ok"}` | La app arranca |
| `GET .../health/db` | 200 `{"status":"ok"}` | Railway llega a Supabase por el pooler |
| `GET .../videos` | 200 con la lista pública | La app lee la base de datos |
| `GET .../admin/me` **sin token** | 401 `{"detail":"Not authenticated"}` | El candado funciona también en internet |

> ⚠️ **Siempre `https://`.** Con `http://`, Railway responde con una redirección (301) a `https://`, y Postman y los navegadores repiten la petición como `GET`. Un `POST` a `http://.../webhooks/mux` acaba en **405 "Method Not Allowed"**, un error engañoso: la ruta existe, pero ha llegado como `GET`.

---

### 10.3 Cómo leer los logs de Railway

En Railway, **Deploy Logs** muestra lo que escribe la app. Cada línea sale como un objeto con `message` (el texto) y `level` (el nivel). Lo que confunde es que mensajes normales salen con `level: error` y en rojo:

```json
{"message": "INFO:     Waiting for application startup.", "level": "error"}
```

**Por qué.** Un programa tiene dos "tuberías" de salida: **stdout** (la salida normal) y **stderr** (la de errores). Python y uvicorn escriben por **stderr** también los mensajes normales. Railway no lee el texto, solo mira por qué tubería llega. Su documentación (*Logs*) lo dice así:

> "Logs from `stderr` are converted to `level.error`" · "Logs from `stdout` are converted to `level.info`"

**Regla práctica: mirar `message`, no `level`.**

| Lo que se ve en Railway | ¿Es un error? |
|---|---|
| `INFO: Waiting for application startup.` con `level: error` | No: es el arranque normal |
| `WARNING vimeo_backend.videos.router: Mux webhook received but MUX_WEBHOOK_SECRET is not set` con `level: error` | Es un aviso nuestro (ver 10.11), no un fallo de la app |
| Un `Traceback`, o `ERROR` dentro de `message` | **Sí**: esto es un error de verdad |

> Se podría arreglar haciendo que la app escriba sus logs en JSON (Railway lee entonces el nivel de cada línea). Se decidió **no hacerlo**: obligaría a cambiar `core/logging_config.py` (y la plantilla) solo por el color en Railway.

---

### 10.4 Supabase: apagar la Data API

Supabase abre por defecto una puerta pública a las tablas: la **Data API** (`https://<project-id>.supabase.co/rest/v1/...`). Sirve para que una web lea la base de datos directamente, sin backend. **Nosotros no la usamos.**

| Puerta | Quién la usa | ¿Se apaga? |
|---|---|---|
| `DATABASE_URL` (conexión directa a Postgres) | Nuestro backend, en Railway y en local | No |
| `/auth/v1/...` (Supabase Auth) | El login del administrador | No: es otro servicio |
| `/rest/v1/...` (Data API) | Nadie | **Sí** |

Esa puerta ya estaba "cerrada con llave" desde el paso 4: RLS activado y sin permisos para `anon` (ver 9.15). Apagarla es como **tapiarla** además. Si algún día alguien diera un permiso de más por error, no se podría aprovechar, porque la puerta ya no existe.

**Cómo:** en el proyecto de Supabase, **Integrations → Data API** → desactivar **Enable Data API** → guardar. Se vuelve a encender igual, en un clic.

La documentación de Supabase (*Securing your API*) dice:

> "With the Data API disabled, none of the auto-generated REST endpoints respond, regardless of grants or RLS."

Lo que la documentación **no** decía es si apagarla afecta al login. Por eso se probó (peticiones de 10.18):

| Petición | Antes de apagarla | Después |
|---|---|---|
| 10. `GET {{supabase_url}}/rest/v1/videos?select=id` con la clave publishable | Error de permisos: la puerta existe, pero está cerrada con llave | **503** con el código **`PGRST002`** "Could not query the database for the schema cache". No devuelve ningún dato |
| 1-3. Login con contraseña y código | 200 | **200**: el login no se ve afectado |
| 4. `GET {{api_url}}/admin/me` | 200, `aal2` | **200**, `aal2` |
| `GET {{api_url}}/videos` y `/health/db` | 200 | **200**: el backend sigue leyendo la base de datos |

`PGRST002` es un código de **PostgREST**, el programa que hay detrás de la Data API. Significa que no puede leer la base de datos para saber qué tablas hay. El mensaje dice "Retrying" porque lo seguirá intentando, y fallará mientras esté apagada.

> ⚠️ Si alguna vez esta petición respondiera **200 con datos de vídeos**, las tablas se podrían leer desde fuera: revisar RLS y los permisos (ver 9.15).

---

### 10.5 Cómo funciona el webhook de Mux

Un **webhook** es una dirección de nuestro backend a la que Mux envía un mensaje cada vez que pasa algo. La nuestra es:

```
POST https://vimeo-backend-production.up.railway.app/webhooks/mux
```

#### 10.5.1 Qué dice la documentación de Mux

Se comprobó en la documentación oficial de Mux (*Listen for webhooks* y *Verify webhook signatures*):

| Dato | Qué dice Mux | Qué significa para nosotros |
|---|---|---|
| Dónde se crean | Panel → **Settings → Webhooks** | Se crea a mano en el panel (ver 10.17) |
| Alcance | Cada webhook es de un **entorno** de Mux | Tiene que estar en el mismo entorno que el token de Railway |
| Qué eventos envía | **Todos** los del entorno, sin filtro | Llegan más de 30 tipos. El código ignora los que no le interesan |
| Cómo firma | Cabecera `Mux-Signature: t=<hora>,v1=<firma>` | Así sabemos que el aviso viene de Mux (ver 10.5.2) |
| Margen de hora | Sus librerías aceptan **5 minutos** | Rechazamos avisos con más de 5 minutos de diferencia |
| Qué es "recibido" | Cualquier respuesta **2xx** en menos de **5 segundos** | Respondemos **204** |
| Si no es 2xx | **Reintenta durante 24 horas** | Si algo falla de forma pasajera, el aviso no se pierde |
| Duplicados y orden | El mismo aviso puede llegar **repetido** y el orden **no está garantizado** | No nos fiamos del contenido del aviso (ver 10.5.3) |
| Eventos de prueba | La documentación no menciona enviarlos desde el panel | La prueba real es subir un vídeo de verdad (ver 10.18) |

#### 10.5.2 La firma: cómo sabemos que el aviso viene de Mux

La dirección `/webhooks/mux` es pública: **cualquiera** puede enviarle un `POST`. Sin comprobación, un desconocido podría enviar "el vídeo 7 está listo" o "borrado".

Mux y nosotros compartimos un **secreto** (el *Signing Secret* del webhook, que guardamos en `MUX_WEBHOOK_SECRET`). Con cada aviso, Mux calcula una **firma HMAC-SHA256**:

- **HMAC-SHA256** es una "huella" de 64 caracteres que se calcula con un texto y un secreto. Si cambia una sola letra del texto o del secreto, la huella sale completamente distinta. Y sin el secreto, es imposible calcularla.
- El texto que firma Mux es `<hora>.<cuerpo del aviso tal cual>`.

Un ejemplo calculado con los datos de los tests (secreto `test-webhook-secret`):

| Parte | Valor |
|---|---|
| Hora (`t`), en segundos desde 1970 | `1800000000` (15 de enero de 2027, 08:00 UTC) |
| Cuerpo | `{"type": "video.asset.ready", "data": {"id": "as1", "upload_id": "up1"}}` |
| Texto que se firma | `1800000000.{"type": "video.asset.ready", "data": {"id": "as1", "upload_id": "up1"}}` |
| Firma (`v1`) | `4a2e6bcf139ae1ccb5f93deaec3a4f50574db5592a2e214a43fc4982a44ba53b` |
| Cabecera que llega | `Mux-Signature: t=1800000000,v1=4a2e6bcf…a53b` |

Nuestro backend hace el mismo cálculo con su copia del secreto y compara:

| Caso | Resultado de la comparación | Respuesta |
|---|---|---|
| El aviso viene de Mux | Las firmas coinciden | Se procesa |
| Un desconocido sin el secreto | Su firma no coincide (o no hay cabecera) | **400** |
| Alguien copia un aviso auténtico y cambia `as1` por otro id | El cuerpo ha cambiado, así que la firma ya no coincide | **400** |
| Alguien guarda un aviso auténtico y lo reenvía al día siguiente | La hora `t` tiene más de 5 minutos | **400** |

#### 10.5.3 El aviso es solo un "timbre"

Como los avisos pueden llegar repetidos o desordenados, el backend **no usa el estado que trae el aviso**. Solo mira **de qué vídeo** habla y, después, **pregunta a Mux** su estado real con la misma función del paso 5 (`_sync_with_provider`, [service.py:162](../src/vimeo_backend/videos/service.py#L162)).

Es como un timbre: no importa cuántas veces suene ni en qué orden. Cada vez que suena, se abre la puerta y se mira quién hay.

Ejemplo con el vídeo 7: Mux envía `video.asset.created` y `video.asset.ready` casi a la vez, y llegan **al revés**.

| Orden de llegada | Si nos fiáramos del aviso | Como lo hacemos (preguntando a Mux) |
|---|---|---|
| 1.º `video.asset.ready` | `ready` | Mux dice `ready` → `ready` |
| 2.º `video.asset.created` | Vuelve a `processing` ❌ (y se quedaría así) | Mux dice `ready` → sigue en `ready` ✅ |

#### 10.5.4 Qué eventos usamos

| Evento | Qué significa | Ids que trae en `data` |
|---|---|---|
| `video.upload.asset_created` | La subida terminó y Mux creó el vídeo | `id` = subida (`up1`), `asset_id` = vídeo (`as1`) |
| `video.upload.errored` | La subida falló | `id` = subida |
| `video.upload.cancelled` | La subida se canceló | `id` = subida |
| `video.asset.created` | El vídeo existe y se está procesando | `id` = vídeo (`as1`), `upload_id` = subida (`up1`) |
| `video.asset.ready` | El vídeo está listo para reproducirse | Igual |
| `video.asset.errored` | Mux no pudo procesar el vídeo | Igual |
| `video.asset.deleted` | El vídeo se borró en Mux | Igual |
| Cualquier otro (por ejemplo `video.asset.track.ready`, `video.upload.created`) | No cambia nada que nos importe | Se ignora: **204** sin hacer nada |

Un aviso real tiene más campos (fechas, entorno, etc.). Este es un resumen con lo que usamos:

```json
{
  "type": "video.asset.ready",
  "object": {"type": "asset", "id": "as1"},
  "data": {"id": "as1", "upload_id": "up1", "status": "ready", "playback_ids": [{"id": "pb1"}]}
}
```

#### 10.5.5 Qué responde el backend en cada caso

| Caso | Respuesta | Por qué esa respuesta |
|---|---|---|
| Railway no tiene `MUX_WEBHOOK_SECRET`, o la tiene vacía | **503** "Webhook is not configured" y un aviso en el log | No es 2xx, así que Mux **reintenta** durante 24 h. En cuanto se pone el secreto, los reintentos funcionan y no se pierde ningún aviso |
| Sin cabecera `Mux-Signature`, firma falsa o caducada | **400** "Invalid webhook signature" | Viene de alguien que no es Mux. No se toca nada |
| Firma buena, pero el cuerpo no es JSON | **204** | Es de Mux y repetirlo no lo arreglaría. Con un error, Mux reintentaría 24 h para nada |
| Firma buena, evento que no nos interesa | **204** | Igual |
| Firma buena, vídeo que no está en nuestra base de datos (por ejemplo, uno subido a mano en el panel de Mux) | **204** | Igual |
| Firma buena y vídeo encontrado | **204**, después de preguntar a Mux y guardar | Todo bien |
| Firma buena, pero Mux no responde al preguntarle | **502** "Video platform is not available" | Es pasajero: queremos que Mux **reintente** más tarde |

---

### 10.6 Archivos nuevos y modificados

| Archivo | Cambio | Qué hace |
|---|---|---|
| `src/vimeo_backend/core/config.py` | CAMBIA (L5 y L19) | Nueva variable `MUX_WEBHOOK_SECRET` |
| `src/vimeo_backend/videos/providers/mux_webhook.py` | **NUEVO** | Comprobar la firma (con un error con nombre propio si falla) y sacar los ids del aviso |
| `src/vimeo_backend/videos/providers/mux.py` | CAMBIA (L49-51) | Si el asset ya no existe en Mux, el estado es `error` |
| `src/vimeo_backend/videos/service.py` | CAMBIA (L4 y L66-85) | Nueva función `sync_from_webhook` |
| `src/vimeo_backend/videos/router.py` | CAMBIA (L1, L5, L8, L11, L27, L32-33 y L124-152) | Nueva ruta `POST /webhooks/mux` |
| `src/vimeo_backend/main.py` | CAMBIA (L18 y L41) | Registra la ruta nueva |
| `.env.example` | CAMBIA (L12-13) | Documenta `MUX_WEBHOOK_SECRET` |
| `.gitignore` | CAMBIA (L12-13) | Deja subir `.vscode/tasks.json` |
| `.vscode/tasks.json` | **NUEVO en git** | La tarea de VS Code (Ruff + tests) |
| `.github/workflows/ci.yml` | **NUEVO** | El CI de GitHub Actions |
| `tests/test_mux_webhook.py` | **NUEVO** | 24 tests de la firma y de los eventos |
| `tests/test_config.py`, `tests/test_mux_provider.py`, `tests/test_video_service.py`, `tests/test_videos.py` | CAMBIAN | 15 tests nuevos |

No hay cambios en la base de datos: el webhook usa las columnas que ya existían.

> Después de publicar el paso 6 se hicieron dos cambios más en estos mismos archivos: el arreglo del secreto vacío (paso 6.5) y la reorganización de la comprobación de la firma (paso 6.6). Se cuentan en 10.21. Los bloques de código de esta sección ya muestran la versión final.

---

### 10.7 `src/vimeo_backend/core/config.py` — el secreto del webhook (CAMBIA)

Archivo `src/vimeo_backend/core/config.py`, líneas 5 y 9-23:

```python
5 from pydantic import Field, SecretStr
```

```python
9  class Settings(BaseSettings):
10     model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
11
12     database_url: str
13     log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
14     video_provider: Literal["mux"] = "mux"
15     video_upload_cors_origin: str = "*"
16     mux_token_id: str | None = None
17     mux_token_secret: str | None = None
18     mux_test_mode: bool = False
19     mux_webhook_secret: SecretStr | None = None
20     supabase_url: str = Field(pattern=r"^https://[^/\s]+$")
21     admin_user_id: UUID
22     admin_require_mfa: bool = True
23
```

Solo se explican las líneas nuevas (el resto está en 5.6, 8.7 y 9.6).

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 5 | Añade `SecretStr` a lo que se trae de Pydantic. | Sin él, la línea 19 fallaría al cargar el archivo (`NameError`) y la app no arrancaría. |
| 19 | `mux_webhook_secret`: lee la variable `MUX_WEBHOOK_SECRET`. `SecretStr` es un texto "con candado": si se imprime la configuración, sale `**********` en vez del valor. Para leerlo de verdad hay que pedirlo a propósito con `.get_secret_value()` (ver 10.8, líneas 23 y 25). `\| None = None` la hace **opcional**. | **Por qué `SecretStr`:** si un día alguien escribe la configuración en un log, el secreto no aparece. Con un `str` normal, saldría entero en Railway. **Por qué opcional:** en local no hay webhook (Mux no puede llegar a `127.0.0.1`), y los tests de GitHub no tienen secretos. Si fuera obligatoria, la app no arrancaría sin ella. Sin secreto, la ruta responde 503 (ver 10.5.5). |

Ejemplo:

| `MUX_WEBHOOK_SECRET` en el `.env` o en Railway | `settings.mux_webhook_secret` | Al imprimirlo | `POST /webhooks/mux` |
|---|---|---|---|
| (la línea no está) | `None` | `None` | 503 |
| `MUX_WEBHOOK_SECRET=` (la línea está, pero vacía) | `SecretStr('')`, **no** `None` | `SecretStr('')` | 503, igual que sin la línea (ver 10.8, línea 23) |
| `whsec-ejemplo` | `SecretStr` | `SecretStr('**********')` | Comprueba la firma |

> ⚠️ **Para Pydantic, la línea vacía no es lo mismo que no tenerla.** Solo pone `None` si la variable no existe. Con `MUX_WEBHOOK_SECRET=` vacía, el secreto es un texto vacío. Por eso `verify_signature` trata los dos casos igual: sin secreto o con el secreto vacío, "no configurado" (ver 10.8, línea 23). Al principio solo se miraba el `None`, y con la línea vacía se comprobaba la firma con un secreto vacío, que cualquiera puede calcular. Se arregló en el paso 6.5 (ver 10.21).

---

### 10.8 `src/vimeo_backend/videos/providers/mux_webhook.py` — firma y eventos (NUEVO)

Va en la carpeta `providers/` porque es **específico de Mux**: la cabecera `Mux-Signature` y los nombres de los eventos son de Mux. El día que llegue Vimeo, tendrá su propio archivo con su forma de firmar.

Archivo `src/vimeo_backend/videos/providers/mux_webhook.py`, completo:

```python
1  import hashlib
2  import hmac
3  import time
4  from typing import Any
5
6  from pydantic import SecretStr
7
8  SIGNATURE_TOLERANCE_SECONDS = 300
9  ASSET_EVENTS = {"video.asset.created", "video.asset.ready", "video.asset.errored", "video.asset.deleted"}
10 UPLOAD_EVENTS = {"video.upload.asset_created", "video.upload.errored", "video.upload.cancelled"}
11
12
13 class WebhookNotConfiguredError(Exception):
14     """The webhook secret is missing or empty, so no signature can be trusted."""
15
16
17 class InvalidWebhookSignatureError(Exception):
18     """The Mux-Signature header is missing, malformed, too old or does not match."""
19
20
21 def verify_signature(body: bytes, header: str | None, secret: SecretStr | None, now: float | None = None) -> None:
22     """Raise unless the Mux-Signature header is valid for this body and webhook secret."""
23     if secret is None or not secret.get_secret_value():
24         raise WebhookNotConfiguredError
25     if not _signature_matches(body, header, secret.get_secret_value(), now):
26         raise InvalidWebhookSignatureError
27
28
29 def _signature_matches(body: bytes, header: str | None, secret: str, now: float | None) -> bool:
30     """Check the Mux-Signature header: an HMAC-SHA256 of "<timestamp>.<raw body>" made with the webhook secret."""
31     if not header:
32         return False
33
34     timestamp = ""
35     signatures: list[str] = []
36     for part in header.split(","):
37         key, _, value = part.strip().partition("=")
38         if key == "t":
39             timestamp = value
40         elif key == "v1":
41             signatures.append(value)
42     if not (timestamp.isascii() and timestamp.isdigit()) or not signatures:
43         return False
44
45     current_time = time.time() if now is None else now
46     if abs(current_time - int(timestamp)) > SIGNATURE_TOLERANCE_SECONDS:
47         return False
48
49     expected = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
50     return any(hmac.compare_digest(expected.encode(), signature.encode()) for signature in signatures)
51
52
53 def extract_video_ids(event: Any) -> tuple[str | None, str | None] | None:
54     """Return (upload id, asset id) of the video an event is about, or None if the event does not matter to us."""
55     if not isinstance(event, dict) or not isinstance(event.get("data"), dict):
56         return None
57     data = event["data"]
58     if event.get("type") in ASSET_EVENTS:
59         return _text_or_none(data.get("upload_id")), _text_or_none(data.get("id"))
60     if event.get("type") in UPLOAD_EVENTS:
61         return _text_or_none(data.get("id")), _text_or_none(data.get("asset_id"))
62     return None
63
64
65 def _text_or_none(value: object) -> str | None:
66     return value if isinstance(value, str) and value else None
```

#### Líneas 1-10: herramientas y constantes

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 1-2 | `hashlib` (la receta SHA-256) y `hmac` (firmar con un secreto y comparar firmas). | Vienen con Python: no hay que instalar nada. |
| 3 | `time`, para saber la hora actual. | Hace falta para el margen de 5 minutos. |
| 4 | `Any`: "cualquier tipo". | El aviso viene de fuera y puede traer cualquier cosa (ver línea 53). |
| 6 | `SecretStr`, el texto "con candado" de Pydantic (ver 10.7). | `verify_signature` recibe el secreto tal como está en la configuración. Pydantic ya es parte del proyecto: no se instala nada. |
| 8 | `SIGNATURE_TOLERANCE_SECONDS = 300`: 5 minutos. | Es el margen que usan las librerías oficiales de Mux. Con un margen enorme, un aviso robado se podría reenviar días después. Con uno muy pequeño, una pequeña diferencia de reloj entre Mux y Railway haría rechazar avisos buenos. |
| 9 | `ASSET_EVENTS`: los 4 eventos de vídeo (*asset*) que nos importan. | Es un `set` (conjunto): preguntar "¿está este evento?" es directo. Si no se listaran, no se sabría qué avisos ignorar. |
| 10 | `UPLOAD_EVENTS`: los 3 eventos de subida que nos importan. | Van aparte porque en ellos los ids vienen en otros campos (ver líneas 58-61). |

#### Líneas 13-18: los dos errores con nombre propio

| Línea | Qué es | Por qué así y qué pasaría si no |
|---|---|---|
| 13-14 | `WebhookNotConfiguredError`: no hay secreto, o está vacío. | Es el mismo patrón que el resto del proyecto: la comprobación lanza un error con nombre propio y la ruta lo traduce a un código HTTP (aquí, 503; ver 10.11). Igual que `VideoNotFoundError` en `service.py` (ver 8.14). |
| 17-18 | `InvalidWebhookSignatureError`: la firma falta, está mal formada, ha caducado o no coincide. | Con dos errores distintos, la ruta puede responder 503 o 400. Con uno solo no podría distinguirlos. |

Son clases vacías, con solo su explicación: el texto que ve quien llama lo pone la ruta, con sus constantes (ver 10.11, líneas 32-33).

#### Líneas 21-26: `verify_signature`, la puerta de entrada

Recibe el cuerpo **tal cual llegó** (`bytes`), la cabecera `Mux-Signature` (o `None` si no vino), el secreto de la configuración (`SecretStr` o `None`) y, solo en los tests, una hora fija (`now`). **No devuelve nada:** si todo está bien, termina sin más; si algo falla, lanza uno de los dos errores.

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 23-24 | Si no hay secreto (`None`) o está vacío → `WebhookNotConfiguredError`. | **Va primero:** sin secreto no tiene sentido mirar la firma. **El orden `None` → vacío importa:** si el secreto es `None`, Python no evalúa lo que va después del `or`; al revés, `None.get_secret_value()` daría error. **Sin la parte "vacío"**, un `.env` con `MUX_WEBHOOK_SECRET=` comprobaría las firmas con un secreto vacío, que cualquiera puede calcular (ver 10.7). |
| 25-26 | Saca el secreto en claro, a propósito, y se lo pasa a `_signature_matches`. Si la firma no es buena → `InvalidWebhookSignatureError`. | El secreto sigue "con candado" hasta este momento: ni la ruta ni nadie más lo ve en claro. |

#### Líneas 29-50: `_signature_matches`, el cálculo de la firma

Es el cálculo de siempre. Recibe el secreto ya en texto y devuelve `True` o `False`. El `_` del principio del nombre indica que solo se usa dentro de este archivo (la llama la línea 25), igual que `_text_or_none`.

Siguiendo el ejemplo de 10.5.2 con la cabecera `t=1800000000,v1=4a2e…a53b`:

| Línea | Qué hace | Con el ejemplo | Por qué así y qué pasaría si no |
|---|---|---|---|
| 31-32 | Sin cabecera (o vacía) → `False`. | Hay cabecera: sigue. | Una petición de un desconocido sin firma se rechaza antes de hacer nada más. |
| 34-35 | Prepara dónde guardar la hora (`timestamp`) y la lista de firmas. | `""` y `[]` | Es una **lista** porque la cabecera podría traer varias firmas `v1`. |
| 36 | Parte la cabecera por las comas. | `["t=1800000000", "v1=4a2e…a53b"]` | |
| 37 | En cada trozo, quita espacios (`strip`) y lo parte por el **primer** `=` (`partition`). | `key="t"`, `value="1800000000"` | `partition` nunca falla: si no hay `=`, `value` queda vacío. Con `split("=")` y un trozo sin `=`, el programa daría error y respondería 500. |
| 38-41 | Si la clave es `t`, guarda la hora. Si es `v1`, añade la firma a la lista. Cualquier otra se ignora. | `timestamp="1800000000"`, `signatures=["4a2e…a53b"]` | Ignorar claves desconocidas permite que Mux añada otras en el futuro (por ejemplo, un `v2`) sin rompernos. |
| 42-43 | La hora tiene que ser **solo cifras normales (0-9)** y tiene que haber al menos una firma. Si no → `False`. | Cumple. | `isdigit()` solo acepta también cifras "raras" como `²` o `٣`, con las que `int()` (línea 46) daría error y la respuesta sería 500. Por eso se pide además `isascii()`. |
| 45 | La hora actual: la real o, en los tests, la fija. | En el test, `1800000000`. | Con una hora fija, los tests dan siempre el mismo resultado, sea cual sea el día en que se ejecuten. |
| 46-47 | Si la diferencia entre la hora del aviso y la actual es de más de 300 segundos (hacia atrás **o hacia delante**: `abs`) → `False`. | Diferencia 0: sigue. | Sin esto, un aviso auténtico robado se podría reenviar para siempre (ataque de **repetición**). |
| 49 | Calcula la firma que **debería** traer: HMAC-SHA256 de `hora.cuerpo` con nuestro secreto, en hexadecimal. | `4a2e6bcf…a53b` | Se usa el cuerpo **original en bytes**. Si se usara el JSON ya leído y vuelto a escribir, cambiarían espacios u orden y la firma nunca coincidiría. |
| 50 | `True` si **alguna** de las firmas recibidas coincide. La comparación es con `hmac.compare_digest` y en bytes (`.encode()`). | Coincide → `True`. | **`compare_digest`** tarda lo mismo acierte o falle. Un `==` normal se para en el primer carácter distinto, y midiendo tiempos un atacante podría adivinar la firma carácter a carácter (ataque de **tiempo**). **En bytes** porque `compare_digest` da error con textos que llevan caracteres no ingleses, como `ñ` (respondería 500); en bytes, simplemente no coinciden. |

Resumen de lo que hace `verify_signature` en cada caso:

| Secreto | Cabecera | Resultado |
|---|---|---|
| `None` o vacío | Cualquiera, incluso una firmada con el secreto vacío | `WebhookNotConfiguredError` |
| `test-webhook-secret` | Ninguna, mal formada, caducada o con otra firma | `InvalidWebhookSignatureError` |
| `test-webhook-secret` | `t=…,v1=…` correcta | Nada: la firma es buena |

#### Líneas 53-62: `extract_video_ids`, de qué vídeo habla el aviso

Devuelve una pareja `(id de la subida, id del asset)`, o `None` si el aviso no nos interesa.

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 53 | Recibe `Any`, no un diccionario. | El aviso es JSON de fuera: podría ser una lista, un texto o un número. La función tiene que aguantar cualquier cosa sin romperse. |
| 55-56 | Si el aviso no es un diccionario, o no tiene `data` o `data` no es un diccionario → `None`. | Sin esto, `event["data"]` o `data.get(...)` darían error (500) con un aviso raro, y Mux reintentaría 24 horas. |
| 58-59 | Evento de asset: la subida está en `data.upload_id` y el asset en `data.id`. | El orden de la respuesta es siempre **(subida, asset)**, venga de donde venga. |
| 60-61 | Evento de subida: la subida está en `data.id` y el asset en `data.asset_id`. | Mismos nombres, distinto significado: por eso hay dos ramas. Si se usara `data.id` como asset en un evento de subida, se buscaría el vídeo por un id equivocado. |
| 62 | Cualquier otro tipo de evento → `None`. | La ruta responderá 204 sin hacer nada. |
| 65-66 | `_text_or_none`: devuelve el valor solo si es un texto con algo dentro. Si no, `None`. | Si Mux enviara un número, una lista o `""`, no se usaría para buscar en la base de datos. |

Ejemplos (los mismos que comprueban los tests de 10.16):

| Aviso que llega | Resultado |
|---|---|
| `{"type": "video.asset.ready", "data": {"id": "as1", "upload_id": "up1"}}` | `("up1", "as1")` |
| `{"type": "video.upload.asset_created", "data": {"id": "up1", "asset_id": "as1"}}` | `("up1", "as1")` |
| `{"type": "video.upload.cancelled", "data": {"id": "up1", "asset_id": 5}}` | `("up1", None)`: el `5` no es un texto |
| `{"type": "video.asset.track.ready", "data": {"id": "track1"}}` | `None`: evento que no usamos |
| `{"type": "video.asset.ready"}` (sin `data`) | `None` |
| `["video.asset.ready"]` (una lista) | `None` |

---

### 10.9 `src/vimeo_backend/videos/providers/mux.py` — asset borrado (CAMBIA)

Archivo `src/vimeo_backend/videos/providers/mux.py`, líneas 38-52 (`get_state`, explicado en 8.11):

```python
38     async def get_state(self, upload_id: str | None, video_id: str | None) -> ProviderVideoState:
39         if video_id is None:
40             if upload_id is None:
41                 raise VideoProviderError("Mux needs an upload id or an asset id")
42             upload = await self._request("GET", f"/video/v1/uploads/{upload_id}")
43             if upload["status"] in UPLOAD_FAILED_STATUSES:
44                 return ProviderVideoState(status=VideoStatus.ERROR)
45             if upload["status"] != "asset_created":
46                 return ProviderVideoState(status=VideoStatus.UPLOADING)
47             video_id = upload["asset_id"]
48
49         asset = await self._request("GET", f"/video/v1/assets/{video_id}", allow_not_found=True)
50         if not asset:
51             return ProviderVideoState(status=VideoStatus.ERROR, video_id=video_id)
52         return _asset_to_state(asset)
```

Antes, la línea 49 era `asset = await self._request("GET", f"/video/v1/assets/{video_id}")` y después venía directamente `return _asset_to_state(asset)`.

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 49 | Pregunta a Mux por el asset, ahora con `allow_not_found=True`: si Mux responde **404**, `_request` devuelve `{}` en vez de lanzar un error (ver la línea 68 del mismo archivo). | Es el caso del evento `video.asset.deleted`: el webhook pregunta por un asset que ya no existe. **Sin este cambio**, el 404 sería un error de la plataforma, la ruta respondería 502 y Mux reintentaría durante 24 horas un aviso que nunca podrá ir bien. |
| 50-51 | Si la respuesta está vacía (el asset no existe), el estado es `error`. Se mantiene el `video_id`. | Es lo que mejor describe la realidad: el vídeo ya no se puede reproducir. Como `GET /videos` solo muestra los `ready` y publicados (ver 8.14), deja de salir al público. |
| 52 | Si existe, como antes: convierte la respuesta de Mux en nuestro estado. | |

| Mux responde a `GET /video/v1/assets/as1` | Antes del paso 6 | Ahora |
|---|---|---|
| 200, `status: "ready"` | `ready` | `ready` |
| **404** (asset borrado) | Error de la plataforma → 502 | `error` |
| 500 o sin conexión | Error de la plataforma → 502 | Igual: error de la plataforma → 502 |

> ⚠️ **Fácil de equivocar al copiar:** la línea 52 va **fuera** del `if` (4 espacios menos que la 51). Si se mete dentro, para un asset que sí existe la función no devuelve nada (`None`) y falla cualquier consulta de estado, también la del paso 5.

---

### 10.10 `src/vimeo_backend/videos/service.py` — `sync_from_webhook` (CAMBIA)

Archivo `src/vimeo_backend/videos/service.py`, línea 4 y líneas 66-85:

```python
4 from sqlalchemy import or_, select
```

```python
66 async def sync_from_webhook(
67     session: AsyncSession, provider: VideoProvider, upload_id: str | None, video_id: str | None
68 ) -> Video | None:
69     """Update the video a platform notification is about, asking the platform for its real state."""
70     conditions = []
71     if video_id is not None:
72         conditions.append(Video.provider_video_id == video_id)
73     if upload_id is not None:
74         conditions.append(Video.provider_upload_id == upload_id)
75     if not conditions:
76         return None
77
78     query = select(Video).where(Video.provider == provider.name, or_(*conditions)).with_for_update()
79     video = (await session.scalars(query)).first()
80     if video is None:
81         return None
82
83     await _sync_with_provider(video, provider)
84     await session.commit()
85     return video
```

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 4 | Añade `or_`, el "o" de las consultas de SQLAlchemy. | Se usa en la línea 78. |
| 66-68 | Recibe la sesión de la base de datos, la plataforma y los dos ids que sacó `extract_video_ids` (cualquiera puede ser `None`). Devuelve el vídeo actualizado, o `None` si no hay nada que hacer. | Devolver `None` en vez de lanzar un error es a propósito: un vídeo desconocido **no** es un error (ver 10.5.5). |
| 70-74 | Monta las condiciones de búsqueda **solo con los ids que hay**. | Si se buscara `provider_video_id = NULL`, SQL no encontraría nada (en SQL, `NULL` nunca es igual a nada) o, peor, podría dar resultados raros. Así solo se busca por lo que se sabe. |
| 75-76 | Sin ningún id → `None`, sin consultar la base de datos. | Evita una consulta inútil. |
| 78 | La consulta: vídeos de **esta plataforma** (`provider = 'mux'`) cuyo id de asset **o** id de subida coincida. `.with_for_update()` **bloquea la fila** hasta el `commit`. | **Por qué los dos ids:** en el primer aviso (`video.upload.asset_created`) la fila aún no tiene `provider_video_id`; solo se puede encontrar por `up1`. **Por qué `provider = 'mux'`:** cuando haya vídeos de Vimeo, un id de Vimeo nunca se confundirá con uno de Mux. **Por qué el bloqueo:** Mux envía varios avisos casi a la vez. Sin bloqueo, dos podrían leer la fila a la vez, preguntar a Mux en momentos distintos y el más lento podría guardar un estado más viejo encima del más nuevo. Con el bloqueo, el segundo espera a que termine el primero y luego pregunta a Mux, que ya da el estado más reciente. |
| 79 | Coge el primer resultado (o `None`). | Las dos columnas son únicas en la base de datos (ver 4.4), así que como mucho hay uno. |
| 80-81 | No está en nuestra base de datos → `None`. | Por ejemplo, un vídeo subido a mano en el panel de Mux. |
| 83 | **Pregunta a Mux** el estado real y lo copia en el vídeo, con la misma función del paso 5. | Es el "timbre" de 10.5.3. Reutilizar `_sync_with_provider` hace que el webhook, la opción A y la opción B guarden los datos exactamente igual. |
| 84 | Guarda en la base de datos (y suelta el bloqueo). | |
| 85 | Devuelve el vídeo. | Lo usan los tests para comprobar el resultado. La ruta no lo necesita. |

**Diferencia con `refresh_status` (líneas 54-63):** `refresh_status` no pregunta a Mux si el vídeo ya está en un estado final (`ready` o `error`, línea 57). `sync_from_webhook` **pregunta siempre**. Si Mux avisa de algo, es que algo ha cambiado, aunque el vídeo esté `ready`: por ejemplo, que lo han borrado.

Ejemplo con el vídeo 7:

| Aviso | `upload_id`, `video_id` | Condición de la consulta | ¿Lo encuentra? | Qué guarda |
|---|---|---|---|---|
| `video.upload.asset_created` | `up1`, `as1` | `provider_video_id = 'as1' OR provider_upload_id = 'up1'` | Sí, por `up1` (aún no tiene `as1`) | `processing` y `provider_video_id = as1` |
| `video.asset.ready` | `up1`, `as1` | La misma | Sí, por los dos | `ready`, `pb1`, duración, miniatura |
| `video.asset.deleted` | `up1`, `as1` | La misma | Sí | `error` |
| Un asset `as9` subido a mano en Mux | `None`, `as9` | `provider_video_id = 'as9'` | No → `None` | Nada |

---

### 10.11 `src/vimeo_backend/videos/router.py` — la ruta `POST /webhooks/mux` (CAMBIA)

Archivo `src/vimeo_backend/videos/router.py`, líneas 1-12:

```python
1  import json
2  import logging
3  from typing import Annotated
4
5  from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
6
7  from vimeo_backend.auth.dependencies import require_admin
8  from vimeo_backend.core.config import Settings, get_settings
9  from vimeo_backend.db.session import SessionDep
10 from vimeo_backend.videos import service
11 from vimeo_backend.videos.providers import mux_webhook
12 from vimeo_backend.videos.providers.base import VideoProviderError
```

| Línea | Qué hace | Por qué |
|---|---|---|
| 1 | Nuevo: `json`, para leer el cuerpo del aviso. | La ruta lee el cuerpo a mano (ver la línea 141). |
| 5 | Nuevo: `Request`, la petición completa. | Hace falta para leer el cuerpo en bytes y la cabecera `Mux-Signature`. |
| 8 | Nuevo: `Settings` y `get_settings`, para leer el secreto. | |
| 11 | Nuevo: el módulo `mux_webhook` de 10.8. | |

Archivo `src/vimeo_backend/videos/router.py`, líneas 25-33:

```python
25 public_router = APIRouter(prefix="/videos", tags=["Videos"])
26 admin_router = APIRouter(prefix="/admin/videos", tags=["Admin Videos"], dependencies=[Depends(require_admin)])
27 webhook_router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
28
29 PROVIDER_UNAVAILABLE = "Video platform is not available"
30 VIDEO_NOT_FOUND = "Video not found"
31 PROVIDER_MISMATCH = "Video belongs to another platform"
32 WEBHOOK_NOT_CONFIGURED = "Webhook is not configured"
33 INVALID_SIGNATURE = "Invalid webhook signature"
```

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 27 | Un grupo de rutas nuevo con el prefijo `/webhooks` y su propia etiqueta en `/docs`. **Sin** `require_admin`. | Mux no tiene el token del administrador: su "identificación" es la firma. Si estuviera en `admin_router`, todas las llamadas de Mux recibirían 401. |
| 32-33 | Los dos mensajes nuevos de error. | Están en constantes, como los demás, para que los tests comparen exactamente el mismo texto. |

Archivo `src/vimeo_backend/videos/router.py`, líneas 124-152:

```python
124 @webhook_router.post("/mux", status_code=status.HTTP_204_NO_CONTENT)
125 async def receive_mux_webhook(
126     request: Request,
127     session: SessionDep,
128     provider: VideoProviderDep,
129     settings: Annotated[Settings, Depends(get_settings)],
130 ) -> None:
131     body = await request.body()
132     try:
133         mux_webhook.verify_signature(body, request.headers.get("Mux-Signature"), settings.mux_webhook_secret)
134     except mux_webhook.WebhookNotConfiguredError:
135         logger.warning("Mux webhook received but MUX_WEBHOOK_SECRET is not set")
136         raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, WEBHOOK_NOT_CONFIGURED) from None
137     except mux_webhook.InvalidWebhookSignatureError:
138         raise HTTPException(status.HTTP_400_BAD_REQUEST, INVALID_SIGNATURE) from None
139
140     try:
141         event = json.loads(body)
142     except ValueError:
143         return
144     video_ids = mux_webhook.extract_video_ids(event)
145     if video_ids is None:
146         return
147
148     upload_id, video_id = video_ids
149     try:
150         await service.sync_from_webhook(session, provider, upload_id, video_id)
151     except VideoProviderError as error:
152         raise _provider_unavailable(error) from None
```

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 124 | Ruta `POST /webhooks/mux`. Si todo va bien, responde **204** (sin cuerpo). | Mux solo necesita un 2xx. **Ojo:** es `HTTP_204_NO_CONTENT`. Con una errata (por ejemplo `HTTP_2024_NO_CONTENT`), Python no puede cargar el archivo y la app entera no arranca (ver 10.19). |
| 126 | `request`: la petición tal cual. | Para leer el cuerpo en bytes (línea 131) y la cabecera (línea 133). Si se declarara un modelo de Pydantic, FastAPI leería y transformaría el JSON, y se perderían los bytes exactos que firmó Mux. |
| 127-128 | La sesión de la base de datos y la plataforma de vídeo, como en las demás rutas. | |
| 129 | La configuración, pedida como **dependencia**. | Así los tests pueden poner una configuración con o sin secreto (`dependency_overrides`, ver 10.16). |
| 131 | Lee el cuerpo en **bytes**. | Es lo que firmó Mux (ver 10.8, línea 49). |
| 132-133 | Pide a `verify_signature` (10.8) que compruebe el secreto y la firma. Le pasa el secreto tal cual está en la configuración (`SecretStr` o `None`). | La ruta no saca el secreto en claro: eso lo hace `verify_signature` solo cuando lo necesita. Se comprueba **antes** de leer el JSON: de un desconocido no se procesa nada, ni siquiera su contenido. |
| 134-136 | Error "no configurado" (sin secreto o vacío): escribe un aviso en el log y responde **503**. | **503 y no 204:** Mux reintenta y no se pierde nada mientras se configura. **El log:** sin él, el problema solo se vería en el panel de Mux. En Railway sale como `WARNING ... MUX_WEBHOOK_SECRET is not set` (ver 10.3). |
| 137-138 | Error de firma → **400**. | Un desconocido no puede cambiar nada. |
| 136 y 138 | `from None`, como en el resto del router. | Sin él, el error de la respuesta llevaría pegado el error interno ("During handling of the above exception…"), que solo es ruido. |
| 140-143 | Lee el JSON. Si no es JSON válido, termina con 204. | `ValueError` es el error de `json.loads` con un texto que no es JSON. Viene de Mux (la firma es buena) y reintentarlo no lo arreglaría. Sin el `try`, la respuesta sería 500 y Mux reintentaría 24 horas. |
| 144-146 | Saca los ids. Si el evento no interesa → 204. | |
| 148 | Separa la pareja en dos variables. | `video_id` aquí es el id del **asset** de Mux, no nuestro id. |
| 149-150 | Actualiza el vídeo (ver 10.10). | |
| 151-152 | Si Mux no responde al preguntarle → **502** y log, con la misma función que el resto de rutas (`_provider_unavailable`, línea 36). | 502 no es 2xx, así que Mux **reintentará**: cuando Mux vuelva a responder, el vídeo se actualizará. |

> **El patrón de las líneas 132-138** es el mismo de todas las rutas del proyecto: la comprobación vive fuera de la ruta y lanza errores con nombre propio, y la ruta solo los traduce a HTTP con `try/except`. Por ejemplo, `CatalogItemInUseError` → 409 en el catálogo (ver 7.7 y 7.8) o `VideoNotFoundError` → 404 en los vídeos. Al principio, esta ruta comprobaba el secreto y la firma con `if`; se cambió en el paso 6.6 (ver 10.21).

Recorrido con el aviso `video.asset.ready` del vídeo 7 (Railway con secreto):

| Línea | Qué pasa |
|---|---|
| 131 | Lee el cuerpo. |
| 133 | Hay secreto y la cabecera `t=…,v1=…` es válida: `verify_signature` no lanza nada y sigue. |
| 141 | `event = {"type": "video.asset.ready", "data": {"id": "as1", "upload_id": "up1", …}}` |
| 144 | `video_ids = ("up1", "as1")` |
| 150 | `sync_from_webhook(..., "up1", "as1")` → pregunta a Mux → guarda `ready` |
| — | Responde **204** |

---

### 10.12 `src/vimeo_backend/main.py` — registrar la ruta (CAMBIA)

Archivo `src/vimeo_backend/main.py`, líneas 15-18 y 36-41:

```python
15 from vimeo_backend.videos.providers.factory import open_video_provider
16 from vimeo_backend.videos.router import admin_router as videos_admin_router
17 from vimeo_backend.videos.router import public_router as videos_public_router
18 from vimeo_backend.videos.router import webhook_router as videos_webhook_router
```

```python
36 app.include_router(auth_router)
37 app.include_router(catalog_public_router)
38 app.include_router(catalog_admin_router)
39 app.include_router(videos_public_router)
40 app.include_router(videos_admin_router)
41 app.include_router(videos_webhook_router)
```

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 18 | Trae el grupo `webhook_router` con el nombre `videos_webhook_router`. | El nombre largo sigue el de las líneas 16-17 y evita confundirlo con otros grupos de rutas. |
| 41 | Registra el grupo en la app. | Sin esta línea, la ruta existiría en el código pero la app no la conocería: Mux recibiría **404**. |

Con la app arrancada, en `/docs` aparece el grupo nuevo **Webhooks** con `POST /webhooks/mux`, y **sin candado**.

---

### 10.13 `.env.example` — la variable nueva (CAMBIA)

Archivo `.env.example`, líneas 10-15:

```bash
10 # true = Mux test assets (free, max 10 s, deleted after 24 h)
11 MUX_TEST_MODE=false
12 # Signing secret of the Mux webhook (Settings → Webhooks); empty = POST /webhooks/mux answers 503
13 MUX_WEBHOOK_SECRET=
14 # Minimum level of the app's console messages: DEBUG, INFO, WARNING or ERROR
15 LOG_LEVEL=INFO
```

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 12 | Comentario: de dónde sale el valor y qué pasa si está vacío. | Quien prepare un `.env` nuevo sabe dónde encontrar el secreto. "empty = 503" vale tanto para la línea vacía como para no tenerla (ver 10.7). |
| 13 | `MUX_WEBHOOK_SECRET=` **vacía**. | En local no hace falta: Mux no puede llegar a `127.0.0.1`. El valor real solo está en Railway. **Nunca** se escribe el valor real en `.env.example`, porque ese archivo sí se sube a git. Si se copia esta línea vacía al `.env`, la ruta responde 503, como dice el comentario. |

> Cada comentario va **justo encima de su variable**. Si el de `LOG_LEVEL` (línea 14) quedara encima de `MUX_WEBHOOK_SECRET`, quien leyera el archivo pensaría que describe la variable equivocada.

---

### 10.14 `.gitignore` y `.vscode/tasks.json` — la tarea de VS Code en git (CAMBIA)

Archivo `.gitignore`, líneas 9-13:

```text
9  # Virtual environments
10 .venv
11 .env
12 .vscode/*
13 !.vscode/tasks.json
```

| Línea | Antes | Ahora | Por qué |
|---|---|---|---|
| 12 | `.vscode` (toda la carpeta ignorada) | `.vscode/*` (todo lo que hay **dentro** ignorado) | Con `.vscode`, git ignora la carpeta entera y ya no mira dentro: la línea 13 no podría hacer nada. Con `.vscode/*`, git sigue entrando en la carpeta. |
| 13 | — | `!.vscode/tasks.json` | El `!` significa "excepto". Así se sube la tarea, y los demás ajustes personales de VS Code siguen fuera. |

Archivo `.vscode/tasks.json`, completo (ahora entra en git; antes solo estaba en el ordenador):

```json
1  {
2    "version": "2.0.0",
3    "tasks": [
4      {
5        "label": "ruff: fix + format + check",
6        "type": "shell",
7        "command": "uv run ruff check --fix .; if ($LASTEXITCODE -eq 0) { uv run ruff format . }; if ($LASTEXITCODE -eq 0) { uv run ruff check . }; if ($LASTEXITCODE -eq 0) { uv run pytest }; exit $LASTEXITCODE",
8        "options": {
9          "shell": {
10           "executable": "powershell.exe",
11           "args": ["-NoProfile", "-ExecutionPolicy", "Bypass", "-Command"]
12         }
13       },
14       "group": { "kind": "build", "isDefault": true },
15       "problemMatcher": []
16     }
17   ]
18 }
```

| Línea | Qué hace | Por qué |
|---|---|---|
| 5 | El nombre de la tarea. | Es el que aparece en VS Code. |
| 6 | Es un comando de terminal (`shell`). | |
| 7 | Los 4 comandos, uno detrás de otro: arreglar con Ruff, formatear, revisar y pasar los tests. `if ($LASTEXITCODE -eq 0)` = "solo si el anterior fue bien". `exit $LASTEXITCODE` = la tarea termina con el resultado del último. | Si Ruff encuentra algo que no puede arreglar solo, no se siguen pasando los tests. Son los mismos comandos que pasa el CI (ver 10.15), salvo que el CI no arregla nada. |
| 8-13 | Usa Windows PowerShell sin perfil y sin bloqueos de scripts. | Con `;` y `if (...)`, el comando de la línea 7 solo funciona en PowerShell. `-NoProfile` evita que algo del perfil personal cambie el resultado. |
| 14 | Es la tarea de compilación por defecto. | Se lanza con **Ctrl+Shift+B**. |

**Por qué subirla a git:** así la tarea viaja con el proyecto (y con la plantilla) y no hay que volver a crearla en cada ordenador.

---

### 10.15 CI con GitHub Actions y "Wait for CI"

**CI** (*integración continua*) significa que GitHub ejecuta automáticamente la misma revisión que la tarea de VS Code (Ruff y tests) en una máquina suya cada vez que se sube código.

#### El ejemplo real de este paso

Al copiar el código del 6.2 se coló `status.HTTP_2024_NO_CONTENT` en `router.py` (línea 124). Esa constante no existe.

| | Sin CI | Con CI y "Wait for CI" |
|---|---|---|
| El código con la errata llega a `master` | Railway lo despliega | GitHub pasa los tests y salen en **rojo** |
| Railway | Arranca la app, que falla al cargar `router.py` | **No despliega**: espera al CI, ve el rojo y se queda con la versión anterior |
| Resultado | La API de producción deja de funcionar | La API sigue funcionando y la PR muestra el error |

Esa vez se detectó en local con la tarea de VS Code. El CI es la red de seguridad para cuando se olvide pasarla.

#### El archivo

Archivo `.github/workflows/ci.yml`, completo. La ruta tiene que ser exactamente esa: `.github` con punto y `workflows` en plural. Si no, GitHub no ve el archivo y no hace nada (ni siquiera da un error).

```yaml
1  name: CI
2
3  on:
4    push:
5      branches: [master]
6    pull_request:
7
8
9  permissions:
10   contents: read
11
12 jobs:
13   checks:
14     runs-on: ubuntu-latest
15     steps:
16       - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
17         with:
18           persist-credentials: false
19       - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
20       - run: uv sync --locked
21       - run: uv run ruff check .
22       - run: uv run ruff format --check .
23       - run: uv run pytest
```

| Línea | Qué hace | Por qué así y qué pasaría si no |
|---|---|---|
| 1 | El nombre que se ve en GitHub (pestaña **Actions** y en la PR: "CI / checks"). | Sin él, GitHub usaría el nombre del archivo. |
| 3-6 | **Cuándo** se ejecuta: con cada `push` a `master` y con cada PR (al abrirla y con cada commit nuevo). | **`push` solo a `master`:** es la ejecución que espera Railway. Si fuera a todas las ramas, con una PR abierta el CI se ejecutaría dos veces por cada push. **`pull_request`:** sin él, el error solo se vería después de fusionar, cuando ya es tarde. |
| 7-8 | Dos líneas en blanco. | No hacen nada. Con una bastaría. |
| 9-10 | El permiso del token temporal que da GitHub a cada ejecución: **solo leer** el repositorio. | Es el principio de "mínimo privilegio". Si una herramienta del CI estuviera comprometida, no podría cambiar el código ni las PRs. Sin estas líneas, el token tendría los permisos por defecto del repositorio, que pueden incluir escribir. |
| 12-14 | Un trabajo llamado `checks`, en una máquina Linux de GitHub. | Linux es la opción estándar y la más rápida en GitHub. Los tests no dependen del sistema operativo. |
| 15 | La lista de pasos, en orden. Si uno falla, se para y el CI sale en rojo. | |
| 16 | Descarga el código del repositorio. El código largo (`3d3c42e5…`) es la versión exacta de la acción; el comentario `# v7.0.1` dice qué versión es. | **Por qué el código largo y no `@v7`:** una etiqueta como `v7` la puede mover quien controla la acción, y de un día para otro se ejecutaría otro código. El código largo apunta siempre al mismo contenido. GitHub lo recomienda en su guía de seguridad. |
| 17-18 | `persist-credentials: false`: no deja guardado el token de GitHub en la máquina después de descargar. | Los pasos siguientes no lo necesitan. Así ningún paso posterior puede usarlo. |
| 19 | Instala uv (la acción oficial de Astral), también fijada a una versión exacta. | Sin uv no se pueden ejecutar los comandos siguientes. |
| 20 | `uv sync --locked`: instala Python 3.15 y las librerías **exactamente** como dice `uv.lock`. | `--locked` hace fallar el CI si `uv.lock` no está al día con `pyproject.toml`. Así se detecta que alguien añadió una librería y olvidó subir el `uv.lock`. |
| 21 | `ruff check .`: revisa el estilo. | Como la tarea de VS Code, pero **sin `--fix`**: en GitHub no se arregla nada, solo se comprueba. |
| 22 | `ruff format --check .`: comprueba que el formato está aplicado, sin cambiar nada. | Si alguien sube código sin pasar la tarea, sale aquí. |
| 23 | `pytest`: los tests. | **No hace falta configurar ningún secreto en GitHub:** los tests no usan la base de datos ni Mux, y la configuración de los tests no lee el `.env` (`make_settings`, ver 9.14). La prueba es el propio CI: en GitHub no hay `.env` y dio 176 passed. |

> ⚠️ **Al copiar:** en YAML los espacios forman parte del significado. Solo espacios (nunca tabuladores), 2 por nivel. Los dos códigos largos de las líneas 16 y 19 se copian con copiar y pegar, nunca a mano: si cambia un carácter, GitHub no encuentra la acción.

#### "Wait for CI" en Railway

En **Settings** del servicio `vimeo-backend` se activó **Wait for CI**. Desde entonces, al llegar un commit a `master`:

1. GitHub ejecuta el CI (por el `push` de las líneas 4-5).
2. Railway espera el resultado.
3. Verde → despliega. Rojo → no despliega y la versión anterior sigue funcionando.

#### Cómo se fusiona una PR

1. Se abre la PR en la web de GitHub. El CI se ejecuta y el resultado aparece en la propia PR.
2. Con el CI en verde: **Squash and merge** (todos los commits de la rama quedan en uno). Antes de confirmar, se borra la lista de commits que GitHub pone en la descripción.
3. **Delete branch** en GitHub, y en local `git switch master`, `git pull` y `git branch -D <rama>`. Hace falta `-D` (mayúscula) porque, con squash, git no reconoce los commits de la rama como fusionados.

---

### 10.16 Tests

```powershell
uv run pytest
```

Lo esperado: **179 passed** (los 140 de antes + 39 nuevos). Al cerrar el paso 6 eran 176; los pasos 6.5 y 6.6 añadieron 3 (ver 10.21).

| Archivo | Tests nuevos | Qué comprueban |
|---|---|---|
| `tests/test_mux_webhook.py` (NUEVO) | 24 | La firma y la lectura de los ids del aviso (10.8) |
| `tests/test_video_service.py` | 5 | `sync_from_webhook` (10.10) |
| `tests/test_videos.py` | 8 | La ruta `POST /webhooks/mux` (10.11) |
| `tests/test_config.py` | 1 | El secreto es opcional y no se ve (10.7) |
| `tests/test_mux_provider.py` | 1 | El asset borrado da `error` (10.9) |

Los números cuentan **cada ejecución**: un test con `@pytest.mark.parametrize` y 8 casos cuenta como 8.

#### `tests/test_config.py` (CAMBIA)

Archivo `tests/test_config.py`, líneas 99-106:

```python
99  def test_mux_webhook_secret_is_optional_and_hidden(make_settings: MakeSettings) -> None:
100     assert make_settings().mux_webhook_secret is None
101
102     settings = make_settings(mux_webhook_secret="whsec-value")
103
104     assert settings.mux_webhook_secret is not None
105     assert settings.mux_webhook_secret.get_secret_value() == "whsec-value"
106     assert "whsec-value" not in repr(settings)
```

| Línea | Qué hace | Por qué |
|---|---|---|
| 99 | Usa `make_settings` (de `tests/conftest.py`), que crea una configuración de prueba sin leer el `.env`. | Así el test da lo mismo en cualquier ordenador y en GitHub. |
| 100 | Sin dar el secreto, vale `None`. | Comprueba que es **opcional**: sin ella la app arranca (en local y en el CI). |
| 102 | Crea una configuración con el secreto `whsec-value`. | Es un valor inventado. |
| 104 | Ya no es `None`. | Si no, la línea 105 daría un error confuso. |
| 105 | Pidiéndolo a propósito, se obtiene el valor. | Es lo que hace `verify_signature` en las líneas 23 y 25 de `mux_webhook.py`. |
| 106 | Al imprimir la configuración (`repr`), el valor **no** aparece. | Es la razón de usar `SecretStr`. Si alguien lo cambiara a `str`, este test fallaría. |

#### `tests/test_mux_provider.py` (CAMBIA)

Archivo `tests/test_mux_provider.py`, líneas 106-112:

```python
106 async def test_get_state_when_asset_was_deleted() -> None:
107     responses = {("GET", "/video/v1/assets/as1"): httpx.Response(404, json={"error": {"type": "not_found"}})}
108     provider = make_provider(responses, [])
109
110     state = await provider.get_state(upload_id="up1", video_id="as1")
111
112     assert state == ProviderVideoState(status=VideoStatus.ERROR, video_id="as1")
```

| Línea | Qué hace | Por qué |
|---|---|---|
| 107 | Prepara una respuesta falsa de Mux: a `GET /video/v1/assets/as1` responde **404**, con un cuerpo de error parecido al real. | `make_provider` (líneas 14-20 del mismo archivo) usa un "Mux de mentira" (`httpx.MockTransport`): no hay internet de por medio. |
| 108 | El adaptador de Mux con ese Mux de mentira. | |
| 110 | Pide el estado de `up1` / `as1`. | Como ya tiene `video_id`, va directo a preguntar por el asset. |
| 112 | El resultado es `error`, y conserva `as1`. | Si se quitara `allow_not_found=True` de `mux.py`, el 404 lanzaría un error y este test fallaría. |

#### `tests/test_mux_webhook.py` (NUEVO)

Archivo `tests/test_mux_webhook.py`, completo:

```python
1   import hashlib
2   import hmac
3
4   import pytest
5   from pydantic import SecretStr
6
7   from vimeo_backend.videos.providers.mux_webhook import (
8       InvalidWebhookSignatureError,
9       WebhookNotConfiguredError,
10      extract_video_ids,
11      verify_signature,
12  )
13
14  SECRET_VALUE = "test-webhook-secret"
15  SECRET = SecretStr(SECRET_VALUE)
16  BODY = b'{"type": "video.asset.ready"}'
17  NOW = 1_800_000_000
18
19
20  def sign(body: bytes, timestamp: int, secret: str = SECRET_VALUE) -> str:
21      return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
22
23
24  def test_valid_signature_is_accepted() -> None:
25      header = f"t={NOW},v1={sign(BODY, NOW)}"
26
27      verify_signature(BODY, header, SECRET, now=NOW)
28
29
30  def test_any_valid_v1_signature_is_accepted() -> None:
31      header = f"t={NOW},v1=0000,v1={sign(BODY, NOW)}"
32
33      verify_signature(BODY, header, SECRET, now=NOW)
34
35
36  @pytest.mark.parametrize(
37      "header",
38      [
39          None,
40          "",
41          f"v1={sign(BODY, NOW)}",
42          f"t={NOW}",
43          f"t=abc,v1={sign(BODY, NOW)}",
44          f"t={NOW},v1={sign(BODY, NOW, secret='another-secret')}",
45          f"t={NOW},v1={sign(b'{}', NOW)}",
46          f"t={NOW},v1=ñ",
47      ],
48  )
49  def test_invalid_signature_is_rejected(header: str | None) -> None:
50      with pytest.raises(InvalidWebhookSignatureError):
51          verify_signature(BODY, header, SECRET, now=NOW)
52
53
54  @pytest.mark.parametrize("age_seconds", [301, -301])
55  def test_signature_outside_tolerance_is_rejected(age_seconds: int) -> None:
56      timestamp = NOW - age_seconds
57      header = f"t={timestamp},v1={sign(BODY, timestamp)}"
58
59      with pytest.raises(InvalidWebhookSignatureError):
60          verify_signature(BODY, header, SECRET, now=NOW)
61
62
63  @pytest.mark.parametrize("secret", [None, SecretStr("")])
64  def test_missing_or_empty_secret_is_not_configured(secret: SecretStr | None) -> None:
65      header = f"t={NOW},v1={sign(BODY, NOW, secret='')}"
66
67      with pytest.raises(WebhookNotConfiguredError):
68          verify_signature(BODY, header, secret, now=NOW)
69
70
71  @pytest.mark.parametrize("event_type", ["video.asset.created", "video.asset.ready", "video.asset.deleted"])
72  def test_asset_event_returns_upload_and_asset_ids(event_type: str) -> None:
73      event = {"type": event_type, "data": {"id": "asset1", "upload_id": "up1"}}
74
75      assert extract_video_ids(event) == ("up1", "asset1")
76
77
78  @pytest.mark.parametrize("event_type", ["video.upload.asset_created", "video.upload.errored"])
79  def test_upload_event_returns_upload_and_asset_ids(event_type: str) -> None:
80      event = {"type": event_type, "data": {"id": "up1", "asset_id": "asset1"}}
81
82      assert extract_video_ids(event) == ("up1", "asset1")
83
84
85  def test_missing_or_invalid_ids_become_none() -> None:
86      event = {"type": "video.upload.cancelled", "data": {"id": "up1", "asset_id": 5}}
87
88      assert extract_video_ids(event) == ("up1", None)
89
90
91  @pytest.mark.parametrize(
92      "event",
93      [
94          {"type": "video.asset.track.ready", "data": {"id": "track1"}},
95          {"type": "video.asset.ready"},
96          {"type": "video.asset.ready", "data": "asset1"},
97          ["video.asset.ready"],
98      ],
99  )
100 def test_other_events_are_ignored(event: object) -> None:
101     assert extract_video_ids(event) is None
```

| Líneas | Qué hace | Por qué |
|---|---|---|
| 5 y 7-12 | Trae `SecretStr`, los dos errores y las dos funciones de `mux_webhook.py`. | Los tests los necesitan. Ruff parte en varias líneas la lista larga de la línea 7. |
| 14-15 | `SECRET_VALUE`: el secreto de prueba en texto. `SECRET`: el mismo, "con candado". | Inventado. Nunca un secreto real en los tests. Hacen falta los dos: `sign` necesita el texto para calcular la firma, y `verify_signature` recibe el `SecretStr`, como en la app. |
| 16 | `BODY`: un cuerpo de aviso mínimo, en bytes. | |
| 17 | `NOW`: una hora fija (15 de enero de 2027). | Se pasa como `now=` a `verify_signature`: el resultado no depende del día en que se ejecuten los tests. |
| 20-21 | `sign`: calcula una firma igual que Mux, **con código independiente** del de la app. | Si el test usara la propia función de la app para firmar, un error en ella pasaría desapercibido (el test se daría la razón a sí mismo). |
| 24-27 | Firma correcta → no lanza nada. | El caso bueno. Si lanzara un error, pytest daría el test por fallido. |
| 30-33 | Dos `v1`, una mala (`0000`) y otra buena → no lanza nada. | Comprueba el `any(...)` de la línea 50 de `mux_webhook.py`. |
| 36-51 | **8 casos** que tienen que lanzar `InvalidWebhookSignatureError`: sin cabecera, cabecera vacía, sin `t`, sin `v1`, `t` que no es un número, firmada con **otro secreto**, firma de **otro cuerpo** y una firma con `ñ`. | `pytest.raises` comprueba que se lanza **exactamente** ese error; si no se lanzara nada, el test fallaría. Cada caso corresponde a una línea de `_signature_matches`: 31 (sin cabecera), 42 (sin `t`, `t` no numérico, sin `v1`), 50 (otro secreto, otro cuerpo). El de la `ñ` comprueba que no da error 500 (ver 10.8, línea 50). |
| 54-60 | **2 casos**: firmado hace 301 segundos y "dentro de" 301 segundos → `InvalidWebhookSignatureError`. | 301 es justo 1 segundo más que el margen: comprueba el límite exacto y que el margen funciona hacia los dos lados (`abs`). |
| 63-68 | **2 casos**: secreto `None` y secreto vacío → `WebhookNotConfiguredError`. | La línea 65 firma el aviso **con un secreto vacío**, como haría un atacante: aunque la firma "coincida", tiene que decir "no configurado". Si se quitara la parte "vacío" de la línea 23 de `mux_webhook.py`, el caso del secreto vacío fallaría. |
| 71-75 | **3 casos** de eventos de asset → `("up1", "asset1")`. | Comprueba que en eventos de asset el `id` es el asset. |
| 78-82 | **2 casos** de eventos de subida → `("up1", "asset1")`. | Mismo resultado aunque los campos se llamen distinto. Si se confundieran las dos ramas, estos tests fallarían. |
| 85-88 | `asset_id` que es un número (`5`) → `None` en esa posición. | Comprueba `_text_or_none`. |
| 91-101 | **4 casos** que se ignoran: un evento que no usamos, sin `data`, `data` como texto y el aviso entero como lista. | Comprueba que ninguno da error (las líneas 55-56 de `mux_webhook.py`). |

Total del archivo: 1 + 1 + 8 + 2 + 2 + 3 + 2 + 1 + 4 = **24**.

#### `tests/test_video_service.py` (CAMBIA)

Archivo `tests/test_video_service.py`, líneas 22-23 (nuevas en la sesión falsa del paso 5):

```python
22     def first(self) -> object | None:
23         return self.rows[0] if self.rows else None
```

`FakeResult.first` imita el `.first()` de SQLAlchemy que usa `sync_from_webhook` (línea 79 de `service.py`). Sin ella, los tests darían `AttributeError`.

Recordatorio de las piezas falsas que ya existían: `FakeSession` (líneas 26-52) apunta las consultas (`queries`) y cuenta los `commit`. `FakeProvider` (líneas 55-78) devuelve el estado que se le da y apunta cada llamada en `calls`. `to_sql` (líneas 81-82) convierte la consulta en texto SQL para poder leerla. `saved_video` (líneas 95-97) crea el vídeo 7 con `provider = "mux"`, `provider_upload_id = "up1"` y `status = "uploading"`.

Archivo `tests/test_video_service.py`, líneas 197-254:

```python
197 async def test_sync_from_webhook_saves_provider_state_even_for_final_status() -> None:
198     video = saved_video(provider_video_id="as1", status="ready")
199     session = FakeSession([video])
200     provider = FakeProvider(ProviderVideoState(status=VideoStatus.ERROR, video_id="as1"))
201
202     result = await service.sync_from_webhook(session, provider, upload_id="up1", video_id="as1")
203
204     assert result is video
205     assert provider.calls == [("get_state", "up1", "as1")]
206     assert video.status == VideoStatus.ERROR
207     assert session.commits == 1
208     sql = to_sql(session.queries[0])
209     assert "videos.provider = 'mux'" in sql
210     assert "videos.provider_video_id = 'as1' OR videos.provider_upload_id = 'up1'" in sql
211     assert sql.endswith("FOR UPDATE")
212
213
214 async def test_sync_from_webhook_searches_only_by_known_ids() -> None:
215     session = FakeSession([saved_video()])
216     provider = FakeProvider(ProviderVideoState(status=VideoStatus.PROCESSING, video_id="as1"))
217
218     await service.sync_from_webhook(session, provider, upload_id="up1", video_id=None)
219
220     sql = to_sql(session.queries[0])
221     assert "videos.provider_upload_id = 'up1'" in sql
222     assert "provider_video_id =" not in sql
223
224
225 async def test_sync_from_webhook_ignores_unknown_video() -> None:
226     session = FakeSession([])
227     provider = FakeProvider()
228
229     result = await service.sync_from_webhook(session, provider, upload_id="up9", video_id="as9")
230
231     assert result is None
232     assert provider.calls == []
233     assert session.commits == 0
234
235
236 async def test_sync_from_webhook_without_ids_does_not_query() -> None:
237     session = FakeSession([saved_video()])
238
239     result = await service.sync_from_webhook(session, FakeProvider(), upload_id=None, video_id=None)
240
241     assert result is None
242     assert session.queries == []
243
244
245 async def test_sync_from_webhook_does_not_save_when_provider_fails() -> None:
246     video = saved_video()
247     session = FakeSession([video])
248     provider = FakeProvider(error=VideoProviderError("Mux is down"))
249
250     with pytest.raises(VideoProviderError):
251         await service.sync_from_webhook(session, provider, upload_id="up1", video_id=None)
252
253     assert video.status == "uploading"
254     assert session.commits == 0
```

| Líneas | Qué comprueba | Por qué |
|---|---|---|
| 197-211 | El vídeo 7 está **`ready`** y Mux dice **`error`** (asset borrado). Comprueba que: devuelve el vídeo (204), pregunta a Mux con `up1` y `as1` (205), guarda `error` (206), hace **un** `commit` (207), y que la consulta filtra por `provider = 'mux'` (209), busca por los dos ids con `OR` (210) y **bloquea la fila** (`FOR UPDATE`, 211). | Es el caso de `video.asset.deleted`. Demuestra la diferencia con `refresh_status`: aquí se pregunta a Mux **aunque** el vídeo esté en un estado final. Si alguien quitara `.with_for_update()`, la línea 211 fallaría. |
| 214-222 | Solo con `upload_id`: la consulta busca por `provider_upload_id` y **no** menciona `provider_video_id`. | Comprueba las líneas 70-74 de `service.py`: solo se busca por los ids que hay. |
| 225-233 | Vídeo desconocido (`up9`/`as9`, base de datos vacía): devuelve `None`, **no** pregunta a Mux y **no** guarda. | No se gasta una llamada a Mux por un vídeo que no es nuestro. |
| 236-242 | Sin ningún id: devuelve `None` y **no** hace ninguna consulta. | Comprueba las líneas 75-76 de `service.py`. |
| 245-254 | Mux falla: el error **sube** (para que la ruta responda 502), el vídeo sigue en `uploading` y **no** hay `commit`. | Si se guardara a medias, quedaría un estado falso en la base de datos. |

#### `tests/test_videos.py` (CAMBIA)

Las líneas 1-14 añaden lo que usan los tests nuevos: `hashlib`, `hmac`, `json`, `time`, `Callable`, `Settings`, `get_settings` y `app`. La función `raise_error` (líneas 53-57) ya existía: fabrica una función falsa que solo lanza el error que se le da.

Archivo `tests/test_videos.py`, líneas 337-432:

```python
337 WEBHOOK_SECRET = "test-webhook-secret"
338 ASSET_READY_EVENT = {
339     "type": "video.asset.ready",
340     "object": {"type": "asset", "id": "as1"},
341     "data": {"id": "as1", "upload_id": "up1"},
342 }
343
344
345 def signed_headers(body: bytes, secret: str = WEBHOOK_SECRET) -> dict[str, str]:
346     timestamp = str(int(time.time()))
347     signature = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
348     return {"Mux-Signature": f"t={timestamp},v1={signature}", "Content-Type": "application/json"}
349
350
351 @pytest.fixture
352 def webhook_secret(make_settings: Callable[..., Settings]) -> None:
353     app.dependency_overrides[get_settings] = lambda: make_settings(mux_webhook_secret=WEBHOOK_SECRET)
354
355
356 @pytest.fixture
357 def webhook_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str | None, str | None]]:
358     calls: list[tuple[str | None, str | None]] = []
359
360     async def fake_sync_from_webhook(
361         session: object, provider: object, upload_id: str | None, video_id: str | None
362     ) -> None:
363         calls.append((upload_id, video_id))
364
365     monkeypatch.setattr(service, "sync_from_webhook", fake_sync_from_webhook)
366     return calls
367
368
369 @pytest.mark.usefixtures("webhook_secret")
370 def test_mux_webhook_syncs_the_video(client: TestClient, webhook_calls: list[tuple[str | None, str | None]]) -> None:
371     body = json.dumps(ASSET_READY_EVENT).encode()
372
373     response = client.post("/webhooks/mux", content=body, headers=signed_headers(body))
374
375     assert response.status_code == 204
376     assert webhook_calls == [("up1", "as1")]
377
378
379 @pytest.mark.usefixtures("webhook_secret")
380 @pytest.mark.parametrize("secret", [None, "another-secret"])
381 def test_mux_webhook_rejects_missing_or_wrong_signature(
382     client: TestClient, webhook_calls: list[tuple[str | None, str | None]], secret: str | None
383 ) -> None:
384     body = json.dumps(ASSET_READY_EVENT).encode()
385     headers = {"Content-Type": "application/json"} if secret is None else signed_headers(body, secret)
386
387     response = client.post("/webhooks/mux", content=body, headers=headers)
388
389     assert response.status_code == 400
390     assert response.json() == {"detail": "Invalid webhook signature"}
391     assert webhook_calls == []
392
393
394 @pytest.mark.usefixtures("webhook_secret")
395 @pytest.mark.parametrize("body", [b'{"type": "video.asset.track.ready", "data": {"id": "tr1"}}', b"not json"])
396 def test_mux_webhook_ignores_other_events(
397     client: TestClient, webhook_calls: list[tuple[str | None, str | None]], body: bytes
398 ) -> None:
399     response = client.post("/webhooks/mux", content=body, headers=signed_headers(body))
400
401     assert response.status_code == 204
402     assert webhook_calls == []
403
404
405 @pytest.mark.parametrize("secret", [None, ""])
406 def test_mux_webhook_without_secret_is_unavailable(
407     client: TestClient,
408     make_settings: Callable[..., Settings],
409     webhook_calls: list[tuple[str | None, str | None]],
410     caplog: pytest.LogCaptureFixture,
411     secret: str | None,
412 ) -> None:
413     app.dependency_overrides[get_settings] = lambda: make_settings(mux_webhook_secret=secret)
414     body = json.dumps(ASSET_READY_EVENT).encode()
415
416     response = client.post("/webhooks/mux", content=body, headers=signed_headers(body, secret=""))
417
418     assert response.status_code == 503
419     assert response.json() == {"detail": "Webhook is not configured"}
420     assert webhook_calls == []
421     assert "MUX_WEBHOOK_SECRET is not set" in caplog.text
422
423
424 @pytest.mark.usefixtures("webhook_secret")
425 def test_mux_webhook_asks_for_retry_when_provider_fails(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
426     monkeypatch.setattr(service, "sync_from_webhook", raise_error(VideoProviderError("Mux is down")))
427     body = json.dumps(ASSET_READY_EVENT).encode()
428
429     response = client.post("/webhooks/mux", content=body, headers=signed_headers(body))
430
431     assert response.status_code == 502
432     assert response.json() == {"detail": "Video platform is not available"}
```

| Líneas | Qué hace | Por qué |
|---|---|---|
| 337-342 | El secreto de prueba y un aviso `video.asset.ready` del vídeo de ejemplo (`as1` / `up1`). | Con la misma forma que un aviso real (`type`, `object`, `data`). |
| 345-348 | `signed_headers`: firma el cuerpo como Mux, con la hora **actual**, y devuelve las cabeceras. | Aquí la hora es la real porque la ruta usa la hora real (no se le puede pasar `now`). |
| 351-353 | Fixture `webhook_secret`: cambia la configuración de la app por una **con** secreto. | Usa `dependency_overrides` sobre `get_settings` (la línea 129 de `router.py`). Lleva `lambda:` por lo mismo que en 9.14: si no, FastAPI tomaría `**overrides` como datos de la petición. |
| 356-366 | Fixture `webhook_calls`: cambia `service.sync_from_webhook` por una falsa que solo **apunta** con qué ids la llamaron. | Así se prueba la ruta sin base de datos ni Mux. La lógica del servicio ya la prueban los tests de `test_video_service.py`. |
| 369-376 | **El caso bueno:** aviso firmado → **204** y se llamó al servicio con `("up1", "as1")`. | Demuestra todo el camino de la ruta: firma, JSON, ids y servicio. |
| 379-391 | **2 casos:** sin cabecera de firma y firmado con **otro** secreto → **400** "Invalid webhook signature" y **no** se llamó al servicio. | Un desconocido no puede cambiar nada. |
| 394-402 | **2 casos:** un evento que no usamos y un cuerpo que no es JSON (los dos **bien firmados**) → **204** sin llamar al servicio. | Comprueba que no se responde con error a Mux en esos casos (ver 10.5.5). |
| 405-421 | **2 casos:** secreto `None` (la variable no existe) y secreto `""` (la línea está vacía) → **503** "Webhook is not configured", no se llama al servicio y el log contiene "MUX_WEBHOOK_SECRET is not set". El aviso va firmado **con un secreto vacío** (línea 416), como lo firmaría un atacante. | `caplog` es una herramienta de pytest que captura los logs. Comprueba también que el aviso del log existe, porque es lo que se ve en Railway. El caso `""` es el fallo del paso 6.5 (ver 10.21): sin el arreglo, la respuesta era **204**. |
| 424-432 | Mux falla durante la sincronización → **502** "Video platform is not available". | Comprueba que Mux recibe un código que **no** es 2xx y reintentará. |

Total del archivo: 1 + 2 + 2 + 2 + 1 = **8**. Con los demás: 24 + 5 + 8 + 1 + 1 = **39**.

---

### 10.17 Conectar Mux con Railway

Todo se hace en los paneles; no hay que tocar código.

#### 10.17.1 Crear el webhook (panel de Mux)

1. Entrar en `https://dashboard.mux.com/settings/webhooks` (**Settings → Webhooks**).
2. **Comprobar el entorno** en el selector de entorno del panel. Tiene que ser **el mismo** del token que usan Railway y el `.env`.
   - *Cómo comprobarlo:* en la lista de *assets* de ese entorno aparecen los vídeos subidos antes.
   - *Si fuera otro entorno:* Mux nunca avisaría de nuestros vídeos y se quedarían en `uploading` o `processing`.
3. Crear un webhook con esta dirección, exactamente:
   ```
   https://vimeo-backend-production.up.railway.app/webhooks/mux
   ```
   Con `https` (ver 10.2.4), `webhooks` en plural y sin `/` al final.
4. En esa misma página está su **Signing Secret**. Se copia directamente a Railway (paso siguiente). No se pega en ningún archivo ni se comparte.

> Desde que se crea, Mux empieza a avisar. Mientras Railway no tenga el secreto, responderá **503** y Mux reintentará. Por eso no se pierde nada (ver 10.5.5). Si mientras tanto aparece `MUX_WEBHOOK_SECRET is not set` en Deploy Logs, es normal.

#### 10.17.2 Poner el secreto en Railway

1. Railway → servicio `vimeo-backend` → **Variables** → **New Variable**.
   - Nombre: `MUX_WEBHOOK_SECRET`. Tiene que coincidir con `mux_webhook_secret` de [config.py:19](../src/vimeo_backend/core/config.py#L19). Con otro nombre, la app no lo encuentra y sigue respondiendo 503.
   - Valor: el Signing Secret, sin espacios ni comillas.
2. **Sellarla** (ver 10.2.3).
3. Aplicar los cambios y esperar a que el despliegue esté **Active**. Hasta entonces, la app no tiene la variable nueva.

**Comprobación (Postman):** `POST https://vimeo-backend-production.up.railway.app/webhooks/mux`, sin cuerpo y sin cabeceras.

| Antes (sin secreto) | Después (con secreto) |
|---|---|
| **503** `{"detail": "Webhook is not configured"}` y en Deploy Logs: `WARNING vimeo_backend.videos.router: Mux webhook received but MUX_WEBHOOK_SECRET is not set` | **400** `{"detail": "Invalid webhook signature"}` |

El 400 demuestra que funciona: la app ya tiene el secreto e intenta comprobar la firma. La petición de Postman no lleva `Mux-Signature`, así que la rechaza. Igual que rechazaría a cualquiera que intentara hacerse pasar por Mux.

---

### 10.18 Comprobar el paso 6 (con Postman)

Primero, en el ordenador, la tarea de VS Code (**Ctrl+Shift+B**) o:

```powershell
uv run ruff check --fix .
uv run ruff format .
uv run ruff check .
uv run pytest
```

Lo esperado: Ruff sin errores y **179 passed** (176 al cerrar el paso 6, ver 10.21).

En local, con `uv run fastapi dev src/vimeo_backend/main.py`, `/docs` muestra el grupo **Webhooks**, y `POST /webhooks/mux` responde **503** (en local no hay secreto, o la línea está vacía).

La prueba real es contra **Railway**, con un vídeo de verdad. Se hizo con **Postman**. Las mismas peticiones se pueden hacer con PowerShell (como en 9.16), cambiando `http://127.0.0.1:8000` por la dirección de Railway.

#### 10.18.1 El entorno de Postman

1. **Environments → +** → nombre `vimeo-railway`.
2. Tres variables (las tres son públicas):

| Variable | Valor |
|---|---|
| `supabase_url` | `https://<project-id>.supabase.co` (sin `/` al final) |
| `publishable_key` | La clave `sb_publishable_...` (ver 9.15) |
| `api_url` | `https://vimeo-backend-production.up.railway.app` (con `https`) |

3. **Seleccionar** el entorno `vimeo-railway` en el desplegable de arriba a la derecha. Si no se selecciona, `{{api_url}}` no se sustituye y los scripts no tienen dónde guardar los datos.

Las demás variables (`login_token`, `factor_id`, `challenge_id`, `admin_token`, `video_id` y `upload_url`) **no se crean a mano**: las crean los scripts.

En cada petición con cuerpo: **Body → raw → JSON**.

> ⚠️ **La contraseña** va en el cuerpo de la petición 1. Se escribe, se envía y **se borra antes de guardar la petición**, para que no quede guardada en Postman.

#### 10.18.2 Qué es un script "Post-response"

Es un trocito de JavaScript que Postman ejecuta **justo después de recibir la respuesta**. Se usa para guardar datos de la respuesta en variables y no copiar y pegar tokens a mano.

Dónde se escribe: en la petición, pestaña **Scripts → Post-response**. Después se guarda la petición (Ctrl+S).

Por ejemplo, el login (petición 1) responde algo así (resumido):

```json
{
  "access_token": "eyJhbGciOiJFUzI1NiIs...",
  "user": {
    "id": "a1b2...",
    "factors": [{"id": "f9e8d7...", "factor_type": "totp", "status": "verified"}]
  }
}
```

Y su script es:

```js
const data = pm.response.json();
pm.environment.set("login_token", data.access_token);
pm.environment.set("factor_id", data.user.factors[0].id);
```

| Línea | Parte | Significado |
|---|---|---|
| 1 | `pm` | "Postman": da acceso a todo lo de Postman |
| 1 | `pm.response.json()` | Convierte la respuesta en datos que se pueden consultar por partes |
| 1 | `const data =` | Los guarda en `data` para las líneas siguientes |
| 2 | `data.access_token` | Coge el token: `"eyJhbGciOiJFUzI1NiIs..."` |
| 2 | `pm.environment.set("login_token", ...)` | Lo guarda en el entorno `vimeo-railway` con el nombre `login_token` |
| 3 | `data.user.factors[0].id` | Entra en `user`, luego en la lista `factors`, coge el **primero** (`[0]`, se cuenta desde 0) y su `id`: `"f9e8d7..."` |

Después, en otra petición, `{{login_token}}` y `{{factor_id}}` se sustituyen por esos valores. Se puede comprobar con el icono del ojo 👁 de arriba a la derecha.

**Si el script da error** (se ve en **Console**, abajo): casi siempre es porque la petición falló (por ejemplo, contraseña incorrecta) y la respuesta no trae lo que el script busca. Se arregla la petición y el script funciona.

#### 10.18.3 Las peticiones

**Login con código (contra Supabase).** Las tres llevan la cabecera `apikey` = `{{publishable_key}}`.

| # | Petición | Authorization | Body | Script Post-response | Lo esperado |
|---|---|---|---|---|---|
| 1 | `POST {{supabase_url}}/auth/v1/token?grant_type=password` | No Auth | `{"email": "…", "password": "…"}` | El de 10.18.2 | **200**. Después, borrar la contraseña del cuerpo |
| 2 | `POST {{supabase_url}}/auth/v1/factors/{{factor_id}}/challenge` | Bearer `{{login_token}}` | `{}` | `pm.environment.set("challenge_id", pm.response.json().id);` | **200** |
| 3 | `POST {{supabase_url}}/auth/v1/factors/{{factor_id}}/verify` (enseguida: el reto caduca) | Bearer `{{login_token}}` | `{"challenge_id": "{{challenge_id}}", "code": "123456"}` con el código que muestre la app | `pm.environment.set("admin_token", pm.response.json().access_token);` | **200** |

Si la 3 falla (el código cambió o el reto caducó), se repiten **la 2 y la 3**, no la 1.

**Contra Railway.** En las rutas `/admin/...`: **Authorization → Bearer Token** = `{{admin_token}}`.

| # | Petición | Authorization | Body / Script | Lo esperado |
|---|---|---|---|---|
| 4 | `GET {{api_url}}/admin/me` | Bearer `{{admin_token}}` | — | **200**, el `user_id` y `"aal": "aal2"` |
| 4b | La misma, con Bearer `{{login_token}}` | Bearer `{{login_token}}` | — | **403** "Two-step verification required" |
| 5 | `GET {{api_url}}/catalog` | No Auth | — | **200**. Apuntar un `id` de artista, estilo, tipo de clase y branding |
| 6 | `POST {{api_url}}/admin/videos` | Bearer `{{admin_token}}` | `{"title": "Prueba webhook", "artist_id": 1, "style_id": 1, "class_type_id": 1, "branding_id": 1, "size_bytes": 1234567}` (con los ids de la 5 y el tamaño real). Script: ver abajo | **201** con `"status": "uploading"` |
| 7 | **`PUT`** `{{upload_url}}` | **No Auth** | **Body → binary → Select File**: un `.mp4` de **10 s o menos** | **200** (Mux no devuelve cuerpo) |
| 8 | `GET {{api_url}}/admin/videos/{{video_id}}` (esperar unos 30 s) | Bearer `{{admin_token}}` | — | **`"status": "ready"`**, con `playback_id` y `duration_seconds` |

Script de la petición 6:

```js
const data = pm.response.json();
pm.environment.set("video_id", data.video.id);
pm.environment.set("upload_url", data.upload_url);
```

Notas:

- **4b** demuestra que en Railway se exige el código del móvil (`ADMIN_REQUIRE_MFA=true`). El token del login "a medias" es `aal1` (ver 9.16).
- **6:** `size_bytes` es el tamaño del archivo. En Windows: botón derecho en el vídeo → **Propiedades** → el número entre paréntesis de **Tamaño** (no "Tamaño en disco").
- **7:** es **`PUT`**, no `POST`. Con `POST`, Mux responde **405 "Method Not Allowed"**. Va con **No Auth** para no enviar nuestro token a Mux, que no lo necesita.
- **8:** `GET /admin/videos/{id}` **solo lee la base de datos y no pregunta a Mux** ([router.py:61-67](../src/vimeo_backend/videos/router.py#L61-L67)). Si sale `ready`, **solo puede haberlo guardado el webhook**. Mientras se espera, **no** hay que abrir `GET /admin/videos` (la lista) ni `refresh-status`: esas dos sí preguntan a Mux, y la prueba ya no demostraría nada.

| Resultado de la 8 | Qué significa |
|---|---|
| `ready`, con `playback_id` y `duration_seconds` | El webhook funciona de principio a fin |
| `processing` | Mux aún está procesando: esperar 30 s y repetir |
| `uploading` al cabo de 2 minutos | No ha llegado ningún aviso: revisar Deploy Logs y la página del webhook en Mux |

**El vídeo borrado en Mux:**

| # | Paso | Lo esperado |
|---|---|---|
| — | En el panel de Mux (mismo entorno), abrir el asset recién subido y **borrarlo**. Comprobar la fecha y la duración para no borrar otro | — |
| 8 | Repetir la petición 8 al cabo de unos 10 segundos | **`"status": "error"`** (el `playback_id` sigue apareciendo: con `error`, solo cambia el estado, ver [service.py:162-172](../src/vimeo_backend/videos/service.py#L162-L172)) |
| 9 | `DELETE {{api_url}}/admin/videos/{{video_id}}` con Bearer `{{admin_token}}` | **204**. Funciona aunque el asset ya no exista en Mux, porque el borrado acepta el 404 de Mux ([mux.py:59](../src/vimeo_backend/videos/providers/mux.py#L59)) |

**La Data API (ver 10.4):**

| # | Petición | Lo esperado |
|---|---|---|
| 10 | `GET {{supabase_url}}/rest/v1/videos?select=id`, No Auth, cabecera `apikey` = `{{publishable_key}}` | **503** `PGRST002`. Nunca 200 con datos |

El token dura **1 hora**. Si caduca (401), se repiten las peticiones 1-3. Conviene guardar las peticiones (sin la contraseña) en una colección `vimeo-railway` para reutilizarlas.

#### 10.18.4 Resultados obtenidos

| Prueba | Resultado |
|---|---|
| `uv run pytest` | 176 passed (179 después de los pasos 6.5 y 6.6) |
| CI de la PR y de `master` | Verde |
| `POST /webhooks/mux` sin secreto | 503 y el aviso en Deploy Logs |
| `POST /webhooks/mux` con secreto, sin firma | 400 |
| 1-3 y 4 | 200, `aal2` |
| 4b (`aal1`) | 403 |
| 6, 7 y 8 | 201, 200 y `ready`, sin pulsar nada |
| Borrar el asset en Mux y repetir la 8 | `error` |
| 9 | 204 |
| 10, después de apagar la Data API | 503 `PGRST002` |

---

### 10.19 Problemas encontrados

| Problema | Qué se veía | Causa | Solución |
|---|---|---|---|
| La app no arrancaba en Railway | `log_level  Input should be 'DEBUG', 'INFO', 'WARNING' or 'ERROR'` | El valor de `LOG_LEVEL` en Railway no era exactamente una de esas palabras (comillas, minúsculas o espacios). El valor no sale en el error por `hide_input_in_errors` | Dejar el valor exactamente `INFO` (ver 10.2.3) |
| 405 en el webhook | `POST http://…/webhooks/mux` → `{"detail": "Method Not Allowed"}` | Con `http://`, Railway redirige a `https://` y el cliente repite la petición como `GET` | Usar siempre `https://` (ver 10.2.4) |
| Mensajes normales en rojo | `INFO: Waiting for application startup.` con `level: error` | Railway marca todo lo que llega por stderr como error | Mirar `message`, no `level` (ver 10.3) |
| La app no cargaba en local | pytest no podía importar la app | Errata al copiar: `status.HTTP_2024_NO_CONTENT` en `router.py` (línea 124) | `HTTP_204_NO_CONTENT`. Es el ejemplo de por qué existe el CI (ver 10.15) |
| `get_state` roto al copiar | Sin error visible al principio | En `mux.py` faltaba la línea 51 y la 52 había quedado dentro del `if` | Copiar las líneas 49-52 exactamente (ver 10.9) |
| "Path does not exist" al arrancar | `uv run fastapi dev src/app/main.py` | Esa es la ruta de la **plantilla** | En este proyecto: `uv run fastapi dev src/vimeo_backend/main.py` |
| Subida a Mux con 405 | Postman: `POST {{upload_url}}` → "Method Not Allowed" | La subida directa a Mux es con `PUT` | `PUT`, Body → binary (ver 10.18.3) |
| 403 en `/admin/me` en Railway | "Two-step verification required" | Se usó el token del login con contraseña (`aal1`), no el de después del código | Usar `{{admin_token}}` (peticiones 2-3) |
| `GET /admin/videos/{id}` no sirve para probar `mux.py` | Responde 200 aunque `mux.py` esté mal | Esa ruta solo lee la base de datos (ver 10.18.3) | `mux.py` se probó con el asset borrado en Mux (petición 8 después del borrado) |

---

### 10.20 Qué queda pendiente

| Tema | Qué falta | Cuándo |
|---|---|---|
| CORS de la subida | `VIDEO_UPLOAD_CORS_ORIGIN` en Railway con la dirección del frontend, en vez de `*`. | Cuando exista el frontend |
| Mux en producción | Hoy Railway y el ordenador usan el mismo entorno de Mux con `MUX_TEST_MODE=true`. Para producción: un entorno de Mux propio, con su token, su webhook (y su secreto) y `MUX_TEST_MODE=false`. | Antes de subir vídeos de verdad |
| Borrado automático en modo test | Con `MUX_TEST_MODE=true`, Mux borra los vídeos a las 24 horas. Los subidos en el paso 5 (antes del webhook) siguen en `ready` en la base de datos aunque ya no existan en Mux; se pueden borrar con `DELETE`. Si Mux avisa también de estos borrados automáticos (la documentación no lo aclara), los vídeos de prueba pasarán solos a `error` al día siguiente: no es un fallo. | Desaparece en producción |
| Logs en JSON | Que Railway muestre el nivel real de cada mensaje (ver 10.3). Se decidió no hacerlo. | Solo si hace falta |
| Webhook de Vimeo | Cuando llegue Vimeo, tendrá su propio archivo con su forma de firmar, como `mux_webhook.py`. | Con Vimeo |

---

### 10.21 Arreglos después de publicar (pasos 6.5 y 6.6)

Con el paso 6 ya en `master`, al repasar la guía apareció un fallo de seguridad. Se arregló en dos pasos, en la misma rama `fix/empty-webhook-secret` y con dos commits:

| Paso | Commit | Qué cambia |
|---|---|---|
| 6.5 | `fix(videos): treat empty MUX_WEBHOOK_SECRET as not configured` | El secreto vacío cuenta como "no configurado" |
| 6.6 | `refactor(videos): raise named errors from the Mux webhook signature check` | La comprobación de la firma sigue el patrón del resto del proyecto. Las respuestas no cambian |

#### 10.21.1 El fallo: un secreto vacío no es "no configurado" (paso 6.5)

El comentario de `.env.example` (ver 10.13) dice que, con `MUX_WEBHOOK_SECRET` vacía, la ruta responde 503. No era verdad. Pydantic solo pone `None` cuando la variable **no existe**. Con la línea `MUX_WEBHOOK_SECRET=` vacía, el secreto era `SecretStr('')`, y la ruta solo miraba el `None`.

Ejemplo: un `.env` copiado tal cual de `.env.example`, y alguien que envía un aviso falso de que el vídeo 7 (`as1` / `up1`) está listo, firmado con un secreto vacío:

| | Antes del arreglo | Después |
|---|---|---|
| Lo que lee la app | `SecretStr('')`, que **no es** `None` | Igual |
| Comprobación del secreto | `is None` → no, así que sigue | "`None` o vacío" → sí, así que se para |
| Firma calculada con el secreto `""` | Coincide con la del aviso falso | No se llega a calcular |
| Respuesta | **204**, y el vídeo 7 se sincroniza con un aviso falso | **503** "Webhook is not configured" y el aviso en el log |

**A quién afectaba:** a nadie en la práctica. Railway tiene el secreto real, y el `.env` local no tenía esa línea (la prueba local daba 503). Pero bastaba con copiar `.env.example` para abrir la puerta.

**El arreglo:** añadir "o vacío" a la comprobación, con el mismo `not` que ya usa `factory.py` para las claves de Mux (ver 8.12). Hoy está en la línea 23 de `mux_webhook.py` (ver 10.8).

**Cómo se comprobó:**

| Prueba | Sin el arreglo | Con el arreglo |
|---|---|---|
| Test de la ruta con secreto `""` (`tests/test_videos.py`, línea 405) | Falla: `assert 204 == 503` | Pasa |
| Prueba real: `.env` con `MUX_WEBHOOK_SECRET=` vacía y Postman `POST http://127.0.0.1:8000/webhooks/mux` sin cabeceras | 400 (la app cree que hay secreto) | **503** y `WARNING ... MUX_WEBHOOK_SECRET is not set` en la consola |

#### 10.21.2 El patrón: errores con nombre propio (paso 6.6)

Al revisar el arreglo se vio que esta ruta era la única que no seguía el patrón del proyecto. En el resto, la ruta no comprueba nada con `if`: la comprobación vive fuera y lanza un error con nombre propio, y la ruta solo lo traduce a un código HTTP con `try/except` (por ejemplo, `CatalogItemInUseError` → 409, ver 7.7 y 7.8).

| | Antes (paso 6 y 6.5) | Después (6.6) |
|---|---|---|
| Comprobar el secreto | `if` en la ruta | `verify_signature` lanza `WebhookNotConfiguredError` |
| Comprobar la firma | `verify_signature` devolvía `True`/`False` y la ruta decidía con `if` | `verify_signature` lanza `InvalidWebhookSignatureError` |
| El cálculo del HMAC | Dentro de `verify_signature` | Igual, pero en `_signature_matches` (privada), sin cambios |
| Secreto en claro | Lo sacaba la ruta | Lo saca `verify_signature`, solo cuando lo necesita |
| Respuestas HTTP | 503 / 400 / 204 / 502 | **Las mismas** |

Que las respuestas no cambiaran se comprobó con los propios tests: `tests/test_videos.py` no se tocó en el 6.6 y sus 8 tests de webhook siguieron pasando. Los de `tests/test_mux_webhook.py` pasaron de comprobar `True`/`False` a comprobar el error lanzado, y se añadió el test del secreto `None` o vacío (2 casos).

**Cómo se comprobó:** 179 passed, y al quitar la parte "vacío" de la línea 23 de `mux_webhook.py` fallan 2 tests, uno en cada archivo. En la prueba real, `POST http://127.0.0.1:8000/webhooks/mux` sin cabeceras dio 503 con la línea vacía y 400 con un secreto cualquiera.

#### 10.21.3 Archivos que cambian

| Archivo | Paso | Ver |
|---|---|---|
| `src/vimeo_backend/videos/router.py` | 6.5 y 6.6 | 10.11, líneas 131-138 |
| `src/vimeo_backend/videos/providers/mux_webhook.py` | 6.6 | 10.8, líneas 6 y 13-29 |
| `tests/test_videos.py` | 6.5 | 10.16, líneas 405-421 (+1 test) |
| `tests/test_mux_webhook.py` | 6.6 | 10.16, líneas 1-68 (+2 tests) |

**¿Afecta a la plantilla?** No: la plantilla no tiene webhook.

---

## 11. Cómo arrancar y comprobar el proyecto

Todos los comandos se ejecutan en la terminal, dentro de la carpeta `vimeo-backend`.

### Primera vez en un ordenador nuevo

1. Instalar uv: `winget install --id=astral-sh.uv -e` y reiniciar VS Code.
2. Instalar las librerías del proyecto: `uv sync`.
3. Copiar `.env.example` como `.env` y rellenar los valores reales: la `DATABASE_URL`, las claves de Mux `MUX_TOKEN_ID` y `MUX_TOKEN_SECRET` (ver sección 8), y `SUPABASE_URL` y `ADMIN_USER_ID` (ver 9.4). Si falta alguna, la API no arranca. En local se puede poner `ADMIN_REQUIRE_MFA=false` para entrar solo con contraseña.
4. Si el proyecto de Supabase es nuevo, hacer antes la configuración del panel (ver 9.3): crear el administrador, cerrar el registro y dar de alta la verificación en dos pasos.

### Comandos del día a día

| Comando | Qué hace |
|---|---|
| `uv run fastapi dev src/vimeo_backend/main.py` | Arranca la API en modo desarrollo. Se reinicia sola al guardar cambios. |
| `uv run pytest` | Ejecuta los tests. |
| `uv run ruff check .` | Revisa el estilo del código. |
| `uv run ruff check --fix .` | Corrige automáticamente lo que se pueda. |
| `uv run ruff format .` | Formatea el código (espacios, líneas en blanco…). |
| `uv run ruff format --check .` | Solo comprueba el formato, sin cambiar nada. |

### Direcciones útiles con la API arrancada

| Dirección | Qué debería verse |
|---|---|
| http://127.0.0.1:8000/health | `{"status":"ok"}` |
| http://127.0.0.1:8000/health/db | `{"status":"ok"}` si la conexión con Supabase funciona |
| http://127.0.0.1:8000/catalog | Las 4 listas del catálogo (artistas, estilos, tipos de clase y brandings) |
| http://127.0.0.1:8000/videos | Los vídeos que ve el público: solo los listos y publicados |
| http://127.0.0.1:8000/admin/me | Sin token: `{"detail":"Not authenticated"}`. Con el token del administrador: su `user_id` y su `aal` (ver 9.16) |
| http://127.0.0.1:8000/admin/videos | Todos los vídeos, en cualquier estado. Necesita el token del administrador |
| http://127.0.0.1:8000/docs | La documentación interactiva de la API, donde se pueden probar las rutas. Para las de administración (con candado), pegar el token en el botón **Authorize** |

### La API publicada en Railway

Las mismas rutas, cambiando `http://127.0.0.1:8000` por `https://vimeo-backend-production.up.railway.app` (siempre con `https://`, ver 10.2.4). Por ejemplo, https://vimeo-backend-production.up.railway.app/health. Se despliega sola al fusionar una PR en `master` con el CI en verde (ver 10.15). Para probar las rutas de administración, ver 10.18.

---

## 12. Qué falta por hacer

En la tabla, los pasos aparecen en el orden en que se hacen. El paso 5 se hizo antes que el 4.

| Paso | Contenido | Estado |
|---|---|---|
| 3 | Modelos de las tablas y gestión del catálogo (crear, renombrar y borrar artistas, estilos, tipos de clase y branding) | Hecho |
| 5 | Vídeos con Mux: preparar la subida, consultar su estado, editar, borrar, listar para el público y mensajes de error en la consola | Hecho |
| 4 | Login del administrador con Supabase Auth, verificación en dos pasos y protección de las rutas de administración | Hecho |
| — | Plantilla base: un repositorio reutilizable con la configuración y la estructura de este backend | Hecho |
| 6 | Publicación en Railway, aviso automático de Mux cuando un vídeo cambia (webhook), CI con GitHub Actions y Data API apagada | Hecho |
| — | Frontend público y zona de administración | Siguiente (sin diseño) |
| — | Añadir Vimeo como segunda plataforma de vídeo | Pendiente |

---

## 13. Historial de cambios de esta guía

| Fecha | Cambio |
|---|---|
| 2026-12-02 | Primera versión: decisiones de diseño, herramientas, Supabase/Railway y paso 2. |
| 2026-12-04 | Paso 3 (modelos y gestión del catálogo), apartado "Aplicación del patrón de 4 capas al proyecto" y `line-length` a 120. |
| 2026-12-16 | Paso 5 (vídeos con Mux, plataforma de vídeo intercambiable y mensajes de error en la consola). Se actualizan las secciones 1, 2, 3 y 4.4, las notas de 5.5, 5.6, 5.8 y 7.5, y las secciones de arrancar y de lo que falta. |
| 2026-12-21 | Paso 4 (login del administrador con Supabase Auth, verificación en dos pasos y rutas de administración protegidas). Se actualizan las secciones 1, 2, 3, 4.4, 4.5, 5.2 y 8.20, las notas de 7.1 y 8.5, y las secciones de arrancar y de lo que falta. Las antiguas secciones 9, 10 y 11 pasan a ser 10, 11 y 12. |
| 2026-12-23 | Paso 6 (publicación en Railway, aviso automático de Mux con webhook, CI con GitHub Actions y Data API de Supabase apagada). Se actualizan las secciones 1, 2, 4.4, 4.5, 8.4, 8.18, 8.20, 9.16 y 9.17, y las secciones de arrancar y de lo que falta. Las antiguas secciones 10, 11 y 12 pasan a ser 11, 12 y 13. |
| 2026-12-23 | Pasos 6.5 y 6.6: el secreto del webhook vacío cuenta como "no configurado", y la comprobación de la firma lanza errores con nombre propio. Nueva sección 10.21. Se actualizan 10.5.5, 10.6, 10.7, 10.8, 10.11, 10.13, 10.16, 10.18 y 10.20. |
