# Guía del proyecto vimeo-backend

Esta guía explica, paso a paso y sin dar nada por sabido, cómo está construido este proyecto y por qué. Se actualiza cada vez que se añade algo nuevo.

**Última actualización:** paso 3 (modelos de las tablas y gestión del catálogo).

---

## Índice

1. [Qué es este proyecto](#1-qué-es-este-proyecto)
2. [Palabras que conviene conocer](#2-palabras-que-conviene-conocer)
3. [Paso 0 — Las decisiones de diseño](#3-paso-0--las-decisiones-de-diseño)
4. [Paso 1 — Herramientas e infraestructura](#4-paso-1--herramientas-e-infraestructura)
5. [Paso 2 — La base del proyecto](#5-paso-2--la-base-del-proyecto)
6. [Aplicación del patrón de 4 capas al proyecto](#6-aplicación-del-patrón-de-4-capas-al-proyecto)
7. [Paso 3 — Modelos de las tablas y gestión del catálogo](#7-paso-3--modelos-de-las-tablas-y-gestión-del-catálogo)
8. [Cómo arrancar y comprobar el proyecto](#8-cómo-arrancar-y-comprobar-el-proyecto)
9. [Qué falta por hacer](#9-qué-falta-por-hacer)
10. [Historial de cambios de esta guía](#10-historial-de-cambios-de-esta-guía)

---

## 1. Qué es este proyecto

Una plataforma de vídeos de clases de baile. Los vídeos se guardan en **Vimeo** y la gente los ve desde una web.

Hay tres piezas:

| Pieza | Qué hace | Estado |
|---|---|---|
| **Este backend** (servidor) | Guarda la información de cada vídeo, gestiona el catálogo (artistas, estilos…) y se comunica con Vimeo | En construcción |
| **Frontend público** (web) | Donde la gente ve y filtra los vídeos | Pendiente (sin diseño todavía) |
| **Zona de administración** | Donde el administrador sube vídeos y gestiona el catálogo | Pendiente |

### Cómo se sube un vídeo (el plan completo)

1. El administrador inicia sesión en la zona de administración.
2. Rellena el título, la descripción, el artista, el estilo, el tipo de clase y el branding, y elige el archivo.
3. El backend le pide a Vimeo un "enlace de subida" y guarda los datos del vídeo en la base de datos.
4. El navegador sube el archivo **directamente a Vimeo** usando ese enlace. El vídeo no pasa por nuestro servidor, que así no se satura con archivos grandes.
5. Vimeo procesa el vídeo. El backend pregunta a Vimeo cómo va y, cuando termina, lo marca como "listo".
6. La web pública muestra los vídeos listos y los reproduce con el reproductor oficial de Vimeo.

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

---

## 3. Paso 0 — Las decisiones de diseño

| Decisión | Elección | Por qué |
|---|---|---|
| Lenguaje y framework del backend | **Python + FastAPI** | FastAPI es moderno, rápido y genera documentación automática de la API. |
| Dónde se guardan los vídeos | **Vimeo** | Se encarga del almacenamiento, la conversión y la reproducción. |
| Cómo se sube el archivo | **Directo del navegador a Vimeo** | El servidor no tiene que cargar con archivos de varios GB. |
| Base de datos | **PostgreSQL en Supabase** | PostgreSQL es una base de datos muy fiable. Supabase nos la da alojada en internet. |
| Dónde se publica el backend | **Railway** | Un servicio que ejecuta el backend en internet. |
| Quién sube vídeos | **Un único administrador** | Su usuario y contraseña irán en la configuración (no hace falta una tabla de usuarios). |
| Plan de Vimeo | **Lo decide el cliente** | Por eso la privacidad de los vídeos será una opción configurable, no algo fijo en el código. |

### Librerías elegidas

| Librería | Para qué sirve |
|---|---|
| `fastapi[standard]` | El framework de la API, más el servidor para ejecutarla. |
| `sqlalchemy[asyncio]` | Para leer y escribir en la base de datos desde Python sin escribir SQL a mano. |
| `asyncpg` | El "conector" que permite a Python hablar con PostgreSQL de forma asíncrona. |
| `pydantic-settings` | Lee la configuración (variables de entorno y `.env`) y comprueba que no falte nada. |
| `httpx` | Para hacer peticiones a la API de Vimeo. (Se eligió en lugar de PyVimeo porque PyVimeo no es asíncrono.) |
| `pyjwt` | Para crear y comprobar el "pase" (token) del administrador tras iniciar sesión. |
| `pwdlib[argon2]` | Para guardar la contraseña cifrada, nunca en texto plano. |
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
| `vimeo_id` | texto, obligatorio, único | El identificador del vídeo en Vimeo. Es lo que usa el reproductor. |
| `title` | texto, obligatorio | Título. |
| `description` | texto, opcional | Descripción. |
| `status` | texto, por defecto `uploading` | En qué punto está: `uploading` (subiendo), `processing` (Vimeo lo está procesando), `ready` (listo) o `error`. La base de datos rechaza cualquier otro valor. |
| `is_published` | sí/no, por defecto sí | Permite ocultar un vídeo al público sin borrarlo. |
| `duration_seconds` | número, opcional | Duración. Se rellena cuando Vimeo termina de procesar. |
| `thumbnail_url` | texto, opcional | Dirección de la miniatura que genera Vimeo. |
| `size_bytes` | número, obligatorio | Tamaño del archivo. |
| `artist_id`, `style_id`, `class_type_id`, `branding_id` | número, obligatorio | Claves foráneas a las tablas de catálogo. No se puede borrar un artista (o estilo…) si algún vídeo lo usa. |
| `created_at` / `updated_at` | fecha y hora | Cuándo se creó y cuándo se modificó por última vez. |

**Seguridad (RLS):** está activada en todas las tablas sin reglas. Esto bloquea el acceso desde la API pública de Supabase; nuestro backend entra con el usuario de la base de datos y sí tiene acceso.

### 4.5 Railway

- Se comprobó que Railway puede conectarse a Supabase con un servicio de prueba temporal.
- Pendiente: borrar ese servicio de prueba, crear un servicio vacío con la variable `DATABASE_URL` y, cuando el backend esté listo, conectar el repositorio.

> ⚠️ No conectar el repositorio a Railway hasta que las rutas de administración estén protegidas con login.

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

> En el paso 3 se añaden a `main.py` las rutas del catálogo (ver 7.10).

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

> `/health/db` no tiene test automático porque necesita la base de datos real. Se comprueba a mano (ver sección 8).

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

> ⚠️ De momento, las rutas `/admin/...` **no están protegidas**: cualquiera que conozca la dirección puede usarlas. Se protegen en el paso 4.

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
> **Pendiente para el paso 5:** la tabla de Supabase tiene dos columnas más que este modelo todavía no describe: `duration_seconds` (número opcional) y `size_bytes` (número grande **obligatorio**). Habrá que añadirlas antes de guardar vídeos.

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

## 8. Cómo arrancar y comprobar el proyecto

Todos los comandos se ejecutan en la terminal, dentro de la carpeta `vimeo-backend`.

### Primera vez en un ordenador nuevo

1. Instalar uv: `winget install --id=astral-sh.uv -e` y reiniciar VS Code.
2. Instalar las librerías del proyecto: `uv sync`.
3. Copiar `.env.example` como `.env` y rellenar la `DATABASE_URL` real.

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
| http://127.0.0.1:8000/docs | La documentación interactiva de la API, donde se pueden probar las rutas |

---

## 9. Qué falta por hacer

| Paso | Contenido | Estado |
|---|---|---|
| 3 | Modelos de las tablas y gestión del catálogo (crear, renombrar y borrar artistas, estilos, tipos de clase y branding) | Hecho |
| 4 | Login del administrador y protección de las rutas de administración | Siguiente |
| 5 | Vídeos: preparar la subida a Vimeo, consultar su estado, editar, borrar y listar para el público | Pendiente |
| 6 | Publicación en Railway | Pendiente |
| — | Frontend público y zona de administración | Pendiente (sin diseño) |

> Antes del paso 5 hay que añadir al modelo `Video` las columnas `duration_seconds` y `size_bytes` (ver 7.5).

---

## 10. Historial de cambios de esta guía

| Fecha | Cambio |
|---|---|
| 2026-12-02 | Primera versión: decisiones de diseño, herramientas, Supabase/Railway y paso 2. |
| 2026-12-04 | Paso 3 (modelos y gestión del catálogo), apartado "Aplicación del patrón de 4 capas al proyecto" y `line-length` a 120. |
