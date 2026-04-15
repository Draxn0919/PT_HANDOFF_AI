# PT Handoff AI — Voice Agent para onboarding Rappi

Agente conversacional **voice-first** que joinea un Google Meet como bot, escucha al aliado, razona con Claude + tools sobre la DB del portal, **navega el portal y el deck en vivo** en la pantalla compartida, y responde por voz.

**Stack:** Recall.ai (meeting bot) · ElevenLabs (STT/TTS) · Anthropic Claude + LangGraph (agente) · LangSmith (tracing) · PostgreSQL · LocalStack S3 · Airflow (ETL) · React/Vite + Vercel (portal + deck + `/mirror`).

---

## TL;DR demo (después del setup)

```powershell
# 1) ngrok expone el WS (único tunnel, sirve wss + https para el mirror)
ngrok http 8765
# → copiar URL y poner en .env como wss://... (RECALL_WS_PUBLIC_URL)

# 2) recrear scheduler con la nueva URL
docker-compose up -d --force-recreate handoff-scheduler

# 3) abrir Google Meet → agendar meeting en la DB
docker-compose exec postgres psql -U postgres -d handoff_db -c "UPDATE meetings SET meeting_link='<tu-meet-url>', scheduled_at=NOW()+INTERVAL '1 minute', status='scheduled' WHERE meeting_id=(SELECT MAX(meeting_id) FROM meetings);"

# 4) ver logs y esperar — el bot entra solo
docker-compose logs -f handoff-scheduler
```

---

## Arquitectura

```
┌────────────────┐     ┌──────────────────────┐     ┌──────────────┐
│  Google Meet   │◄───►│  Recall.ai bot       │◄───►│  LangGraph   │
│  (aliado)      │     │  WS audio + camera   │     │  agent       │
└──────┬─────────┘     └──────────┬───────────┘     └──────┬───────┘
       │ ve /mirror               │                        │
       │ (iframe polling)         ▼                        ▼
       │                  ┌────────────┐           ┌──────────────┐
       │                  │ ElevenLabs │           │  Postgres +  │
       │                  │  STT + TTS │           │  S3 (LS) +   │
       │                  └────────────┘           │  Playwright  │
       ▼                                           │     MCP      │
┌────────────┐                                     └──────────────┘
│  Vercel    │
│ /mirror    │◄──── polling /view/{id} (aiohttp :8765) ◄─ agente publica
└────────────┘                                              estado
                              (mismo tunnel ngrok sirve wss:// + https://)
```

Flujo por sesión:
1. **Scheduler** (poll DB) detecta meeting con `status='scheduled'` dentro de la ventana y dispara el runner.
2. **Runner** levanta server unificado en `:8765` (WS de Recall + HTTP de view-state), crea bot de Recall apuntando a `wss://<ngrok>/` y a `https://<vercel>/mirror?session=<id>&stateUrl=<ngrok>` como cámara.
3. **Pipeline**: audio PCM del meet → ElevenLabs STT → LangGraph (tools de DB/S3 + Playwright MCP + `publish_view`) → ElevenLabs TTS → `/output_audio` de Recall.
4. **Screenshare dinámico**: cada vez que el agente llama `portal_navigate_section`, `slides_open/next`, o `publish_view`, escribe estado en el server local. La página `/mirror` (embebida como cámara del bot) hace polling y actualiza el iframe → el aliado ve en vivo.
5. Al cierre: transcript a S3, checklist + outcome en `handoff_sessions`, trace completa en LangSmith.

---

## Pre-requisitos

### Software local
- **Docker Desktop** (Windows) con WSL2 activado
- **Python 3.12+** con `uv` o `pip`
- **ngrok** (para exponer el WS público de Recall): `winget install ngrok.ngrok` + `ngrok config add-authtoken <token>`
- (Opcional) **cloudflared** si no querés usar Vercel para el deck

### Cuentas y API keys
Vas a necesitar crear cuenta y sacar key en:
- [console.anthropic.com](https://console.anthropic.com/settings/keys) → `ANTHROPIC_API_KEY` (con saldo — min USD 5)
- [recall.ai](https://www.recall.ai) → `RECALL_API_KEY`
- [elevenlabs.io](https://elevenlabs.io/app/settings/api-keys) → `ELEVENLABS_API_KEY` + elegir una voz (Voice ID)
- [smith.langchain.com](https://smith.langchain.com/settings) → `LANGSMITH_API_KEY`

---

## Setup inicial (primera vez)

### 1. Clonar y configurar `.env`

```powershell
git clone <este-repo>
cd PT_Handoff_AI
cp .env.example .env
# Editá .env y rellená las 4 keys (Anthropic, Recall, ElevenLabs, LangSmith).
# RECALL_WS_PUBLIC_URL y MIRROR_BASE_URL se completan en pasos 4 y 5.
```

Ver [`.env.example`](.env.example) para el listado completo de variables.

### 2. Levantar la infra

```powershell
docker-compose up -d
```

Levanta: `postgres`, `localstack`, `airflow-webserver`, `airflow-scheduler`, `handoff-scheduler`, `portal-partners`, `playwright-mcp`.

Verificá que todo esté healthy:

```powershell
docker-compose ps
```

### 3. Cargar datos (ETL)

Abrí Airflow: http://localhost:8080 (user/pass: `admin`/`admin`).

Ejecutá el DAG **`etl_aliados_handoff`** (Play button). Carga los aliados del CSV a Postgres y crea buckets S3.

Verificá:

```powershell
docker-compose exec postgres psql -U postgres -d handoff_db -c "SELECT COUNT(*) FROM stores;"
docker-compose exec postgres psql -U postgres -d handoff_db -c "SELECT COUNT(*) FROM meetings;"
```

Debería devolver 7 aliados y 7 meetings.

### 4. Levantar ngrok (para el WS de Recall)

En una terminal aparte:

```powershell
ngrok http 8765
```

Copiá la URL `https://XXXX.ngrok-free.app` y cambiala a `wss://XXXX.ngrok-free.app` en tu `.env` (`RECALL_WS_PUBLIC_URL`).

**Importante:** cada vez que reinicies ngrok la URL cambia. Actualizala en `.env` y recreá el contenedor:

```powershell
docker-compose up -d --force-recreate handoff-scheduler
```

### 5. Deployar el portal + deck + mirror a Vercel

El portal vive en `portal-partners/` (React/Vite). Sirve:
- `/` — dashboard, catalog, payments, disputes, schedules, support
- `/deck` — presentación (Reveal.js) que usa el agente en el paso final
- `/mirror?session=<id>&stateUrl=<ngrok>` — **pantalla espejo** que el bot proyecta como cámara; hace polling al `stateUrl` y embebe la ruta activa en un iframe

```powershell
cd portal-partners
npm install -g vercel
vercel --prod
```

Pegá la URL que te da Vercel en `.env` → `MIRROR_BASE_URL=https://tu-proyecto.vercel.app`. El agente deriva automáticamente `https://<vercel>/mirror?...` como cámara del bot.

---

## Ejecutar una sesión de handoff (flujo típico)

### 1. Abrí un meeting en Google Meet
Creá una sala en https://meet.google.com, copiá el link (ej: `https://meet.google.com/abc-defg-hij`).

### 2. Actualizá la meeting en la DB

```powershell
docker-compose exec postgres psql -U postgres -d handoff_db -c "UPDATE meetings SET meeting_link='https://meet.google.com/abc-defg-hij', scheduled_at = NOW() + INTERVAL '2 minutes', status='scheduled' WHERE meeting_id=(SELECT MAX(meeting_id) FROM meetings WHERE store_id='STR011');"
```

### 3. Entrá vos al meet (como el "aliado")
Usá una cuenta humana. El bot va a entrar solo en ~1-2 min (después de `scheduled_at`).

### 4. Seguí los logs

```powershell
docker-compose logs -f handoff-scheduler
```

Vas a ver:
- `Sesion iniciada: <uuid>`
- `[WS] Server escuchando en 0.0.0.0:8765`
- `Recall bot creado: id=...`
- `[WS] Bot de Recall conectado desde ...`
- `User (mixed) → <lo que dijiste>`
- `Agent → <respuesta corta>`
- `Recall bot XXX → audio enviado (N bytes mp3)` ← el bot habló en el meet

### 5. Tracing
Las ejecuciones del agente aparecen en https://smith.langchain.com/o/\<tu-org\>/projects/p/handoff-agent con tags por `session:`, `store:`, `meeting:`.

---

## Comandos útiles

### Gestión de bots
```powershell
# Listar y matar TODOS los bots activos
python scripts/kill_all_bots.py

# Matar un bot específico
python scripts/stop_recall_bot.py <bot_id>

# Crear un bot ad-hoc para probar el WS (sin pasar por el scheduler)
python scripts/create_bot_realtime.py wss://XXXX.ngrok-free.app https://meet.google.com/abc
```

### Reset / cleanup

```powershell
# Soft reset (no borra datos)
python scripts/kill_all_bots.py
docker-compose exec postgres psql -U postgres -d handoff_db -c "UPDATE handoff_sessions SET outcome='abandoned', ended_at=NOW() WHERE outcome IS NULL; UPDATE meetings SET status='abandoned' WHERE status='in_progress';"
docker-compose restart handoff-scheduler

# Hard reset (borra toda la DB y S3, re-correr ETL)
docker-compose down -v
docker-compose up -d
# Luego disparar el DAG etl_aliados_handoff desde Airflow
```

### Update de código

```powershell
# Cambios en src/* (scheduler/runner/agente)
docker-compose build handoff-scheduler
docker-compose up -d --force-recreate handoff-scheduler

# Cambios en portal-partners
docker-compose build portal-partners
docker-compose up -d --force-recreate portal-partners
# + redeploy a Vercel si usás screenshare
cd portal-partners && vercel --prod

# Cambios solo en .env (sin cambios de código)
docker-compose up -d --force-recreate handoff-scheduler
```

### Debug

```powershell
# Ver env vars dentro del contenedor
docker-compose exec handoff-scheduler python -c "from src.config.settings import settings; print('ANT:', bool(settings.anthropic_api_key)); print('LS:', bool(settings.langsmith_api_key)); print('RECALL:', bool(settings.recall_api_key)); print('WS:', settings.recall_ws_public_url); print('DECK:', settings.deck_url_public)"

# Ver meetings
docker-compose exec postgres psql -U postgres -d handoff_db -c "SELECT meeting_id, store_id, scheduled_at, status FROM meetings ORDER BY scheduled_at DESC LIMIT 10;"

# Ver sesiones activas
docker-compose exec postgres psql -U postgres -d handoff_db -c "SELECT session_id, store_id, outcome, started_at FROM handoff_sessions ORDER BY started_at DESC LIMIT 10;"

# Smoke test de Recall
docker-compose exec handoff-scheduler python scripts/test_recall.py

# Smoke test de Anthropic
docker-compose exec handoff-scheduler python -c "import os, httpx; r = httpx.post('https://api.anthropic.com/v1/messages', headers={'x-api-key': os.environ['ANTHROPIC_API_KEY'], 'anthropic-version': '2023-06-01', 'content-type': 'application/json'}, json={'model':'claude-haiku-4-5-20251001','max_tokens':20,'messages':[{'role':'user','content':'ping'}]}, timeout=15); print(r.status_code, r.text[:200])"
```

### Dry-run (wiring sin Recall/ElevenLabs)

Para validar que el agente, DB, S3 y LangGraph están bien cableados **sin** crear bot:

```powershell
# En .env: HANDOFF_SCHEDULER_DRY_RUN=true
docker-compose up -d --force-recreate handoff-scheduler
# Re-schedulear una meeting → el runner arranca, carga contexto, cierra con outcome=dry_run
```

---

## Problemas comunes

| Síntoma | Causa | Fix |
|---|---|---|
| `Name or service not known` | `RECALL_API_BASE_URL` mal seteada en `.env` | Debe ser `https://us-east-1.recall.ai`, sin comillas ni espacios |
| `credit balance too low` (Anthropic) | Sin saldo en la cuenta | Cargar en console.anthropic.com/settings/billing |
| Bot entra al meet pero no habla | `ELEVENLABS_VOICE_ID` vacío o inválido | Verificar en https://elevenlabs.io/app/voice-library |
| `duplicate key value violates unique constraint "meetings_store_schedule_uq"` | Intentás hacer UPDATE con timestamp que ya existe | Usar `+ INTERVAL 'N minutes M seconds'` diferente, o filtrar por `meeting_id=MAX(...)` |
| Recall 400 `Cannot specify realtime endpoint events for artifacts that are not configured` | Falta `audio_mixed_raw: {}` en `recording_config` | Ya está en el código; si tocaste `bot_client.py` revisá que esté |
| El scheduler no dispara la sesión | `scheduled_at` fuera de la ventana (default 5 min) o `status != 'scheduled'` | Ver `SCHEDULER_MEETING_WINDOW_MINUTES` y chequear DB |
| Cambié `.env` pero el contenedor usa la vieja | `docker-compose up -d` no recrea si nada cambió | Usar `--force-recreate` |

---

## Estructura del código

```
src/
├── agent/
│   ├── handoff_agent.py      # Grafo LangGraph (ReAct)
│   ├── prompts.py             # System prompt del agente
│   ├── session_manager.py     # Start/end de sesiones en DB + S3
│   ├── tools.py               # HandoffToolRuntime (9 tools de DB/S3)
│   ├── tools_portal.py        # Tools de navegación del portal (Playwright MCP)
│   ├── tools_slides.py        # Tools de control de slides
│   ├── context_loader.py      # Carga contexto inicial del aliado
│   └── handoff_state.py       # Estado TypedDict
├── meeting/
│   ├── bot_client.py          # Cliente HTTP Recall.ai (create_bot, send_audio, stop_bot)
│   ├── audio_ws.py            # WebSocket server (parsea eventos de Recall)
│   ├── stt.py                 # ElevenLabs Speech-to-Text
│   ├── tts.py                 # ElevenLabs Text-to-Speech (MP3)
│   └── pipeline.py            # Loop principal por sesión (STT ↔ agente ↔ TTS)
├── runner/
│   └── session_runner.py      # Entrypoint async por sesión
├── scheduler/
│   └── scheduler.py           # Poll DB + dispara runner cuando toca
├── etl/
│   └── load.py                # CSV → PostgreSQL
├── db/
│   └── schema.sql             # DDL
├── config/settings.py         # Pydantic settings (.env)
└── observability/
    └── langsmith_setup.py     # Configura LangChain tracing

scripts/
├── kill_all_bots.py           # Mata todos los bots activos en Recall
├── stop_recall_bot.py         # Mata un bot específico
├── create_bot_realtime.py     # Crea un bot de test (sin scheduler)
├── probe_recall_ws.py         # WS server standalone para debug
└── test_recall.py             # Smoke test API Recall

portal-partners/               # Mockup React/Vite — portal + deck (/deck)
dags/                          # Airflow DAGs (ETL)
docker/                        # Dockerfiles + requirements
```

---

## Variables de entorno (referencia completa)

| Variable | Requerida | Descripción |
|---|---|---|
| `ANTHROPIC_API_KEY` | Sí | Key de Claude (con saldo) |
| `ANTHROPIC_MODEL` | No | Default `claude-sonnet-4-20250514` |
| `RECALL_API_KEY` | Sí | Token de Recall.ai |
| `RECALL_API_BASE_URL` | Sí | `https://us-east-1.recall.ai` (u otra región) |
| `RECALL_BOT_NAME` | No | Nombre visible del bot en el meet |
| `RECALL_WS_PUBLIC_URL` | Sí | URL wss pública de ngrok (cambia cada reinicio) |
| `ELEVENLABS_API_KEY` | Sí | Key de ElevenLabs |
| `ELEVENLABS_VOICE_ID` | Sí | ID de la voz elegida |
| `ELEVENLABS_MODEL_ID_STT` | No | Default `scribe_v1` |
| `ELEVENLABS_MODEL_ID_TTS` | No | Default `eleven_multilingual_v2` |
| `LANGSMITH_API_KEY` | No (recomendado) | Tracing |
| `LANGSMITH_PROJECT` | No | Default `handoff-agent` |
| `MIRROR_BASE_URL` | No (recomendado) | URL pública del portal en Vercel — habilita screenshare dinámico via `/mirror` |
| `DECK_URL_PUBLIC` | No | Fallback: URL fija del deck si `MIRROR_BASE_URL` no está seteada |
| `HANDOFF_SCHEDULER_DRY_RUN` | No | `true` para saltear Recall/ElevenLabs y validar wiring |
| `SCHEDULER_POLL_INTERVAL_SECONDS` | No | Default 30 |
| `SCHEDULER_MEETING_WINDOW_MINUTES` | No | Default 5 |

---

## Demo paso a paso (para presentación)

1. **Verificar infra:** `docker-compose ps` → todos healthy
2. **Verificar env:** el comando de debug de arriba — todas las keys deben estar
3. **Levantar ngrok:** `ngrok http 8765` → actualizar `.env` con la URL
4. **Force recreate:** `docker-compose up -d --force-recreate handoff-scheduler`
5. **Matar bots viejos:** `python scripts/kill_all_bots.py`
6. **Abrir Meet** con tu cuenta humana, copiar link
7. **Schedulear:** UPDATE meetings (ver sección "Ejecutar una sesión")
8. **Seguir logs:** `docker-compose logs -f handoff-scheduler`
9. **Esperar 1-2 min** → bot entra al meet, comparte pantalla (deck de Vercel)
10. **Hablar:** saludarlo, contestar preguntas. El bot responde por voz, navega el deck, y actualiza la DB según la conversación
11. **Cerrar:** dejar que llegue al paso 8 o colgar — el transcript queda en S3 (`localstack`) y el outcome en `handoff_sessions`
12. **Mostrar LangSmith:** la trace completa con todos los tool calls y latencias

---

## Limitaciones conocidas

- El WS real-time de Recall es **solo lectura**; el bot habla via endpoint separado `/output_audio/` (archivo MP3 completo, no streaming)
- No hay barge-in real: mientras el bot habla ignoramos la entrada (sleep estimado por longitud del texto)
- `InMemorySaver` como checkpointer de LangGraph — memoria conversacional se pierde si el proceso muere
- STT batch por ventana de 4s (no streaming) — latencia perceptible
- Un solo bot/sesión por vez en el scheduler (no concurrente)
