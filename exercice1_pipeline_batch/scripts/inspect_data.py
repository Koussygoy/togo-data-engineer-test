
from pathlib import Path
from io import StringIO
import csv
import pandas as pd

# Dossier contenant les fichiers CSV
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "inbox"


def detect_encoding(file_path):
    """Détecte l'encodage du fichier."""
    raw_data = file_path.read_bytes()

    for encoding in ("utf-8-sig", "cp1252"):
        try:
            content = raw_data.decode(encoding)
            return content, encoding
        except UnicodeDecodeError:
            continue

    raise ValueError(f"Encodage non reconnu : {file_path.name}")


def detect_separator(content):
    """Détecte le séparateur CSV."""
    sample = content[:5000]
    dialect = csv.Sniffer().sniff(sample, delimiters=",;|\t")
    return dialect.delimiter


def inspect_file(file_path):
    """Inspecte un fichier CSV sans le modifier."""
    content, encoding = detect_encoding(file_path)
    separator = detect_separator(content)

    df = pd.read_csv(
        StringIO(content),
        sep=separator,
        dtype=str
    )

    print("\n" + "=" * 60)
    print(f"FICHIER : {file_path.name}")
    print(f"ENCODAGE : {encoding}")
    print(f"SEPARATEUR : {repr(separator)}")
    print(f"NOMBRE DE LIGNES : {len(df)}")
    print(f"NOMBRE DE COLONNES : {len(df.columns)}")
    print(f"COLONNES : {list(df.columns)}")

    print("\nAPERÇU DES 3 PREMIÈRES LIGNES :")
    print(df.head(3).to_string(index=False))


def main():
    print("========== INSPECTION DES DONNEES ==========")

    files = sorted(DATA_DIR.glob("*.csv"))

    if not files:
        print("Aucun fichier CSV trouvé.")
        return

    for file_path in files:
        try:
            inspect_file(file_path)
        except Exception as error:
            print(f"ERREUR sur {file_path.name} : {error}")


if __name__ == "__main__":
    main()
