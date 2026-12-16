
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Chemin absolu du dossier exercice1_pipeline_batch
BASE_DIR = Path(__file__).resolve().parents[1]

# Charger explicitement le fichier .env du projet
ENV_FILE = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)


def get_connection():
    """
    Établit une connexion PostgreSQL avec les schémas du projet.
    """

    connection = psycopg.connect(
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT"),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        options="-c search_path=staging,core,quarantaine,public"
    )

    return connection
