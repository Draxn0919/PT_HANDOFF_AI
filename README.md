# PT Handoff AI

Agente conversacional de Handoff para aliados Rappi: pipeline ETL (Airflow), datos en PostgreSQL, LocalStack (S3) y núcleo del agente en Python (LangGraph + Anthropic).

La especificación del reto está en [`data/prueba_tecnica_handoff_ai.md`](data/prueba_tecnica_handoff_ai.md).

---

## Estado actual del código (resumen)

| Área | Qué hay |
|------|---------|
| Infra | `docker-compose`: PostgreSQL, LocalStack (buckets), Airflow (web `:8080`, admin `admin`/`admin` tras init). Opcionalmente un servicio `handoff-scheduler` si lo mantienes en el compose. |
| ETL | DAG `etl_aliados_handoff` en `dags/`, lógica en `src/etl/`, esquema en `src/db/schema.sql`. |
| Agente | `create_handoff_agent`, tools, `SessionManager`, `load_session_context` / `generate_session_context` en `src/agent/`. |
| Scheduler | Todo en `src/scheduler/scheduler.py` (búsqueda en `meetings`, marcar `in_progress`, contexto, `create_handoff_agent`). Arranque: `python -m src.scheduler.scheduler` o `python -m src.scheduler.run`. |
| Entrada principal | `main.py` es un stub; **no** hay bucle de chat ni API unificada aún. |

---

## Cambios sugeridos para cerrar las tareas pendientes

Lista orientativa (no prescriptiva): prioriza según tu entrega. **Nada de esto sustituye leer el enunciado completo.**

### Datos y ETL

1. Alinear el log de errores del ETL con el ejemplo del PDF (`etl_errors` + FK a `etl_runs`) si quieres fidelidad al documento; hoy existe `etl_error_log` con otro diseño.
2. Pruebas manuales o automatizadas sobre filas sucias del CSV (teléfonos, `years_operating`, días, nulls en reuniones completadas).
3. Revisar que `scheduled_at` en `meetings` refleje bien fecha+hora en zona horaria esperada tras el ETL.

### Agente usable de punta a punta

4. Sustituir o extender `main.py` (o un script en `scripts/`) para: `store_id` por argv/env → `create_handoff_agent` → bucle conversacional (`invoke` / `stream`) → al cerrar, `SessionManager.end_session` con transcript y checklist.
5. Definir formato fijo del transcript y quién actualiza el checklist (tool `update_handoff_session` vs código host).
6. Variable `ANTHROPIC_API_KEY` documentada para quien ejecute el LLM fuera de Docker.

### Scheduler (polling y ventana de 5 minutos)

7. **Intervalo vs ventana:** si el poll es cada 30 min pero solo miras reuniones en los próximos 5 min, puedes **perder** reuniones entre dos ejecuciones. Opciones: bajar el intervalo (p. ej. 1–5 min), o ampliar la ventana de búsqueda en SQL y deduplicar por `meeting_id` ya procesado.
8. **Idempotencia:** el scheduler actual hace `UPDATE … WHERE status='scheduled'`; si otro proceso ya cambió el estado, `rowcount` es 0 y se salta. Si en el futuro tienes varios workers a la vez, valdría la pena un bloqueo más fino (p. ej. `FOR UPDATE` en la consulta).
9. **Dry run:** usar `HANDOFF_SCHEDULER_DRY_RUN=true` para probar sin crear sesión del agente; revisar si quieres otro comportamiento (p. ej. no hacer `UPDATE` en absoluto).
10. **Docker:** si usas servicio dedicado, Dockerfile mínimo con dependencias del agente (sin Airflow), `PYTHONPATH`, y env `PG_*`, `AWS_*`, `SCHEDULER_*`, `ANTHROPIC_API_KEY` según necesites.

### Interfaz, voz y demo visual (STT/TTS + Meet + automatización)

11. API mínima (p. ej. FastAPI) + cliente o CLI para no depender solo de imports en Python.
12. **Runner de sesión (pieza faltante clave)**: implementar un “loop host” que mantenga la sesión del grafo y conecte entrada/salida:
    - Entrada: audio (o texto) → **STT** → `HumanMessage` → `graph.invoke(...)`
    - Salida: texto del agente → **TTS** → audio de vuelta al cliente/sistema de llamada
    - Cierre: al terminar, llamar `SessionManager.end_session(...)` para transcript/outcome.
13. **MCP ElevenLabs (STT/TTS)**:
    - Levantar/configurar el server MCP de ElevenLabs (API key, endpoints).
    - En el backend, crear un cliente MCP y wrappers `stt_transcribe(...)` y `tts_speak(...)`.
    - Recomendación MVP: el **host** (runner) hace STT/TTS fuera del grafo; el grafo sigue siendo “texto in → texto out”.
14. **Playwright (abrir Meet / mockup)**:
    - Definir una tool/función `open_url(url)` (o `join_meeting(url)`) que use Playwright (directo o vía MCP) para abrir el `meeting_link`.
    - Nota práctica: Google Meet puede requerir login/permisos de mic/cam; para demo suele bastar con “abrir link + pantalla compartida manual” y dejar “unirse” como extra.
15. **Recall.ai (opcional, pero encaja con Meet)**:
    - Usar Recall para que un bot entre a Meet y exponga sockets de **audio inbound/outbound**.
    - En tu backend: manejar WebSocket (audio frames) → STT → grafo → TTS → enviar audio al socket.
    - Mapear `meeting_link`/`meeting_id` a `store_id` para cargar contexto desde Postgres antes de hablar.
16. Mockup estático de Portal Partners y cable real de `navigate_portal` (SSE/WebSocket/polling) para que deje de ser solo un `dict` en log.
17. Deck (PDF/HTML/Slides) y forma de mostrarlo en demo (navegador o bucket `rappi-handoff-assets`).

### Entrega

18. **README operativo** (comandos exactos, variables, troubleshooting Postgres/LocalStack) cuando el flujo esté cerrado.
19. **Demo en video** según criterios del PDF (voz, flujo completo, mockup/deck si aplica).
20. **Repositorio público** y checklist de entregables del enunciado (CSV, DAG, demo, README, etc.).

---

## Cómo ejecutar lo que ya está (referencia rápida)

```bash
docker compose up -d
```

Airflow: `http://localhost:8080` — ejecuta el DAG para cargar datos.

**Scheduler (local, con Postgres accesible y `PYTHONPATH`):**

```bash
set PYTHONPATH=.
python -m src.scheduler.scheduler
```

O un solo ciclo desde código: `from src.scheduler.scheduler import ejecutar_un_ciclo`.

Para ver qué reuniones saldrían sin ejecutar el bucle, puedes llamar en Python a `buscar_reuniones_que_empiezan_pronto()` (solo lectura).

---

## Estructura relevante del repo

| Ruta | Rol |
|------|-----|
| `docker-compose.yml` | Postgres, LocalStack, Airflow (+ scheduler opcional) |
| `dags/etl_aliados_dag.py` | DAG ETL |
| `src/etl/` | Extract, validate, transform, load, archive |
| `src/db/schema.sql` | DDL |
| `src/agent/` | Agente, prompts, tools, sesión, contexto |
| `src/scheduler/` | `scheduler.py` (lógica principal), `run.py` (entrada) |
| `data/` | CSV y enunciado |

---

## Licencia y datos

Los datos del CSV son ficticios y para uso exclusivo de la prueba técnica, según el documento en `data/`.
