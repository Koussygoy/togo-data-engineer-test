import base64
import json
import os
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://payments:payments@localhost:5432/payments"
)

POLL_INTERVAL = float(os.getenv("POLL_INTERVAL", "0.5"))

EVENT_TYPES = {
    "PAIEMENT_INITIE": "INITIE",
    "PAIEMENT_REUSSI": "REUSSI",
    "PAIEMENT_ECHOUE": "ECHOUE",
    "PAIEMENT_REMBOURSE": "REMBOURSE",
    "payment.initiated": "INITIE",
    "payment.succeeded": "REUSSI",
    "payment.failed": "ECHOUE",
    "payment.refunded": "REMBOURSE",
}

CHANNELS = {
    "TMONEY": "TMONEY",
    "tmoney": "TMONEY",
    "FLOOZ": "FLOOZ",
    "flooz": "FLOOZ",
    "CARTE": "CARTE",
    "visa": "CARTE",
}


def parse_timestamp(value):
    """Convertit une date source en datetime UTC."""

    if value is None:
        raise ValueError("DATE_ABSENTE")

    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(
            value / 1000,
            tz=timezone.utc
        )

    if isinstance(value, str):
        value = value.strip()

        if not value:
            raise ValueError("DATE_VIDE")

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError("FORMAT_DATE_INVALIDE")

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    raise ValueError("TYPE_DATE_INVALIDE")


def parse_amount(value):
    """Convertit un montant XOF en entier sans perte de précision."""

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("MONTANT_INVALIDE")

    if not amount.is_finite():
        raise ValueError("MONTANT_NON_FINI")

    if amount < 0:
        raise ValueError("MONTANT_NEGATIF")

    if amount != amount.to_integral_value():
        raise ValueError("MONTANT_NON_ENTIER_XOF")

    return int(amount)


def decode_raw_payload(raw_payload):
    """Restaure les octets originaux puis décode le JSON en UTF-8."""

    if raw_payload.startswith("B64:"):
        try:
            raw_bytes = base64.b64decode(
                raw_payload[4:],
                validate=True
            )
            return raw_bytes.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            raise ValueError("ENCODAGE_UTF8_INVALIDE")

    # Compatibilité avec les anciennes données non encodées.
    return raw_payload


def normalize_event(raw_payload):
    """Normalise les formats v1 et v2 vers un schéma commun."""

    try:
        decoded_payload = decode_raw_payload(raw_payload)
        event = json.loads(decoded_payload)
    except ValueError as exc:
        if str(exc) == "ENCODAGE_UTF8_INVALIDE":
            raise
        raise ValueError("JSON_INVALIDE")
    except (json.JSONDecodeError, TypeError):
        raise ValueError("JSON_INVALIDE")

    if not isinstance(event, dict):
        raise ValueError("JSON_NON_OBJET")

    version = event.get("schema_version", 1)

    if version == 1:
        event_id = event.get("event_id")
        transaction_id = event.get("transaction_id")
        event_type_source = event.get("type")
        timestamp_source = event.get("ts")
        amount_source = event.get("montant")
        currency = event.get("devise")
        service_code = event.get("service_code")
        channel_source = event.get("canal")
        region = event.get("region")
        failure_reason = event.get("motif_echec")

    elif version == 2:
        tx = event.get("tx") or {}
        service = event.get("service") or {}
        payment = event.get("payment") or {}
        geo = event.get("geo") or {}
        failure = event.get("failure") or {}

        event_id = event.get("eventId")
        transaction_id = tx.get("id")
        event_type_source = event.get("eventType")
        timestamp_source = event.get("occurredAt")
        amount_source = tx.get("amount")
        currency = tx.get("currency")
        service_code = service.get("code")
        channel_source = payment.get("provider")
        region = geo.get("region")
        failure_reason = (
            failure.get("reason")
            or failure.get("code")
            or event.get("failureReason")
        )

    else:
        raise ValueError("VERSION_SCHEMA_NON_SUPPORTEE")

    if not event_id:
        raise ValueError("EVENT_ID_ABSENT")

    if not transaction_id:
        raise ValueError("TRANSACTION_ID_ABSENT")

    event_type = EVENT_TYPES.get(event_type_source)

    if not event_type:
        raise ValueError("TYPE_EVENEMENT_INCONNU")

    channel = CHANNELS.get(channel_source)

    if not channel:
        raise ValueError("CANAL_INCONNU")

    if currency != "XOF":
        raise ValueError("DEVISE_NON_SUPPORTEE")

    if not service_code:
        raise ValueError("SERVICE_ABSENT")

    return {
        "event_id": str(event_id),
        "transaction_id": str(transaction_id),
        "event_type": event_type,
        "event_timestamp": parse_timestamp(timestamp_source),
        "amount_xof": parse_amount(amount_source),
        "service_code": str(service_code),
        "channel": channel,
        "region": region,
        "failure_reason": failure_reason,
    }


def quarantine_event(cur, raw_id, raw_payload, reason):
    cur.execute(
        """
        INSERT INTO quarantine (
            raw_event_id,
            raw_payload,
            rejection_reason
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (raw_event_id) DO NOTHING
        """,
        (raw_id, raw_payload, reason)
    )

    cur.execute(
        """
        UPDATE raw_events
        SET processing_status = 'QUARANTINED',
            error_reason = %s,
            processed_at = NOW()
        WHERE id = %s
        """,
        (reason, raw_id)
    )


def recompute_transaction(cur, transaction_id):
    """Recalcule l'état à partir de l'ordre chronologique métier."""

    cur.execute(
        """
        SELECT *
        FROM canonical_events
        WHERE transaction_id = %s
        ORDER BY event_timestamp ASC, id ASC
        """,
        (transaction_id,)
    )

    events = cur.fetchall()

    if not events:
        return

    initiated = next(
        (e for e in events if e["event_type"] == "INITIE"),
        None
    )

    successful = next(
        (e for e in events if e["event_type"] == "REUSSI"),
        None
    )

    latest = events[-1]

    initiated_amount = (
        initiated["amount_xof"] if initiated else None
    )

    successful_amount = (
        successful["amount_xof"] if successful else None
    )

    mismatch = (
        initiated_amount is not None
        and successful_amount is not None
        and initiated_amount != successful_amount
    )

    cur.execute(
        """
        INSERT INTO transactions (
            transaction_id,
            current_state,
            initiated_amount_xof,
            successful_amount_xof,
            service_code,
            channel,
            region,
            initiated_at,
            successful_at,
            refunded_at,
            amount_mismatch,
            updated_at
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
        )
        ON CONFLICT (transaction_id)
        DO UPDATE SET
            current_state = EXCLUDED.current_state,
            initiated_amount_xof = EXCLUDED.initiated_amount_xof,
            successful_amount_xof = EXCLUDED.successful_amount_xof,
            service_code = EXCLUDED.service_code,
            channel = EXCLUDED.channel,
            region = EXCLUDED.region,
            initiated_at = EXCLUDED.initiated_at,
            successful_at = EXCLUDED.successful_at,
            refunded_at = EXCLUDED.refunded_at,
            amount_mismatch = EXCLUDED.amount_mismatch,
            updated_at = NOW()
        """,
        (
            transaction_id,
            latest["event_type"],
            initiated_amount,
            successful_amount,
            latest["service_code"],
            latest["channel"],
            latest["region"],
            initiated["event_timestamp"] if initiated else None,
            successful["event_timestamp"] if successful else None,
            next(
                (
                    e["event_timestamp"]
                    for e in reversed(events)
                    if e["event_type"] == "REMBOURSE"
                ),
                None
            ),
            mismatch,
        )
    )


def refresh_affected_windows(cur, event_timestamp, service_code, channel):
    """Actualise en une requête les 15 fenêtres glissantes affectées."""

    cur.execute(
        """
        WITH windows AS (
            SELECT
                gs AS window_end,
                gs - INTERVAL '15 minutes' AS window_start
            FROM generate_series(
                date_trunc('minute', %s::timestamptz) + INTERVAL '1 minute',
                date_trunc('minute', %s::timestamptz) + INTERVAL '15 minutes',
                INTERVAL '1 minute'
            ) AS gs
        ),
        ranked AS (
            SELECT
                w.window_start,
                w.window_end,
                ce.transaction_id,
                ce.event_type,
                ROW_NUMBER() OVER (
                    PARTITION BY w.window_end, ce.transaction_id
                    ORDER BY ce.event_timestamp DESC, ce.id DESC
                ) AS rn
            FROM windows w
            JOIN canonical_events ce
              ON ce.service_code = %s
             AND ce.channel = %s
             AND ce.event_timestamp >= w.window_start
             AND ce.event_timestamp < w.window_end
        ),
        stats AS (
            SELECT
                w.window_start,
                w.window_end,
                COUNT(r.transaction_id) FILTER (
                    WHERE r.event_type IN ('REUSSI', 'ECHOUE')
                ) AS total_completed,
                COUNT(r.transaction_id) FILTER (
                    WHERE r.event_type = 'REUSSI'
                ) AS successful_count,
                COUNT(r.transaction_id) FILTER (
                    WHERE r.event_type = 'ECHOUE'
                ) AS failed_count
            FROM windows w
            LEFT JOIN ranked r
              ON r.window_end = w.window_end
             AND r.rn = 1
            GROUP BY w.window_start, w.window_end
        ),
        calculated AS (
            SELECT *,
                CASE
                    WHEN total_completed > 0
                    THEN failed_count::numeric / total_completed
                    ELSE 0
                END AS failure_rate
            FROM stats
        ),
        upsert_windows AS (
            INSERT INTO payment_windows (
                window_start, window_end, service_code, channel,
                successful_count, failed_count, total_completed,
                failure_rate, updated_at
            )
            SELECT
                window_start, window_end, %s, %s,
                successful_count, failed_count, total_completed,
                failure_rate, NOW()
            FROM calculated
            ON CONFLICT (window_start, service_code, channel)
            DO UPDATE SET
                window_end = EXCLUDED.window_end,
                successful_count = EXCLUDED.successful_count,
                failed_count = EXCLUDED.failed_count,
                total_completed = EXCLUDED.total_completed,
                failure_rate = EXCLUDED.failure_rate,
                updated_at = NOW()
            RETURNING window_start
        ),
        upsert_alerts AS (
            INSERT INTO alerts (
                window_start, window_end, service_code, channel,
                total_completed, failed_count, failure_rate,
                alert_message
            )
            SELECT
                window_start, window_end, %s, %s,
                total_completed, failed_count, failure_rate,
                'Dégradation du canal : taux d''échec supérieur à 40 %%'
            FROM calculated
            WHERE total_completed >= 10
              AND failure_rate > 0.40
            ON CONFLICT (window_start, service_code, channel)
            DO UPDATE SET
                window_end = EXCLUDED.window_end,
                total_completed = EXCLUDED.total_completed,
                failed_count = EXCLUDED.failed_count,
                failure_rate = EXCLUDED.failure_rate,
                alert_message = EXCLUDED.alert_message
            RETURNING window_start
        ),
        delete_alerts AS (
            DELETE FROM alerts a
            USING calculated c
            WHERE a.window_start = c.window_start
              AND a.service_code = %s
              AND a.channel = %s
              AND NOT (
                  c.total_completed >= 10
                  AND c.failure_rate > 0.40
              )
            RETURNING a.window_start
        )
        SELECT COUNT(*) FROM upsert_windows
        """,
        (
            event_timestamp,
            event_timestamp,
            service_code,
            channel,
            service_code,
            channel,
            service_code,
            channel,
            service_code,
            channel,
        )
    )

def process_one(conn):
    """Traite un message dans une transaction PostgreSQL."""

    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, raw_payload
                FROM raw_events
                WHERE processing_status = 'PENDING'
                ORDER BY id
                FOR UPDATE SKIP LOCKED
                LIMIT 1
                """
            )

            raw = cur.fetchone()

            if raw is None:
                return False

            raw_id = raw["id"]
            raw_payload = raw["raw_payload"]

            try:
                event = normalize_event(raw_payload)
            except (ValueError, TypeError, AttributeError) as exc:
                quarantine_event(
                    cur, raw_id, raw_payload, str(exc)
                )
                return True

            cur.execute(
                """
                UPDATE raw_events
                SET event_id = %s,
                    transaction_id = %s
                WHERE id = %s
                """,
                (
                    event["event_id"],
                    event["transaction_id"],
                    raw_id,
                )
            )

            cur.execute(
                """
                INSERT INTO canonical_events (
                    event_id,
                    raw_event_id,
                    transaction_id,
                    event_type,
                    event_timestamp,
                    amount_xof,
                    service_code,
                    channel,
                    region,
                    failure_reason
                )
                VALUES (
                    %(event_id)s,
                    %(raw_id)s,
                    %(transaction_id)s,
                    %(event_type)s,
                    %(event_timestamp)s,
                    %(amount_xof)s,
                    %(service_code)s,
                    %(channel)s,
                    %(region)s,
                    %(failure_reason)s
                )
                ON CONFLICT (event_id) DO NOTHING
                RETURNING id
                """,
                {**event, "raw_id": raw_id}
            )

            inserted = cur.fetchone()

            if inserted is None:
                cur.execute(
                    """
                    UPDATE raw_events
                    SET processing_status = 'DUPLICATE',
                        processed_at = NOW()
                    WHERE id = %s
                    """,
                    (raw_id,)
                )
                return True

            recompute_transaction(cur, event["transaction_id"])

            refresh_affected_windows(
                cur,
                event["event_timestamp"],
                event["service_code"],
                event["channel"],
            )

            cur.execute(
                """
                UPDATE raw_events
                SET processing_status = 'PROCESSED',
                    processed_at = NOW()
                WHERE id = %s
                """,
                (raw_id,)
            )

    return True


def main():
    print("Worker de paiements démarré.", flush=True)

    while True:
        try:
            with psycopg.connect(
                DATABASE_URL,
                row_factory=dict_row
            ) as conn:
                processed = process_one(conn)

            if not processed:
                time.sleep(POLL_INTERVAL)

        except Exception as exc:
            print(f"Erreur worker : {exc}", flush=True)
            time.sleep(2)


if __name__ == "__main__":
    main()





