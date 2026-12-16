
import hashlib
import shutil
import sys
import uuid
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "inbox"

sys.path.insert(0, str(SCRIPTS_DIR))

from db_connection import get_connection
from load_raw_data import load_file, calculate_file_hash


@pytest.fixture
def connection():
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def get_counts(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM imports")
        imports = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM raw_releves")
        raw_rows = cursor.fetchone()[0]

    return imports, raw_rows


def test_renamed_file_is_not_imported_again(connection, tmp_path):
    source = DATA_DIR / "releves_prix_2026-10.csv"
    renamed = tmp_path / "releves_renomme.csv"

    shutil.copy2(source, renamed)

    before = get_counts(connection)

    with connection.transaction():
        load_file(renamed, connection)

    after = get_counts(connection)

    assert after == before


def test_idempotent_replay(connection, tmp_path):
    source = DATA_DIR / "releves_prix_2026-10.csv"
    test_file = tmp_path / "replay_test.csv"

    shutil.copy2(source, test_file)

    # Ajouter un saut de ligne pour créer une empreinte distincte.
    with test_file.open("ab") as file:
        file.write(b"\n")

    file_hash = calculate_file_hash(test_file)

    before = get_counts(connection)

    try:
        with connection.transaction():
            load_file(test_file, connection)

        after_first_import = get_counts(connection)

        assert after_first_import[0] == before[0] + 1
        assert after_first_import[1] > before[1]

        with connection.transaction():
            load_file(test_file, connection)

        after_second_import = get_counts(connection)

        assert after_second_import == after_first_import

    finally:
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id
                    FROM imports
                    WHERE file_hash = %s
                    """,
                    (file_hash,)
                )
                result = cursor.fetchone()

                if result is not None:
                    import_id = result[0]

                    cursor.execute(
                        "DELETE FROM raw_releves WHERE import_id = %s",
                        (import_id,)
                    )

                    cursor.execute(
                        "DELETE FROM imports WHERE id = %s",
                        (import_id,)
                    )


def test_rollback_removes_temporary_import(connection):
    unique_hash = hashlib.sha256(
        str(uuid.uuid4()).encode()
    ).hexdigest()

    with pytest.raises(RuntimeError):
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO imports (file_name, file_hash, status)
                    VALUES (%s, %s, 'STARTED')
                    """,
                    ("test_rollback.csv", unique_hash)
                )

            raise RuntimeError("Erreur volontaire")

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM imports
            WHERE file_hash = %s
            """,
            (unique_hash,)
        )

        assert cursor.fetchone()[0] == 0
