# TDAI — Asistente Turístico con IA

Plataforma web de asistencia turística con tres módulos independientes: un chatbot agente con herramientas de búsqueda, un extractor de entidades nombradas desde PDFs y un dashboard interactivo para datos CSV.

**Fase 2 completada para el módulo Chat** — el agente real está operativo con LangGraph + LangChain v1. PDF y Dashboard siguen usando mocks.

---

## Módulos

| Módulo | Ruta | Descripción |
|--------|------|-------------|
| **Chat Agente** | `/chat` | Chatbot conversacional que puede consultar el tiempo, buscar en internet, buscar vuelos/hoteles y recuperar FAQs de monumentos desde una base de datos vectorial |
| **Extractor PDF** | `/pdf` | Sube un PDF y extrae entidades nombradas (lugares, monumentos, personas, fechas, organizaciones, eventos) |
| **Dashboard CSV** | `/dashboard` | Sube un CSV y genera gráficas interactivas configurables (barras, líneas, pastel, dispersión, área) |

---

## Stack tecnológico

**Frontend:** React 18 · TypeScript strict · Vite · TanStack Router · TanStack Query v5 · Redux Toolkit · PrimeReact · TailwindCSS · PapaParse

**Backend:** FastAPI · Pydantic v2 · SQLAlchemy 2 async · Alembic · Celery 5 · Python 3.12+

**Infraestructura:** PostgreSQL 16 · Valkey 9 (Redis-compatible) · ChromaDB

---

## Requisitos

- [uv](https://docs.astral.sh/uv/) ≥ 0.4
- [pnpm](https://pnpm.io/) ≥ 9
- [Docker](https://www.docker.com/) con Compose v2

---

## Inicio rápido

### 1. Infraestructura

```bash
docker compose up -d
```

Levanta PostgreSQL (`:5432`), Valkey (`:6379`) y ChromaDB (`:8000`).

### 2. Backend

```bash
cd backend
cp ../.env.example .env   # edita LLM_*, EMBEDDING_*, TAVILY_API_KEY, AMADEUS_API_*
uv sync
uv run alembic upgrade head
uv run python -m scripts.setup_checkpointer   # crea tablas de LangGraph (una vez)
uv run python -m scripts.seed_faqs            # puebla ChromaDB con FAQs turísticas (una vez)
USE_MOCKS=false uv run uvicorn app.main:app --reload --port 8080
```

API disponible en `http://localhost:8080`. Documentación interactiva en `http://localhost:8080/docs`.

> Para desarrollo offline o sin claves de API, usa `USE_MOCKS=true` (valor por defecto).

### 3. Frontend

```bash
cd frontend
pnpm install
pnpm dev
```

Aplicación disponible en `http://localhost:5173`. Las llamadas a `/api` se redirigen automáticamente al backend.

---

## Variables de entorno

Copia `.env.example` a `backend/.env`. Variables principales:

| Variable | Valor por defecto | Descripción |
|----------|-------------------|-------------|
| `USE_MOCKS` | `true` | `false` activa el agente real en el módulo chat |
| `DATABASE_URL` | `postgresql+asyncpg://tdai:tdai_pass@localhost:5432/tdai_db` | Conexión a PostgreSQL |
| `REDIS_URL` | `redis://localhost:6379/0` | Caché / sesiones (Valkey) |
| `CELERY_BROKER_URL` | `redis://localhost:6379/1` | Broker de Celery (Valkey) |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/2` | Backend de resultados de Celery (Valkey) |
| `LLM_BASE_URL` | `http://localhost:11434/v1` | URL del proveedor LLM (Ollama, vLLM, OpenAI…) |
| `LLM_MODEL_NAME` | `qwen3:8b` | Modelo LLM a usar |
| `LLM_API_KEY` | `ollama` | Clave del proveedor (puede ser cualquier string con Ollama) |
| `EMBEDDING_BASE_URL` | `http://localhost:11434/v1` | URL del proveedor de embeddings |
| `EMBEDDING_MODEL_NAME` | `nomic-embed-text` | Modelo de embeddings |
| `EMBEDDING_API_KEY` | `ollama` | Clave del proveedor de embeddings |
| `TAVILY_API_KEY` | *(vacío)* | Clave para búsqueda web (https://tavily.com) |
| `AMADEUS_API_KEY` | *(vacío)* | Clave Amadeus para vuelos (https://developers.amadeus.com) |
| `AMADEUS_API_SECRET` | *(vacío)* | Secreto Amadeus |

---

## Comandos de desarrollo

### Backend

```bash
# Servidor modo mock (sin claves externas)
uv run uvicorn app.main:app --reload --port 8080

# Servidor con agente real
USE_MOCKS=false uv run uvicorn app.main:app --reload --port 8080

# Bootstrap del agente (ejecutar una vez, tras alembic upgrade head)
uv run python -m scripts.setup_checkpointer
uv run python -m scripts.seed_faqs

# Smoke test del agente sin servidor HTTP
USE_MOCKS=false uv run python -m scripts.smoke_agent

# Worker de Celery
uv run celery -A app.tasks.celery_app worker --loglevel=info

# Migraciones
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "descripción"

# Linting y formato
uv run ruff check .
uv run ruff format .
```

### Frontend

```bash
pnpm dev          # servidor de desarrollo (puerto 5173)
pnpm build        # build de producción
pnpm type-check   # verificación de tipos sin emitir
pnpm lint         # ESLint
```

### Infraestructura

```bash
docker compose up -d        # levantar servicios
docker compose down -v      # parar y eliminar volúmenes
docker compose logs -f      # ver logs
```

---

## Estructura del proyecto

```
.
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Routers: chat.py, pdf.py, dashboard.py
│   │   ├── agents/          # travel_agent.py (stub — fase 2)
│   │   ├── core/            # config.py, database.py
│   │   ├── models/          # Modelos SQLAlchemy
│   │   ├── schemas/         # Schemas Pydantic (request/response)
│   │   ├── services/        # mock_*_service.py
│   │   └── tasks/           # celery_app.py
│   └── alembic/             # Migraciones de BD
├── frontend/
│   └── src/
│       ├── app/             # store.ts, router.tsx
│       ├── features/
│       │   ├── chat/        # ChatWindow, MessageBubble, ToolCallBadge
│       │   ├── pdf-extractor/   # PdfPage, EntityCard, EntityTable
│       │   └── dashboard/   # DashboardPage, ChartSelector, DynamicChart
│       └── shared/
│           ├── components/  # Layout, Sidebar, LoadingOverlay
│           ├── mocks/       # Datos de referencia (no usados por la UI directamente)
│           └── types/       # Tipos TypeScript compartidos
└── docker-compose.yml
```

---

## API

Todos los endpoints bajo `/api/v1`. Con `USE_MOCKS=true` los datos son simulados con latencia realista.

```
POST /api/v1/chat/message              # Envía mensaje al agente
GET  /api/v1/chat/sessions/{id}        # Recupera historial de sesión

POST /api/v1/pdf/extract               # Sube PDF y extrae entidades
GET  /api/v1/pdf/{job_id}              # Consulta estado de extracción

POST /api/v1/dashboard/parse           # Sube CSV e infiere columnas
GET  /api/v1/dashboard/datasets/{id}   # Recupera dataset persistido
```

---

## Herramientas del agente

El chatbot dispone de cuatro herramientas reales que se muestran como badges desplegables en la interfaz:

| Herramienta | Proveedor | Clave necesaria |
|-------------|-----------|-----------------|
| `weather_search` | Open-Meteo | — |
| `web_search` | Tavily | `TAVILY_API_KEY` |
| `travel_search` | Amadeus self-service | `AMADEUS_API_KEY` + `AMADEUS_API_SECRET` |
| `faq_vector_search` | ChromaDB RAG + embeddings | `EMBEDDING_*` vars |

---

## Roadmap

- **Fase 1:** Mock-first — interfaces completas con datos simulados ✅
- **Fase 2 chat:** Agente real (LangGraph + LangChain v1), cuatro herramientas, ChromaDB RAG ✅
- **Fase 2 PDF/Dashboard:** Extracción PDF con LLM, Celery async, persistencia
- **Fase 3:** Authentik (OIDC), Traefik (TLS), NGINX (load balancer)
- **Fase 4:** Tests (Vitest + pytest), OpenTelemetry, logging estructurado
