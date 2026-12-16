
from db_connection import get_connection

try:
    connection = get_connection()

    print("CONNEXION REUSSIE !")

    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database(), current_user, version();")
        result = cursor.fetchone()

        print("Base de données :", result[0])
        print("Utilisateur :", result[1])
        print("Version PostgreSQL :", result[2])

    connection.close()

except Exception as error:
    print("ERREUR DE CONNEXION :", error)
