import argparse
import time
from pathlib import Path

import requests


def main():
    parser = argparse.ArgumentParser(
        description="Simulateur de rejeu des événements de paiement"
    )
    parser.add_argument(
        "--file",
        default="exercice2_paiements_temps_reel/data/paiements_eservices_2026-11.jsonl"
    )
    parser.add_argument("--url", default="http://localhost:8000/events")
    parser.add_argument("--rate", type=float, default=50)
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument(
        "--start-line",
        type=int,
        default=1,
        help="Numéro de la première ligne à envoyer (à partir de 1)"
    )
    args = parser.parse_args()

    if args.rate <= 0:
        parser.error("--rate doit être supérieur à zéro")

    if args.start_line < 1:
        parser.error("--start-line doit être supérieur ou égal à 1")

    source = Path(args.file)

    if not source.exists():
        raise FileNotFoundError(source)

    interval = 1.0 / args.rate
    sent = 0
    errors = 0
    skipped = 0
    started = time.monotonic()

    print(f"Fichier : {source}")
    print(f"Destination : {args.url}")
    print(f"Débit cible : {args.rate} événements/seconde")
    print(f"Reprise à la ligne : {args.start_line}")
    print("Début du rejeu...")

    with requests.Session() as session:
        with source.open("rb") as file:
            for line_number, line in enumerate(file, start=1):

                if line_number < args.start_line:
                    skipped += 1
                    continue

                payload = line.rstrip(b"\r\n")

                target_time = started + sent * interval
                delay = target_time - time.monotonic()

                if delay > 0:
                    time.sleep(delay)

                try:
                    response = session.post(
                        args.url,
                        data=payload,
                        headers={"Content-Type": "application/octet-stream"},
                        timeout=args.timeout
                    )

                    if response.status_code not in (200, 202):
                        errors += 1
                        print(
                            f"Erreur ligne {line_number} : "
                            f"HTTP {response.status_code}"
                        )

                except requests.RequestException as exc:
                    errors += 1
                    print(f"Erreur ligne {line_number} : {exc}")

                sent += 1

                if sent % 1000 == 0:
                    elapsed = time.monotonic() - started
                    print(
                        f"Envoyés : {sent} | "
                        f"Ignorés : {skipped} | "
                        f"Erreurs : {errors} | "
                        f"Temps : {elapsed:.1f}s"
                    )

    elapsed = time.monotonic() - started

    print("\n========== BILAN DU REJEU ==========")
    print(f"Lignes ignorées : {skipped}")
    print(f"Lignes envoyées : {sent}")
    print(f"Erreurs HTTP/réseau : {errors}")
    print(f"Durée : {elapsed:.2f} secondes")
    print(
        f"Débit moyen : {sent / elapsed:.2f} événements/seconde"
        if elapsed > 0 else "Débit moyen : non disponible"
    )


if __name__ == "__main__":
    main()
