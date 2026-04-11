"""
Lista todos los bots de Recall que todavía están en llamada y les manda leave_call.

Uso:
    python scripts/kill_all_bots.py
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


ACTIVE_STATUSES = {
    "joining_call",
    "in_waiting_room",
    "in_call_not_recording",
    "in_call_recording",
    "recording_permission_allowed",
}


def main() -> int:
    api_key = os.environ.get("RECALL_API_KEY", "")
    base_url = os.environ.get("RECALL_API_BASE_URL", "https://us-east-1.recall.ai").rstrip("/")
    if not api_key:
        print("ERROR: RECALL_API_KEY no está seteada.")
        return 1

    headers = {"Authorization": f"Token {api_key}"}

    print(f"Listando bots en {base_url} ...")
    try:
        r = httpx.get(f"{base_url}/api/v1/bot/", headers=headers, timeout=30.0)
        r.raise_for_status()
    except Exception as e:
        print(f"ERROR listando bots: {e}")
        return 1

    data = r.json()
    results = data.get("results", [])
    print(f"Total bots devueltos por la API: {len(results)}")

    killed = 0
    skipped = 0
    for bot in results:
        bot_id = bot.get("id")
        changes = bot.get("status_changes") or []
        last_code = changes[-1].get("code") if changes else "unknown"
        if last_code in ACTIVE_STATUSES:
            print(f"  → kill {bot_id} (status={last_code})")
            try:
                kr = httpx.post(
                    f"{base_url}/api/v1/bot/{bot_id}/leave_call/",
                    headers=headers,
                    timeout=15.0,
                )
                print(f"    HTTP {kr.status_code}")
                killed += 1
            except Exception as e:
                print(f"    ERROR: {e}")
        else:
            skipped += 1

    print()
    print(f"Bots detenidos: {killed}")
    print(f"Bots ya finalizados (skip): {skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
