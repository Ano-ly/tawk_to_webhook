import hmac
import hashlib
import logging
from typing import Dict, Any
from cachetools import TTLCache
from flask import Flask, request, jsonify, Response

from .config import settings
from .wa_client import WAClient
from . import webhook_handlers as wh

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("tawk-openwa")

seen_ids = TTLCache(maxsize=2000, ttl=3600)  # dedupe for an hour
wa = WAClient()  # start driver + worker

def verify_signature(raw_body: bytes, provided_signature: str) -> bool:
    if not settings.TAWK_WEBHOOK_SECRET:
        # In dev you *can* skip, but set a secret in prod.
        return True
    digest = hmac.new(
        settings.TAWK_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha1
    ).hexdigest()
    return hmac.compare_digest(digest, (provided_signature or ""))

def create_app():
    app = Flask(__name__)

    @app.get("/healthz")
    def healthz():
        return {"status": "ok", "wa_logged_in": wa.is_logged_in()}, 200

    @app.get("/wa/status")
    def wa_status():
        return {"logged_in": wa.is_logged_in()}, 200

    @app.get("/wa/qr")
    def wa_qr():
        b64 = wa.get_qr_base64()
        if b64 is None:
            # either logged in already or can't fetch
            return {"qr": None, "logged_in": wa.is_logged_in()}, 200
        # Return as an actual PNG
        png = b64.encode("utf-8")
        try:
            # Some versions return only base64; convert to bytes:
            import base64 as b
            img = b.b64decode(png)
            return Response(img, mimetype="image/png")
        except Exception:
            # If already bytes, just return
            return Response(png, mimetype="image/png")

    @app.post("/tawk/webhook")
    def tawk_webhook():
        raw_body = request.get_data(cache=False, as_text=False)
        signature = request.headers.get("X-Tawk-Signature", "")
        if not verify_signature(raw_body, signature):
            log.warning("Invalid Tawk signature")
            return jsonify({"error": "invalid signature"}), 401

        event_id = request.headers.get("X-Hook-Event-Id")
        if event_id:
            if event_id in seen_ids:
                log.info("Duplicate event %s ignored", event_id)
                return jsonify({"status": "duplicate"}), 200
            seen_ids[event_id] = True

        payload: Dict[str, Any] = request.get_json(force=True, silent=True) or {}
        event = payload.get("event")
        if not event:
            return jsonify({"error": "missing event"}), 400

        # Build notification text
        if event == "chat:start":
            text = wh.text_from_chat_start(payload)
        elif event == "chat:end":
            text = wh.text_from_chat_end(payload)
        elif event == "chat:transcript_created":
            text = wh.text_from_transcript(payload)
        else:
            log.info("Ignoring unsupported event %s", event)
            return jsonify({"status": "ignored"}), 204

        to = settings.WA_DESTINATION_NUMBER
        if not to:
            log.error("WA_DESTINATION_NUMBER not configured")
            return jsonify({"error": "destination number missing"}), 500

        # Enqueue for async send (keeps webhook snappy)
        wa.enqueue_text(to, text)

        # Return 200 so Tawk.to doesn't retry
        return jsonify({"status": "queued"}), 200

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=settings.PORT)