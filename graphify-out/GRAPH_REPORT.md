# Graph Report - .  (2026-04-11)

## Corpus Check
- Corpus is ~21,794 words - fits in a single context window. You may not need a graph.

## Summary
- 279 nodes · 342 edges · 56 communities detected
- Extraction: 78% EXTRACTED · 22% INFERRED · 0% AMBIGUOUS · INFERRED: 76 edges (avg confidence: 0.57)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Meeting Audio Pipeline|Meeting Audio Pipeline]]
- [[_COMMUNITY_Agent Runtime & Tools|Agent Runtime & Tools]]
- [[_COMMUNITY_Session Orchestration|Session Orchestration]]
- [[_COMMUNITY_Meeting Scheduler|Meeting Scheduler]]
- [[_COMMUNITY_Voice & Documentation|Voice & Documentation]]
- [[_COMMUNITY_Portal UI & Recall Bots|Portal UI & Recall Bots]]
- [[_COMMUNITY_Database & ETL Core|Database & ETL Core]]
- [[_COMMUNITY_Data Validation|Data Validation]]
- [[_COMMUNITY_ETL Pipeline DAG|ETL Pipeline DAG]]
- [[_COMMUNITY_Social Icons|Social Icons]]
- [[_COMMUNITY_ETL Data Loading|ETL Data Loading]]
- [[_COMMUNITY_ETL Transform|ETL Transform]]
- [[_COMMUNITY_Bot Creation|Bot Creation]]
- [[_COMMUNITY_Package Initialization|Package Initialization]]
- [[_COMMUNITY_Deck Presentation|Deck Presentation]]
- [[_COMMUNITY_Recall WS Probe|Recall WS Probe]]
- [[_COMMUNITY_Brand Assets|Brand Assets]]
- [[_COMMUNITY_Schedule UI|Schedule UI]]
- [[_COMMUNITY_Bot Realtime Script|Bot Realtime Script]]
- [[_COMMUNITY_Kill Bots Script|Kill Bots Script]]
- [[_COMMUNITY_Stop Bot Script|Stop Bot Script]]
- [[_COMMUNITY_App Settings|App Settings]]
- [[_COMMUNITY_ETL Extract|ETL Extract]]
- [[_COMMUNITY_Main Entrypoint|Main Entrypoint]]
- [[_COMMUNITY_Airflow DAG Config|Airflow DAG Config]]
- [[_COMMUNITY_Layout Component|Layout Component]]
- [[_COMMUNITY_Disputes Page|Disputes Page]]
- [[_COMMUNITY_Payments Page|Payments Page]]
- [[_COMMUNITY_Support Page|Support Page]]
- [[_COMMUNITY_Recall Test Script|Recall Test Script]]
- [[_COMMUNITY_S3 Archive|S3 Archive]]
- [[_COMMUNITY_Scheduler Runner|Scheduler Runner]]
- [[_COMMUNITY_ESLint Config|ESLint Config]]
- [[_COMMUNITY_PostCSS Config|PostCSS Config]]
- [[_COMMUNITY_Tailwind Config|Tailwind Config]]
- [[_COMMUNITY_Vite Config|Vite Config]]
- [[_COMMUNITY_App Component|App Component]]
- [[_COMMUNITY_Main TSX|Main TSX]]
- [[_COMMUNITY_Catalog Page|Catalog Page]]
- [[_COMMUNITY_Dashboard Page|Dashboard Page]]
- [[_COMMUNITY_Agent Prompts|Agent Prompts]]
- [[_COMMUNITY_Agent Init|Agent Init]]
- [[_COMMUNITY_DB Init|DB Init]]
- [[_COMMUNITY_ETL Init|ETL Init]]
- [[_COMMUNITY_Main Entry|Main Entry]]
- [[_COMMUNITY_Vite Build Config|Vite Build Config]]
- [[_COMMUNITY_Tailwind Styling|Tailwind Styling]]
- [[_COMMUNITY_Context Loader|Context Loader]]
- [[_COMMUNITY_Handoff Agent Module|Handoff Agent Module]]
- [[_COMMUNITY_Agent State|Agent State]]
- [[_COMMUNITY_Portal Tools Module|Portal Tools Module]]
- [[_COMMUNITY_Slides Tools Module|Slides Tools Module]]
- [[_COMMUNITY_Audio Turn Type|Audio Turn Type]]
- [[_COMMUNITY_Visual Interface Spec|Visual Interface Spec]]
- [[_COMMUNITY_Airflow Requirements|Airflow Requirements]]
- [[_COMMUNITY_Scheduler Requirements|Scheduler Requirements]]

## God Nodes (most connected - your core abstractions)
1. `HandoffToolRuntime` - 36 edges
2. `RecallBotClient` - 13 edges
3. `SessionManager` - 11 edges
4. `ejecutar_un_ciclo()` - 11 edges
5. `Portal Partners App Router` - 10 edges
6. `run_pipeline()` - 9 edges
7. `Turn` - 8 edges
8. `WSServer` - 8 edges
9. `PipelineResult` - 8 edges
10. `SessionTraceConfig` - 8 edges

## Surprising Connections (you probably didn't know these)
- `ejecutar_scheduler()` --implements--> `Scheduler Automatico Requirement`  [INFERRED]
  src\scheduler\scheduler.py → data/prueba_tecnica_handoff_ai.md
- `Carga de contexto inicial para una sesión de Handoff.  Consulta stores + meeting` --uses--> `HandoffToolRuntime`  [INFERRED]
  src\agent\context_loader.py → src\agent\tools.py
- `Carga datos del aliado y reunión, retorna contexto formateado.      Returns:` --uses--> `HandoffToolRuntime`  [INFERRED]
  src\agent\context_loader.py → src\agent\tools.py
- `Alias para cargar contexto antes de disparar el agente (scheduler, API, etc.).` --uses--> `HandoffToolRuntime`  [INFERRED]
  src\agent\context_loader.py → src\agent\tools.py
- `Tools de navegación del Portal Partners via Playwright MCP.  El agente puede nav` --uses--> `HandoffToolRuntime`  [INFERRED]
  src\agent\tools_portal.py → src\agent\tools.py

## Hyperedges (group relationships)
- **ETL Pipeline Task Chain (init -> extract -> validate -> transform -> load/archive)** — etl_init_db_task, etl_extract_task, etl_validate_task, etl_transform_task, etl_load_task, etl_archive_task [EXTRACTED 1.00]
- **Recall Bot Lifecycle Management (create, probe, stop, kill)** — script_create_bot, script_probe_recall_ws, script_stop_bot, script_kill_all_bots, recall_api [EXTRACTED 0.95]
- **Portal Partners Page Components (Dashboard, Catalog, Payments, Disputes, Schedules, Support, Deck)** — portal_dashboard, portal_catalog, portal_payments, portal_disputes, portal_schedules, portal_support, portal_deck [EXTRACTED 1.00]
- **ReAct Agent Loop (LangGraph)** — handoff_agent_create_handoff_agent, handoff_agent_AgentState, tools_HandoffToolRuntime, session_manager_SessionManager, prompts_HANDOFF_PROMPT [EXTRACTED 0.95]
- **ETL Pipeline (Extract-Validate-Transform-Load-Archive)** — etl_extract_module, etl_validate_module, etl_transform_module, etl_load_module, etl_archive_module [INFERRED 0.90]
- **Recall.ai Real-Time Audio Flow** — bot_client_RecallBotClient, audio_ws_WSServer, audio_ws_Turn [INFERRED 0.90]
- **Voice Pipeline Flow (STT -> Agent -> TTS)** — pipeline_run_pipeline, stt_transcribe, tts_synthesize_mp3, langsmith_setup_SessionTraceConfig [EXTRACTED 0.95]
- **Scheduler to Session Orchestration Chain** — scheduler_ejecutar_scheduler, scheduler_ejecutar_un_ciclo, scheduler_disparar_agente, session_runner_run_session, pipeline_run_pipeline [EXTRACTED 0.90]
- **Meeting Status Lifecycle (scheduled -> in_progress -> completed)** — scheduler_buscar_reuniones, scheduler_marcar_en_curso, scheduler_volver_agendada, session_runner_run_session [EXTRACTED 0.85]

## Communities

### Community 0 - "Meeting Audio Pipeline"
Cohesion: 0.08
Nodes (36): _extract_audio_b64(), _extract_participant(), _flush_turn(), _handle_connection(), Servidor WebSocket para recibir audio real-time de un bot de Recall.ai.  Recall, Handler de la conexión entrante de Recall., Arranca el WS server y devuelve el handle., Cierra el WS server limpiamente. (+28 more)

### Community 1 - "Agent Runtime & Tools"
Cohesion: 0.1
Nodes (25): WebSocket Server (Audio Ingest), BotHandle Dataclass, RecallBotClient Class, generate_session_context(), load_session_context(), Carga de contexto inicial para una sesión de Handoff.  Consulta stores + meeting, Carga datos del aliado y reunión, retorna contexto formateado.      Returns:, Alias para cargar contexto antes de disparar el agente (scheduler, API, etc.). (+17 more)

### Community 2 - "Session Orchestration"
Cohesion: 0.1
Nodes (16): AgentState, Agente de Handoff AI con LangGraph.  Implementa un grafo ReAct (agent → tools →, Session Runner as Key Missing Piece Rationale, disparar_agente_para_reunion, Gestión del ciclo de vida de una sesión de Handoff.  Orquesta inicio y cierre de, Cierra la sesión de handoff.          1. Sube transcript a S3.         2. Actual, Orquesta el inicio y cierre de una sesión de handoff., Inicia una sesión de handoff.          1. Carga contexto del aliado (store + mee (+8 more)

### Community 3 - "Meeting Scheduler"
Cohesion: 0.12
Nodes (20): PostgreSQL Schema Design Reference, Scheduler Automatico Requirement, Scheduler Interval vs Window Rationale, buscar_reuniones_que_empiezan_pronto, buscar_reuniones_que_empiezan_pronto(), disparar_agente_para_reunion(), ejecutar_scheduler(), ejecutar_un_ciclo() (+12 more)

### Community 4 - "Voice & Documentation"
Cohesion: 0.12
Nodes (17): Portal Partners Frontend (React+Vite), Prueba Tecnica Handoff AI Spec, FASE 0 ETL Pipeline Requirement, Handoff Flow Checklist, Portal Partners Mockup Requirement, Voice-First Interaction Requirement, PT Handoff AI README, _pcm16_to_wav_bytes() (+9 more)

### Community 5 - "Portal UI & Recall Bots"
Cohesion: 0.22
Nodes (15): Portal Partners App Router, Catalog Management Page, Dashboard Page, Onboarding Deck Presentation, Disputes Resolution Page, Portal Layout with Sidebar, Portal Partners React Entry, Payments and Finance Page (+7 more)

### Community 6 - "Database & ETL Core"
Cohesion: 0.31
Nodes (8): get_engine(), init_schema(), log_error(), Crea las tablas si no existen. Se llama al inicio del DAG., Se crea la conexion al engine de Postgres, ETL Load to PostgreSQL, ETL Transform Records, ETL Validate and Clean

### Community 7 - "Data Validation"
Cohesion: 0.42
Nodes (8): _clean_nulls(), _is_null(), _parse_days(), _parse_years_operating(), _register_discardedRows(), _standar_phone_number(), _strip_accents(), validate_and_clean()

### Community 8 - "ETL Pipeline DAG"
Cohesion: 0.29
Nodes (7): ETL Aliados Handoff DAG Pipeline, Archive CSV to S3 Task, Extract CSV Task, Init DB Schema Task, Load to PostgreSQL Task, Transform Task, Validate and Clean Task

### Community 9 - "Social Icons"
Cohesion: 0.33
Nodes (7): Bluesky Social Icon, Discord Social Icon, Documentation Icon, GitHub Social Icon, Social/Star Rating Icon, Social Icons SVG Sprite Sheet, X (Twitter) Social Icon

### Community 10 - "ETL Data Loading"
Cohesion: 0.6
Nodes (5): _build_store_params(), load(), _safe_bool(), _safe_float(), _safe_int()

### Community 11 - "ETL Transform"
Cohesion: 0.6
Nodes (5): _calc_is_ready_for_handoff(), _format_timestamp(), _parse_payment_methods(), transform(), transform_record()

### Community 12 - "Bot Creation"
Cohesion: 0.33
Nodes (4): BotHandle, Cliente para Recall.ai — crea bots que joinean un Google Meet y empujan eventos, Handle mínimo que necesita el pipeline para operar el bot., Crea un bot y lo hace joinear la reunión.

### Community 13 - "Package Initialization"
Cohesion: 0.4
Nodes (1): Scheduler: consulta periódica a Postgres y disparo del agente.

### Community 14 - "Deck Presentation"
Cohesion: 0.67
Nodes (2): onHash(), parseHashIndex()

### Community 15 - "Recall WS Probe"
Cohesion: 0.5
Nodes (1): Probe WS server — escucha en localhost:8765 y loguea TODO lo que Recall envía.

### Community 16 - "Brand Assets"
Cohesion: 0.5
Nodes (4): Favicon Lightning Bolt Logo, Hero Isometric Platform Image, React Framework Logo, Vite Build Tool Branded Logo

### Community 17 - "Schedule UI"
Cohesion: 0.67
Nodes (0): 

### Community 18 - "Bot Realtime Script"
Cohesion: 0.67
Nodes (1): Crea un bot de Recall.ai con real-time audio apuntado a una URL wss pública.  Us

### Community 19 - "Kill Bots Script"
Cohesion: 0.67
Nodes (1): Lista todos los bots de Recall que todavía están en llamada y les manda leave_ca

### Community 20 - "Stop Bot Script"
Cohesion: 0.67
Nodes (1): Manda leave_call a un bot de Recall para que abandone el meeting.  Uso:     pyth

### Community 21 - "App Settings"
Cohesion: 0.67
Nodes (2): BaseSettings, Settings

### Community 22 - "ETL Extract"
Cohesion: 0.67
Nodes (2): extract_csv(), Lee el CSV y devuelve:     - lista de dicts (una por fila, todo como string par

### Community 23 - "Main Entrypoint"
Cohesion: 1.0
Nodes (0): 

### Community 24 - "Airflow DAG Config"
Cohesion: 1.0
Nodes (0): 

### Community 25 - "Layout Component"
Cohesion: 1.0
Nodes (0): 

### Community 26 - "Disputes Page"
Cohesion: 1.0
Nodes (0): 

### Community 27 - "Payments Page"
Cohesion: 1.0
Nodes (0): 

### Community 28 - "Support Page"
Cohesion: 1.0
Nodes (0): 

### Community 29 - "Recall Test Script"
Cohesion: 1.0
Nodes (1): Smoke test de la API de Recall.ai.  Uso dentro del contenedor:     docker-compos

### Community 30 - "S3 Archive"
Cohesion: 1.0
Nodes (0): 

### Community 31 - "Scheduler Runner"
Cohesion: 1.0
Nodes (1): Arranca el scheduler. Equivale a: python -m src.scheduler.scheduler

### Community 32 - "ESLint Config"
Cohesion: 1.0
Nodes (0): 

### Community 33 - "PostCSS Config"
Cohesion: 1.0
Nodes (0): 

### Community 34 - "Tailwind Config"
Cohesion: 1.0
Nodes (0): 

### Community 35 - "Vite Config"
Cohesion: 1.0
Nodes (0): 

### Community 36 - "App Component"
Cohesion: 1.0
Nodes (0): 

### Community 37 - "Main TSX"
Cohesion: 1.0
Nodes (0): 

### Community 38 - "Catalog Page"
Cohesion: 1.0
Nodes (0): 

### Community 39 - "Dashboard Page"
Cohesion: 1.0
Nodes (0): 

### Community 40 - "Agent Prompts"
Cohesion: 1.0
Nodes (0): 

### Community 41 - "Agent Init"
Cohesion: 1.0
Nodes (0): 

### Community 42 - "DB Init"
Cohesion: 1.0
Nodes (0): 

### Community 43 - "ETL Init"
Cohesion: 1.0
Nodes (0): 

### Community 44 - "Main Entry"
Cohesion: 1.0
Nodes (1): Main Entrypoint

### Community 45 - "Vite Build Config"
Cohesion: 1.0
Nodes (1): Vite Build Configuration

### Community 46 - "Tailwind Styling"
Cohesion: 1.0
Nodes (1): Tailwind CSS Configuration

### Community 47 - "Context Loader"
Cohesion: 1.0
Nodes (1): Session Context Loader

### Community 48 - "Handoff Agent Module"
Cohesion: 1.0
Nodes (1): Handoff Agent (LangGraph)

### Community 49 - "Agent State"
Cohesion: 1.0
Nodes (1): AgentState TypedDict

### Community 50 - "Portal Tools Module"
Cohesion: 1.0
Nodes (1): Portal Partners Tools (Playwright MCP)

### Community 51 - "Slides Tools Module"
Cohesion: 1.0
Nodes (1): Slides Deck Tools (Playwright MCP)

### Community 52 - "Audio Turn Type"
Cohesion: 1.0
Nodes (1): Turn Dataclass (Speech Segment)

### Community 53 - "Visual Interface Spec"
Cohesion: 1.0
Nodes (1): Visual Interface and Deck Requirement

### Community 54 - "Airflow Requirements"
Cohesion: 1.0
Nodes (1): Airflow Docker Requirements

### Community 55 - "Scheduler Requirements"
Cohesion: 1.0
Nodes (1): Scheduler Docker Requirements

## Knowledge Gaps
- **76 isolated node(s):** `Crea un bot de Recall.ai con real-time audio apuntado a una URL wss pública.  Us`, `Lista todos los bots de Recall que todavía están en llamada y les manda leave_ca`, `Probe WS server — escucha en localhost:8765 y loguea TODO lo que Recall envía.`, `Manda leave_call a un bot de Recall para que abandone el meeting.  Uso:     pyth`, `Smoke test de la API de Recall.ai.  Uso dentro del contenedor:     docker-compos` (+71 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Main Entrypoint`** (2 nodes): `main()`, `main.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Airflow DAG Config`** (2 nodes): `etl_aliados_dag.py`, `etl_aliados_pipeline()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Layout Component`** (2 nodes): `Layout()`, `Layout.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Disputes Page`** (2 nodes): `Disputes()`, `Disputes.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Payments Page`** (2 nodes): `Payments()`, `Payments.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Support Page`** (2 nodes): `Support.tsx`, `Support()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Recall Test Script`** (2 nodes): `test_recall.py`, `Smoke test de la API de Recall.ai.  Uso dentro del contenedor:     docker-compos`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `S3 Archive`** (2 nodes): `archive_to_s3()`, `archive.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Scheduler Runner`** (2 nodes): `Arranca el scheduler. Equivale a: python -m src.scheduler.scheduler`, `run.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `ESLint Config`** (1 nodes): `eslint.config.js`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `PostCSS Config`** (1 nodes): `postcss.config.js`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Tailwind Config`** (1 nodes): `tailwind.config.js`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Vite Config`** (1 nodes): `vite.config.ts`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `App Component`** (1 nodes): `App.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Main TSX`** (1 nodes): `main.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Catalog Page`** (1 nodes): `Catalog.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Dashboard Page`** (1 nodes): `Dashboard.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Agent Prompts`** (1 nodes): `prompts.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Agent Init`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `DB Init`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `ETL Init`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Main Entry`** (1 nodes): `Main Entrypoint`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Vite Build Config`** (1 nodes): `Vite Build Configuration`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Tailwind Styling`** (1 nodes): `Tailwind CSS Configuration`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Context Loader`** (1 nodes): `Session Context Loader`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Handoff Agent Module`** (1 nodes): `Handoff Agent (LangGraph)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Agent State`** (1 nodes): `AgentState TypedDict`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Portal Tools Module`** (1 nodes): `Portal Partners Tools (Playwright MCP)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Slides Tools Module`** (1 nodes): `Slides Deck Tools (Playwright MCP)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Audio Turn Type`** (1 nodes): `Turn Dataclass (Speech Segment)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Visual Interface Spec`** (1 nodes): `Visual Interface and Deck Requirement`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Airflow Requirements`** (1 nodes): `Airflow Docker Requirements`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Scheduler Requirements`** (1 nodes): `Scheduler Docker Requirements`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HandoffToolRuntime` connect `Session Orchestration` to `Meeting Audio Pipeline`, `Agent Runtime & Tools`, `Meeting Scheduler`?**
  _High betweenness centrality (0.187) - this node is a cross-community bridge._
- **Why does `run_pipeline()` connect `Meeting Audio Pipeline` to `Session Orchestration`, `Voice & Documentation`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Why does `RecallBotClient` connect `Meeting Audio Pipeline` to `Session Orchestration`, `Bot Creation`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `HandoffToolRuntime` (e.g. with `Carga de contexto inicial para una sesión de Handoff.  Consulta stores + meeting` and `Carga datos del aliado y reunión, retorna contexto formateado.      Returns:`) actually correct?**
  _`HandoffToolRuntime` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Are the 7 inferred relationships involving `RecallBotClient` (e.g. with `PipelineResult` and `Pipeline principal de voz por sesión.  Orden de arranque (importante):      1. A`) actually correct?**
  _`RecallBotClient` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Are the 6 inferred relationships involving `SessionManager` (e.g. with `AgentState` and `Agente de Handoff AI con LangGraph.  Implementa un grafo ReAct (agent → tools →`) actually correct?**
  _`SessionManager` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Crea un bot de Recall.ai con real-time audio apuntado a una URL wss pública.  Us`, `Lista todos los bots de Recall que todavía están en llamada y les manda leave_ca`, `Probe WS server — escucha en localhost:8765 y loguea TODO lo que Recall envía.` to the rest of the system?**
  _76 weakly-connected nodes found - possible documentation gaps or missing edges._