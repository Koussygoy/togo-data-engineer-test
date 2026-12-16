
import hashlib
from pathlib import Path

import pandas as pd
from psycopg.types.json import Jsonb

from db_connection import get_connection
from profile_data import load_csv


# Dossier contenant les fichiers CSV mensuels
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "inbox"


def calculate_file_hash(file_path):
    """Calcule l'empreinte SHA-256 du fichier."""
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def load_file(file_path, connection):
    """Enregistre un fichier et ses lignes brutes dans PostgreSQL."""

    file_hash = calculate_file_hash(file_path)
    dataframe = load_csv(file_path)

    # Éviter de traiter deux fois le même fichier
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO imports (file_name, file_hash, status)
            VALUES (%s, %s, 'STARTED')
            ON CONFLICT (file_hash) DO NOTHING
            RETURNING id;
            """,
            (file_path.name, file_hash)
        )

        result = cursor.fetchone()

        if result is None:
            print(f"Fichier déjà importé : {file_path.name}")
            return

        import_id = result[0]

        # Remplacer les valeurs manquantes par None
        dataframe = dataframe.astype(object).where(
            pd.notna(dataframe), None
        )

        raw_records = dataframe.to_dict(orient="records")

        # Enregistrer chaque ligne brute
        cursor.executemany(
            """
            INSERT INTO raw_releves
                (import_id, line_number, raw_data)
            VALUES (%s, %s, %s);
            """,
            [
                (import_id, index + 2, Jsonb(record))
                for index, record in enumerate(raw_records)
            ]
        )

        # Mettre à jour le suivi de l'importation
        cursor.execute(
            """
            UPDATE imports
            SET status = 'COMPLETED',
                total_rows = %s
            WHERE id = %s;
            """,
            (len(raw_records), import_id)
        )

    print(
        f"Import réussi : {file_path.name} "
        f"| {len(raw_records)} lignes "
        f"| import_id={import_id}"
    )


def main():
    files = sorted(DATA_DIR.glob("releves_prix_*.csv"))

    if not files:
        print("Aucun fichier mensuel trouvé.")
        return

    connection = get_connection()

    try:
        for file_path in files:
            try:
                # Chaque fichier est traité dans sa propre transaction.
                with connection.transaction():
                    load_file(file_path, connection)

            except Exception as error:
                print(f"Erreur pour {file_path.name} : {error}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
