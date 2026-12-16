import json
from collections import defaultdict, Counter
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path

path = Path("exercice2_paiements_temps_reel/data/paiements_eservices_2026-11.jsonl")

types = {
    "PAIEMENT_INITIE": "INITIE",
    "PAIEMENT_REUSSI": "REUSSI",
    "PAIEMENT_ECHOUE": "ECHOUE",
    "PAIEMENT_REMBOURSE": "REMBOURSE",
    "payment.initiated": "INITIE",
    "payment.succeeded": "REUSSI",
    "payment.failed": "ECHOUE",
    "payment.refunded": "REMBOURSE",
}

evenements = defaultdict(list)
vus = set()

for ligne in path.open(encoding="utf-8"):
    try:
        e = json.loads(ligne)
        if not isinstance(e, dict):
            continue

        if e.get("schema_version") == 2:
            tx = e.get("tx") or {}
            event_id = e.get("eventId")
            tx_id = tx.get("id")
            type_event = types.get(e.get("eventType"))
            montant = tx.get("amount")
            service = (e.get("service") or {}).get("code")
            canal = (e.get("payment") or {}).get("provider")
            ts = e.get("occurredAt")
            date = datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
        else:
            event_id = e.get("event_id")
            tx_id = e.get("transaction_id")
            type_event = types.get(e.get("type"))
            montant = e.get("montant")
            service = e.get("service_code")
            canal = e.get("canal")
            date = datetime.fromisoformat(e["ts"].replace("Z", "+00:00"))
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)

        if not event_id or not tx_id or not type_event or montant is None:
            continue
        if event_id in vus:
            continue

        vus.add(event_id)
        evenements[tx_id].append({
            "type": type_event,
            "montant": Decimal(str(montant)),
            "date": date,
            "service": service,
            "canal": canal,
        })

    except (json.JSONDecodeError, ValueError, TypeError, KeyError, OverflowError):
        continue

ecarts = []

for tx_id, liste in evenements.items():
    initiations = [e for e in liste if e["type"] == "INITIE"]
    reussites = [e for e in liste if e["type"] == "REUSSI"]

    if initiations and reussites:
        ini = initiations[0]
        suc = reussites[0]

        if ini["montant"] != suc["montant"]:
            ecarts.append({
                "id": tx_id,
                "initie": ini["montant"],
                "reussi": suc["montant"],
                "difference": suc["montant"] - ini["montant"],
                "service": suc["service"] or ini["service"],
                "canal": suc["canal"] or ini["canal"],
            })

print("\n========== ANALYSE DES ECARTS ==========")
print("Transactions avec montant différent :", len(ecarts))

print("\n========== REPARTITION DES ECARTS ==========")
for delta, nombre in Counter(str(e["difference"]) for e in ecarts).most_common():
    print(f"Écart de {delta} XOF : {nombre}")

print("\n========== REPARTITION PAR CANAL ==========")
for canal, nombre in Counter(str(e["canal"]) for e in ecarts).most_common():
    print(f"{canal} : {nombre}")

print("\n========== REPARTITION PAR SERVICE ==========")
for service, nombre in Counter(str(e["service"]) for e in ecarts).most_common():
    print(f"{service} : {nombre}")

print("\n========== DETAIL DES ECARTS ==========")
for e in sorted(ecarts, key=lambda x: x["difference"], reverse=True):
    print(
        f'{e["id"]} | service={e["service"]} | canal={e["canal"]} '
        f'| initié={e["initie"]} | réussi={e["reussi"]} '
        f'| écart={e["difference"]}'
    )
