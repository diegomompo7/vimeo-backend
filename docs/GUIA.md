# Guía del proyecto vimeo-backend

Esta guía explica, paso a paso y sin dar nada por sabido, cómo está construido este proyecto y por qué. Se actualiza cada vez que se añade algo nuevo.

**Última actualización:** paso 2 (base del proyecto conectada a la base de datos).

---

## Índice

1. [Qué es este proyecto](#1-qué-es-este-proyecto)
2. [Palabras que conviene conocer](#2-palabras-que-conviene-conocer)
3. [Paso 0 — Las decisiones de diseño](#3-paso-0--las-decisiones-de-diseño)
4. [Paso 1 — Herramientas e infraestructura](#4-paso-1--herramientas-e-infraestructura)
5. [Paso 2 — La base del proyecto](#5-paso-2--la-base-del-proyecto)
6. [Cómo arrancar y comprobar el proyecto](#6-cómo-arrancar-y-comprobar-el-proyecto)
7. [Qué falta por hacer](#7-qué-falta-por-hacer)
8. [Historial de cambios de esta guía](#8-historial-de-cambios-de-esta-guía)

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
line-length = 88
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "ASYNC"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

| Línea | Qué hace |
|---|---|
| `[tool.ruff]` | Empieza la configuración de Ruff, la herramienta de estilo. |
| `line-length = 88` | Ninguna línea de código puede pasar de 88 caracteres (el estándar en Python). |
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
2  from pydantic_settings import BaseSettings, SettingsConfigDict
3
4
5  class Settings(BaseSettings):
6      model_config = SettingsConfigDict(env_file=".env", extra="ignore")
7
8      database_url: str
9
10     @property
11     def async_database_url(self) -> str:
12         """Return DATABASE_URL using the asyncpg driver required by SQLAlchemy."""
13         for prefix in ("postgresql://", "postgres://"):
14             if self.database_url.startswith(prefix):
15                 return "postgresql+asyncpg://" + self.database_url.removeprefix(prefix)
16         return self.database_url
17
18
19 @lru_cache
20 def get_settings() -> Settings:
21     return Settings()
```

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `lru_cache`, una herramienta incluida en Python que guarda en memoria el resultado de una función. |
| 2 | Trae `BaseSettings` (la clase que sabe leer la configuración) y `SettingsConfigDict` (para escribir sus opciones) de la librería `pydantic-settings`. |
| 5 | Crea la clase `Settings`, que hereda de `BaseSettings`. Al crearla, lee automáticamente las variables de entorno y, si no están, el archivo `.env`. |
| 6 | Opciones: leer el archivo `.env` y, si contiene variables que la clase no conoce, ignorarlas en vez de dar error. |
| 8 | Declara que existe la variable `DATABASE_URL` y que es texto **obligatorio**. Si falta, el programa no arranca y avisa de cuál falta. |
| 10 | `@property` convierte la función de abajo en algo que se lee como un dato: `settings.async_database_url` (sin paréntesis). |
| 11 | Define `async_database_url`, que devuelve un texto (`-> str`). |
| 12 | Un comentario de documentación que explica qué hace la función. |
| 13 | Recorre los dos formatos posibles de la dirección: `postgresql://` y `postgres://`. |
| 14 | Si la dirección empieza por uno de ellos… |
| 15 | …lo cambia por `postgresql+asyncpg://`. Ese `+asyncpg` le dice a SQLAlchemy qué conector usar. |
| 16 | Si no empieza por ninguno, devuelve la dirección tal cual. |
| 19 | `@lru_cache`: la primera vez que se llama a `get_settings()` lee la configuración; las siguientes devuelve lo ya leído, sin volver a abrir el `.env`. |
| 20-21 | `get_settings()` crea y devuelve la configuración. Es la forma en que el resto del código pide la configuración. |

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
20     session_factory: async_sessionmaker[AsyncSession] = (
21         request.app.state.session_factory
22     )
23     async with session_factory() as session:
24         yield session
25
26
27 SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

Dos ideas clave antes de leerlo:

- **Engine:** mantiene un grupo de conexiones abiertas con la base de datos (un *pool*). Abrir una conexión es lento, así que se reutilizan.
- **Sesión:** la "conversación" con la base de datos durante una petición. Cada petición a la API tiene la suya y se cierra al terminar.

| Línea | Qué hace y por qué |
|---|---|
| 1 | Trae `AsyncGenerator`, un **tipo** que describe una función asíncrona que entrega valores con `yield`. Solo sirve para documentar; no cambia lo que hace el programa. |
| 2 | Trae `Annotated`, que permite añadir información extra a un tipo. |
| 4 | Trae de FastAPI `Depends` (el sistema que "inyecta" cosas en las rutas automáticamente) y `Request` (la petición que está llegando). |
| 5-10 | Trae de SQLAlchemy cuatro piezas: `create_async_engine` (crea el engine), `AsyncEngine` (su tipo), `async_sessionmaker` (la fábrica de sesiones) y `AsyncSession` (el tipo de una sesión). Los paréntesis solo sirven para repartir el import en varias líneas. |
| 12 | Trae nuestra clase `Settings` de `config.py`. |
| 15 | Define `create_engine`, que recibe la configuración y devuelve un engine. |
| 16 | Crea el engine con la dirección de la base de datos. `pool_pre_ping=True` comprueba que cada conexión sigue viva antes de usarla, porque el *pooler* de Supabase cierra las que llevan tiempo paradas. |
| 19 | Define `get_session`, que recibe la petición y entrega una sesión. |
| 20-22 | Recoge la fábrica de sesiones que se guardó en la aplicación al arrancar (ver `main.py`). |
| 23 | Crea una sesión nueva. `async with` garantiza que se cierre al terminar, aunque haya un error. |
| 24 | `yield` entrega la sesión a la ruta. Cuando la ruta termina, la función continúa y la sesión se cierra. |
| 27 | `SessionDep` es un atajo: en cualquier ruta, escribir `session: SessionDep` hace que FastAPI llame a `get_session` y nos pase la sesión. |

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

> `/health/db` no tiene test automático porque necesita la base de datos real. Se comprueba a mano (ver sección 6).

---

## 6. Cómo arrancar y comprobar el proyecto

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
| http://127.0.0.1:8000/docs | La documentación interactiva de la API, donde se pueden probar las rutas |

---

## 7. Qué falta por hacer

| Paso | Contenido | Estado |
|---|---|---|
| 3 | Modelos de las tablas y gestión del catálogo (crear, renombrar y borrar artistas, estilos, tipos de clase y branding) | Siguiente |
| 4 | Login del administrador y protección de las rutas de administración | Pendiente |
| 5 | Vídeos: preparar la subida a Vimeo, consultar su estado, editar, borrar y listar para el público | Pendiente |
| 6 | Publicación en Railway | Pendiente |
| — | Frontend público y zona de administración | Pendiente (sin diseño) |

---

## 8. Historial de cambios de esta guía

| Fecha | Cambio |
|---|---|
| 2026-12-02 | Primera versión: decisiones de diseño, herramientas, Supabase/Railway y paso 2. |
