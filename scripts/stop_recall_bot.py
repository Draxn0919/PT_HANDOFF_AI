"""
Manda leave_call a un bot de Recall para que abandone el meeting.

Uso:
    python scripts/stop_recall_bot.py <bot_id>
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass


def main() -> int:
    if len(sys.argv) < 2:
        print("ERROR: falta <bot_id>")
        print("Uso: python scripts/stop_recall_bot.py <bot_id>")
        return 2

    bot_id = sys.argv[1].strip()
    api_key = os.environ.get("RECALL_API_KEY", "")
    base_url = os.environ.get("RECALL_API_BASE_URL", "https://us-east-1.recall.ai")

    if not api_key:
        print("ERROR: RECALL_API_KEY no está seteada.")
        return 1

    r = httpx.post(
        f"{base_url}/api/v1/bot/{bot_id}/leave_call/",
        headers={"Authorization": f"Token {api_key}"},
        timeout=15.0,
    )
    print(f"STATUS: {r.status_code}")
    print(f"BODY:   {r.text[:300]}")
    return 0 if r.status_code < 400 else 1


if __name__ == "__main__":
    sys.exit(main())
