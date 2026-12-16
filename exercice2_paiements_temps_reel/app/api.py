import base64
import json
import os

import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI(
    title="API de réception des paiements",
    version="1.0.0"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://payments:payments@localhost:5432/payments"
)


def get_connection():
    return psycopg.connect(DATABASE_URL)


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )


@app.post("/events")
async def receive_event(request: Request):
    raw_bytes = await request.body()

    # Conservation exacte des octets reçus.
    raw_payload = "B64:" + base64.b64encode(
        raw_bytes
    ).decode("ascii")

    event_id = None
    transaction_id = None

    # Extraction facultative des identifiants.
    try:
        event = json.loads(raw_bytes.decode("utf-8"))

        if isinstance(event, dict):
            event_id = event.get("event_id") or event.get("eventId")

            tx = event.get("tx")
            transaction_id = (
                event.get("transaction_id")
                or (tx.get("id") if isinstance(tx, dict) else None)
            )

    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        pass

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO raw_events (
                        raw_payload,
                        event_id,
                        transaction_id
                    )
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (raw_payload, event_id, transaction_id)
                )
                raw_event_id = cur.fetchone()[0]

        return JSONResponse(
            status_code=202,
            content={
                "status": "accepted",
                "raw_event_id": raw_event_id
            }
        )

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Event persistence failed"
        )
