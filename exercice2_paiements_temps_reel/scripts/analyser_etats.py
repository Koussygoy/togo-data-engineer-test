import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

FICHIER = Path("exercice2_paiements_temps_reel/data/paiements_eservices_2026-11.jsonl")

CORRESPONDANCE = {
    "PAIEMENT_INITIE": "INITIE",
    "PAIEMENT_REUSSI": "REUSSI",
    "PAIEMENT_ECHOUE": "ECHOUE",
    "PAIEMENT_REMBOURSE": "REMBOURSE",
    "payment.initiated": "INITIE",
    "payment.succeeded": "REUSSI",
    "payment.failed": "ECHOUE",
    "payment.refunded": "REMBOURSE",
}

transactions = defaultdict(list)
evenements_vus = {}

def normaliser(event):
    if event.get("schema_version") == 2:
        tx = event.get("tx") or {}
        event_id = event.get("eventId")
        tx_id = tx.get("id")
        type_event = CORRESPONDANCE.get(event.get("eventType"))
        montant = tx.get("amount")
        timestamp = event.get("occurredAt")

        if not isinstance(timestamp, (int, float)) or isinstance(timestamp, bool):
            return None

        date = datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc)
    else:
        event_id = event.get("event_id")
        tx_id = event.get("transaction_id")
        type_event = CORRESPONDANCE.get(event.get("type"))
        montant = event.get("montant")
        timestamp = event.get("ts")

        if not isinstance(timestamp, str):
            return None

        date = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        date = date.astimezone(timezone.utc)

    if not event_id or not tx_id or not type_event or montant is None:
        return None

    return {
        "event_id": event_id,
        "type": type_event,
        "date": date,
        "montant": Decimal(str(montant)),
    }

for ligne in FICHIER.open(encoding="utf-8"):
    try:
        event = json.loads(ligne)
        if not isinstance(event, dict):
            continue

        evenement = normaliser(event)
        if evenement is None:
            continue

        event_id = evenement["event_id"]

        if event_id in evenements_vus:
            continue

        evenements_vus[event_id] = evenement
        tx_id = evenement_tx_id = (
            event.get("transaction_id")
            if event.get("schema_version") != 2
            else (event.get("tx") or {}).get("id")
        )
        transactions[tx_id].append(evenement)

    except (json.JSONDecodeError, ValueError, TypeError, OverflowError):
        continue

etats_finaux = Counter()
cas_particuliers = Counter()

for tx_id, evenements in transactions.items():
    evenements.sort(key=lambda e: (e["date"], e["event_id"]))
    types = [e["type"] for e in evenements]
    dernier = types[-1]
    etats_finaux[dernier] += 1

    if "REMBOURSE" in types and "REUSSI" not in types:
        cas_particuliers["REMBOURSE_SANS_REUSSITE"] += 1

    if len(types) != len(set(types)):
        cas_particuliers["EVENEMENTS_MEME_TYPE_REPETES"] += 1

print("\n========== ÉTATS FINAUX PROVISOIRES ==========")
for etat in ["INITIE", "REUSSI", "ECHOUE", "REMBOURSE"]:
    print(f"{etat}: {etats_finaux[etat]}")

print("\nTotal des transactions :", sum(etats_finaux.values()))

print("\n========== CAS PARTICULIERS ==========")
for cas, nombre in cas_particuliers.most_common():
    print(f"{cas}: {nombre}")
