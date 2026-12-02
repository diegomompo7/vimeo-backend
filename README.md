# vimeo-backend

API (FastAPI) para una plataforma de vídeos de clases de baile alojados en Vimeo. Los datos se guardan en PostgreSQL (Supabase) y el servicio se publica en Railway.

📖 **La explicación completa, paso a paso, está en [docs/GUIA.md](docs/GUIA.md).**

## Requisitos

- [uv](https://docs.astral.sh/uv/) (gestiona Python y las librerías)

## Puesta en marcha

```powershell
uv sync                      # instala las librerías
copy .env.example .env       # y rellena DATABASE_URL
uv run fastapi dev src/vimeo_backend/main.py
```

La documentación interactiva de la API queda en http://127.0.0.1:8000/docs.

## Comandos

| Comando | Para qué |
|---|---|
| `uv run pytest` | Ejecutar los tests |
| `uv run ruff check .` | Revisar el estilo |
| `uv run ruff format .` | Formatear el código |
