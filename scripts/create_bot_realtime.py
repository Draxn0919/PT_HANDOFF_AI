"""
Crea un bot de Recall.ai con real-time audio apuntado a una URL wss pública.

Uso:
    python scripts/create_bot_realtime.py <wss_url> [meeting_url]

Ejemplo:
    python scripts/create_bot_realtime.py \\
      wss://7547-xxxx.ngrok-free.app \\
      https://meet.google.com/esg-hnef-awy

Lee RECALL_API_KEY y RECALL_API_BASE_URL de .env (o de env vars directas).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

# Cargar .env si existe
try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass


def main() -> int:
    if len(sys.argv) < 2:
        print("ERROR: falta <wss_url>")
        print("Uso: python scripts/create_bot_realtime.py <wss_url> [meeting_url]")
        return 2

    wss_url = sys.argv[1].strip()
    meeting_url = sys.argv[2] if len(sys.argv) > 2 else "https://meet.google.com/esg-hnef-awy"

    if not wss_url.startswith("wss://") and not wss_url.startswith("ws://"):
        # Si pasaron https, convertirlo
        if wss_url.startswith("https://"):
            wss_url = "wss://" + wss_url[len("https://") :]
        elif wss_url.startswith("http://"):
            wss_url = "ws://" + wss_url[len("http://") :]
        else:
            print(f"ERROR: URL inválida: {wss_url}")
            return 2

    api_key = os.environ.get("RECALL_API_KEY", "")
    base_url = os.environ.get("RECALL_API_BASE_URL", "https://us-east-1.recall.ai")

    if not api_key:
        print("ERROR: RECALL_API_KEY no está seteada.")
        return 1

    print("=" * 60)
    print("Recall.ai — crear bot con real-time audio")
    print("=" * 60)
    print(f"BASE_URL:     {base_url}")
    print(f"MEETING_URL:  {meeting_url}")
    print(f"WSS_URL:      {wss_url}")
    print(f"API_KEY:      {api_key[:10]}...")
    print()

    payload = {
        "meeting_url": meeting_url,
        "bot_name": "Rappi Handoff AI (probe)",
        "recording_config": {
            # Habilitamos el artifact raw del mix — sin esto Recall rechaza
            # el evento audio_mixed_raw.data en realtime_endpoints.
            "audio_mixed_raw": {},
            "realtime_endpoints": [
                {
                    "type": "websocket",
                    "url": wss_url,
                    "events": [
                        "audio_mixed_raw.data",
                        "participant_events.join",
                        "participant_events.leave",
                        "participant_events.speech_on",
                        "participant_events.speech_off",
                    ],
                }
            ],
        },
    }

    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "application/json",
    }

    try:
        r = httpx.post(
            f"{base_url}/api/v1/bot/",
            headers=headers,
            json=payload,
            timeout=30.0,
        )
    except Exception as e:
        print(f"ERROR llamando a Recall: {e}")
        return 1

    print(f"STATUS: {r.status_code}")
    print(f"BODY:   {r.text[:1500]}")
    print()

    if r.status_code == 201:
        bot_id = r.json().get("id", "<sin id>")
        print(f"✓ Bot creado: {bot_id}")
        print()
        print("Para frenarlo manualmente cuando termines:")
        print(f"  python scripts/stop_recall_bot.py {bot_id}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
