"""
Smoke test de la API de Recall.ai.

Uso dentro del contenedor:
    docker-compose exec handoff-scheduler python scripts/test_recall.py
"""

import os
import sys

import httpx

API_KEY = os.environ.get("RECALL_API_KEY", "")
BASE_URL = os.environ.get("RECALL_API_BASE_URL", "https://us-east-1.recall.ai")

print("=" * 60)
print("Recall.ai smoke test")
print("=" * 60)
print(f"BASE_URL: {BASE_URL}")
print(f"API_KEY:  {'(vacío)' if not API_KEY else API_KEY[:10] + '...'}")
print()

if not API_KEY:
    print("ERROR: RECALL_API_KEY no está seteada en el contenedor.")
    sys.exit(1)

headers = {"Authorization": f"Token {API_KEY}"}

# 1. GET /api/v1/bot/ — valida auth y región
print("[1] GET /api/v1/bot/")
try:
    r = httpx.get(f"{BASE_URL}/api/v1/bot/", headers=headers, timeout=15.0)
    print(f"    STATUS: {r.status_code}")
    print(f"    BODY:   {r.text[:300]}")
except Exception as e:
    print(f"    ERROR: {e}")
    sys.exit(1)

print()

# 2. POST /api/v1/bot/ con payload mínimo
print("[2] POST /api/v1/bot/ — payload mínimo")
payload_minimal = {
    "meeting_url": "https://meet.google.com/esg-hnef-awy",
    "bot_name": "Rappi Handoff AI (test)",
}
try:
    r = httpx.post(
        f"{BASE_URL}/api/v1/bot/",
        headers={**headers, "Content-Type": "application/json"},
        json=payload_minimal,
        timeout=15.0,
    )
    print(f"    STATUS: {r.status_code}")
    print(f"    BODY:   {r.text[:600]}")
except Exception as e:
    print(f"    ERROR: {e}")