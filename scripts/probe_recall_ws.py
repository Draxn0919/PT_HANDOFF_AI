"""
Probe WS server — escucha en localhost:8765 y loguea TODO lo que Recall envía.

Usar junto con ngrok:
    Terminal 1:  ngrok http 8765
    Terminal 2:  python scripts/probe_recall_ws.py
    Terminal 3:  python scripts/create_bot_realtime.py <wss_url_de_ngrok>

Después entrá al Google Meet y hablá. Vas a ver los eventos en esta terminal.
"""

import asyncio
import json
import logging

import websockets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("probe")


async def handler(ws):
    peer = getattr(ws, "remote_address", "unknown")
    path = getattr(ws, "path", "/")
    logger.info("[CONN] Cliente conectado desde %s path=%s", peer, path)

    frame_count = 0
    audio_bytes_total = 0

    try:
        async for msg in ws:
            frame_count += 1

            if isinstance(msg, (bytes, bytearray)):
                audio_bytes_total += len(msg)
                if frame_count <= 5 or frame_count % 50 == 0:
                    logger.info(
                        "[BIN]  #%d  %d bytes  (total=%d)",
                        frame_count, len(msg), audio_bytes_total,
                    )
                continue

            # msg es string (JSON)
            try:
                obj = json.loads(msg)
            except json.JSONDecodeError:
                logger.info("[TEXT] #%d  %s", frame_count, msg[:200])
                continue

            event_name = obj.get("event") or obj.get("type") or "<sin_event>"
            top_keys = list(obj.keys())
            data_keys = list(obj.get("data", {}).keys()) if isinstance(obj.get("data"), dict) else []

            logger.info(
                "[JSON] #%d  event=%s  top=%s  data_keys=%s",
                frame_count, event_name, top_keys, data_keys,
            )

            # Truncar payload para no saturar consola
            snippet = json.dumps(obj)[:400]
            logger.info("       payload: %s", snippet)

    except websockets.exceptions.ConnectionClosed as e:
        logger.info("[CLOSE] code=%s reason=%s", e.code, e.reason)
    except Exception:
        logger.exception("[ERR] Error inesperado en el handler")
    finally:
        logger.info(
            "[DONE] frames=%d audio_total=%d bytes",
            frame_count, audio_bytes_total,
        )


async def main():
    host = "0.0.0.0"
    port = 8765
    async with websockets.serve(handler, host, port):
        logger.info("Probe WS escuchando en %s:%d — esperando a Recall...", host, port)
        await asyncio.Future()  # correr para siempre


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Probe detenido por usuario.")