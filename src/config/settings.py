from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── PostgreSQL ────────────────────────────────────────
    pg_host: str = "localhost"
    pg_port: int = 5432
    pg_db: str = "handoff_db"
    pg_user: str = "postgres"
    pg_password: str = "postgres"

    # ── LocalStack / S3 ───────────────────────────────────
    aws_endpoint_url: str = "http://localhost:4566"
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"
    s3_bucket: str = "rappi-handoff-raw"
    s3_bucket_sessions: str = "rappi-handoff-sessions"

    csv_input_path: str = "data/aliados_dataset.csv"

    # ── LLM ───────────────────────────────────────────────
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"

    # ── LangSmith ─────────────────────────────────────────
    langsmith_api_key: str = ""
    langsmith_tracing: bool = True
    langsmith_project: str = "handoff-agent"
    langsmith_endpoint: str = "https://api.smith.langchain.com"

    # ── Recall.ai ─────────────────────────────────────────
    recall_api_key: str = ""
    recall_api_base_url: str = "https://api.recall.ai"
    recall_ws_public_url: str = ""
    recall_bot_name: str = "Rappi Handoff AI"

    # ── ElevenLabs ────────────────────────────────────────
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    elevenlabs_model_id_stt: str = "scribe_v1"
    elevenlabs_model_id_tts: str = "eleven_multilingual_v2"
    elevenlabs_output_format: str = "pcm_16000"

    # ── Playwright MCP + Deck ─────────────────────────────
    playwright_mcp_url: str = "http://playwright-mcp:8931"
    portal_base_url: str = "http://portal-partners:3000"
    deck_url: str = "http://portal-partners:3000/deck"
    # URL pública del deck (via cloudflared/ngrok) — si está seteada,
    # el bot de Recall la comparte como su cámara en el meet.
    deck_url_public: str = ""

    # ── View-state (screenshare dinámico) ─────────────────
    # El servidor unificado (WS + HTTP) corre en :8765. Las tools
    # escriben estado vía `view_state_internal_url` (mismo contenedor);
    # la página /mirror en Vercel hace polling vía `view_state_public_url`.
    # Si este último está vacío, se deriva automáticamente del
    # `recall_ws_public_url` (mismo tunnel).
    view_state_internal_url: str = "http://127.0.0.1:8765"
    view_state_public_url: str = ""
    mirror_base_url: str = ""

    # ── Scheduler + Runner ────────────────────────────────
    scheduler_poll_interval_seconds: int = 1800
    scheduler_meeting_window_minutes: int = 5
    handoff_scheduler_dry_run: bool = False
    session_debounce_seconds: float = 0.8
    session_min_words_to_invoke: int = 2


settings = Settings()
