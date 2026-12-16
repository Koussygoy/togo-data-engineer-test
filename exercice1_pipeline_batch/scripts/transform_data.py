
import pandas as pd
from decimal import Decimal
from psycopg.types.json import Jsonb

from db_connection import get_connection
from normalization import normalize_product, normalize_unit, normalize_market
from load_references import load_market_references, load_unit_conversions
from price_conversion import parse_price, normalize_currency, convert_to_xof
from unit_conversion import convert_to_reference_unit


# ============================================================
# 1. PARSING DES DATES
# ============================================================

def parse_date(value, utc=False):
    if value is None or pd.isna(value) or not str(value).strip():
        return pd.NaT

    # Les dates peuvent être fournies avec ou sans heure.
    formats = (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%d/%m/%Y %H:%M:%S.%f",
    )

    value = str(value).strip()

    for date_format in formats:
        try:
            result = pd.to_datetime(
                value,
                format=date_format,
                errors="raise"
            )
            if utc:
                return result.tz_localize("UTC")
            return result
        except (ValueError, TypeError):
            continue

    # Dernier recours pour les chaînes ISO avec fuseau horaire.
    try:
        result = pd.to_datetime(value, errors="raise", utc=utc)
        if utc:
            return result
        if getattr(result, "tzinfo", None) is not None:
            return result.tz_localize(None)
        return result
    except (ValueError, TypeError):
        return pd.NaT


# ============================================================
# 2. CHARGEMENT DES DONNEES BRUTES
# ============================================================

def load_raw_observations():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT id, import_id, line_number, raw_data
                FROM raw_releves
                ORDER BY import_id, line_number;
            """)
            rows = cursor.fetchall()

        return pd.DataFrame(
            rows,
            columns=["id", "import_id", "line_number", "raw_data"]
        )
    finally:
        connection.close()


# ============================================================
# 3. EXTRACTION DES CHAMPS METIER
# ============================================================

def extract_business_fields(dataframe):
    business_fields = pd.json_normalize(dataframe["raw_data"])
    return pd.concat(
        [dataframe.drop(columns=["raw_data"]), business_fields],
        axis=1
    )


# ============================================================
# 4. DEDUPLICATION
# ============================================================

def deduplicate_observations(dataframe):
    observations = dataframe.copy()

    observations["date_saisie_tri"] = observations[
        "date_saisie"
    ].apply(lambda value: parse_date(value, utc=True))

    observations["conflit_dedup"] = False

    has_id = (
        observations["releve_id"].notna()
        & observations["releve_id"].astype(str).str.strip().ne("")
    )

    excluded = {
        "id", "import_id", "line_number",
        "date_saisie_tri", "conflit_dedup"
    }

    business_columns = [
        column for column in observations.columns
        if column not in excluded
    ]

    def normalize_value(value):
        if value is None:
            return None
        if isinstance(value, (dict, list)):
            return repr(value)
        try:
            if pd.isna(value):
                return None
        except (TypeError, ValueError):
            pass
        return str(value)

    def signature(row):
        return tuple(normalize_value(row[c]) for c in business_columns)

    kept = []
    duplicate_groups = 0
    exact_removed = 0
    conflicts = 0

    identified = observations[has_id]

    for releve_id, group in identified.groupby(
        identified["releve_id"].astype(str).str.strip(),
        sort=False
    ):
        if len(group) > 1:
            duplicate_groups += 1

        # Conserver les versions de dates différentes.
        for _, timestamp_group in group.groupby(
            "date_saisie_tri",
            dropna=False,
            sort=False
        ):
            signatures = timestamp_group.apply(signature, axis=1)
            unique_signatures = signatures.drop_duplicates()

            if len(unique_signatures) == 1:
                kept.append(timestamp_group.index[0])
                exact_removed += len(timestamp_group) - 1
            else:
                kept.extend(timestamp_group.index.tolist())
                observations.loc[
                    timestamp_group.index, "conflit_dedup"
                ] = True
                conflicts += 1
                print(
                    f"CONFLIT : {releve_id} "
                    "| versions différentes à la même date de saisie"
                )

    kept.extend(observations.index[~has_id].tolist())

    result = observations.loc[kept].copy().sort_index()
    result = result.drop(columns=["date_saisie_tri"])

    print("\n========== DEDUPLICATION ==========")
    print("Observations avant :", len(observations))
    print("Groupes avec doublons :", duplicate_groups)
    print("Doublons stricts supprimés :", exact_removed)
    print("Conflits détectés :", conflicts)
    print("Observations après :", len(result))
    print("Lignes supprimées :", len(observations) - len(result))

    return result.reset_index(drop=True)


# ============================================================
# 5. NORMALISATION
# ============================================================

def normalize_observations(dataframe, markets):
    observations = dataframe.copy()

    observations["produit_original"] = observations["produit"]
    observations["unite_originale"] = observations["unite"]

    reference_codes = markets["code_marche"].tolist()

    observations["produit"] = observations["produit"].apply(
        normalize_product
    )
    observations["unite"] = observations["unite"].apply(
        normalize_unit
    )
    observations["code_marche"] = observations["code_marche"].apply(
        lambda value: normalize_market(value, reference_codes)
    )

    return observations


# ============================================================
# 6. CONVERSIONS
# ============================================================

def has_valid_conversion(product, unit, conversions):
    if pd.isna(product) or pd.isna(unit):
        return False

    specific = conversions[
        (conversions["produit"] == product)
        & (conversions["unite"] == unit)
    ]

    if specific.empty:
        specific = conversions[
            (conversions["produit"] == "*")
            & (conversions["unite"] == unit)
        ]

    if specific.empty:
        return False

    try:
        return float(specific.iloc[0]["quantite_equivalente"]) > 0
    except (ValueError, TypeError):
        return False


# ============================================================
# 7. VALIDATION
# ============================================================

def validate_observations(dataframe, conversions):
    observations = dataframe.copy()

    observations["prix_parse"] = observations["prix"].apply(parse_price)
    observations["devise_normalisee"] = observations[
        "devise"
    ].apply(normalize_currency)

    observations["prix_xof"] = observations.apply(
        lambda row: convert_to_xof(
            row["prix_parse"], row["devise_normalisee"]
        ),
        axis=1
    )

    normalized = observations.apply(
        lambda row: convert_to_reference_unit(
            row["prix_xof"],
            row["produit"],
            row["unite"],
            conversions
        ),
        axis=1
    )

    observations["prix_normalise"] = normalized.apply(lambda x: x[0])
    observations["unite_reference"] = normalized.apply(lambda x: x[1])

    observations["date_releve_parse"] = observations[
        "date_releve"
    ].apply(parse_date)

    observations["date_saisie_parse"] = observations[
        "date_saisie"
    ].apply(lambda value: parse_date(value, utc=True))

    today = pd.Timestamp.now(tz="UTC").normalize()
    rejection_reasons = []

    for _, row in observations.iterrows():
        reasons = []

        if pd.isna(row["releve_id"]) or not str(row["releve_id"]).strip():
            reasons.append("Identifiant manquant")

        if pd.isna(row["date_releve_parse"]):
            reasons.append("Date de releve invalide")
        elif row["date_releve_parse"].normalize() > today.tz_localize(None):
            reasons.append("Date de releve future")

        if pd.isna(row["date_saisie_parse"]):
            reasons.append("Date de saisie invalide")
        elif row["date_saisie_parse"].normalize() > today:
            reasons.append("Date de saisie future")

        if pd.isna(row["code_marche"]):
            reasons.append("Marche inconnu")

        if pd.isna(row["produit"]):
            reasons.append("Produit non autorise")

        if pd.isna(row["unite"]):
            reasons.append("Unite inconnue")
        elif not has_valid_conversion(
            row["produit"], row["unite"], conversions
        ):
            reasons.append("Unite non convertible")

        if pd.isna(row["prix_parse"]):
            reasons.append("Prix invalide ou non positif")

        if pd.isna(row["devise_normalisee"]):
            reasons.append("Devise non reconnue")

        if bool(row.get("conflit_dedup", False)):
            reasons.append(
                "Conflit : plusieurs versions différentes à la même date de saisie"
            )

        rejection_reasons.append(reasons)

    observations["motifs_rejet"] = rejection_reasons
    observations["statut_validation"] = observations[
        "motifs_rejet"
    ].apply(lambda reasons: "VALIDE" if not reasons else "REJETE")

    return observations


# ============================================================
# 8. DETECTION DES PRIX ABERRANTS
# ============================================================

def detect_extreme_outliers(dataframe, multiplier=5):
    observations = dataframe.copy()

    valid = observations[
        observations["statut_validation"] == "VALIDE"
    ].copy()

    candidates = valid.sort_values(
        ["date_saisie_parse", "import_id", "line_number"],
        kind="mergesort"
    ).drop_duplicates(
        subset=["releve_id"],
        keep="last"
    )

    candidates["prix_numerique"] = pd.to_numeric(
        candidates["prix_normalise"],
        errors="coerce"
    )

    medians = candidates.groupby("produit")[
        "prix_numerique"
    ].median()

    extreme_count = 0

    for index, row in candidates.iterrows():
        price = pd.to_numeric(row["prix_normalise"], errors="coerce")
        median = medians.get(row["produit"])

        if pd.isna(price) or pd.isna(median) or median <= 0:
            continue

        if price > multiplier * median:
            reason = (
                f"Prix aberrant : supérieur à {multiplier} "
                "fois la médiane du produit"
            )
        elif price < median / multiplier:
            reason = (
                "Prix aberrant : inférieur au cinquième "
                "de la médiane du produit"
            )
        else:
            continue

        observations.at[index, "motifs_rejet"].append(reason)
        observations.at[index, "statut_validation"] = "REJETE"
        extreme_count += 1

    print("\n========== DETECTION DES PRIX ABERRANTS ==========")
    print("Produits analysés :", len(medians))
    print("Seuil utilisé :", multiplier, "fois la médiane")
    print("Prix extrêmes mis en quarantaine :", extreme_count)

    return observations


# ============================================================
# 9. PREPARATION POSTGRESQL
# ============================================================

def to_decimal(value):
    if value is None or pd.isna(value):
        return None
    return Decimal(str(value))


def to_datetime_utc(value):
    timestamp = pd.Timestamp(value)

    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize("UTC")
    else:
        timestamp = timestamp.tz_convert("UTC")

    return timestamp.to_pydatetime()


def prepare_price_record(row):
    return (
        str(row["releve_id"]).strip(),
        row["date_releve_parse"].date(),
        to_datetime_utc(row["date_saisie_parse"]),
        str(row["code_marche"]),
        str(row["produit"]),
        str(row["unite_originale"]),
        to_decimal(row["prix_parse"]),
        None if pd.isna(row["devise"]) else str(row["devise"]),
        str(row["devise_normalisee"]),
        to_decimal(row["prix_xof"]),
        to_decimal(row["prix_normalise"]),
        str(row["unite_reference"]),
        int(row["import_id"])
    )


# ============================================================
# 10. PERSISTANCE
# ============================================================

def persist_results(observations):
    valid = observations[
        observations["statut_validation"] == "VALIDE"
    ].copy()

    rejected = observations[
        observations["statut_validation"] == "REJETE"
    ].copy()

    valid = valid.sort_values(
        ["date_saisie_parse", "import_id", "line_number"],
        kind="mergesort"
    ).drop_duplicates(
        subset=["releve_id"],
        keep="last"
    )

    connection = get_connection()

    try:
        with connection.transaction():
            with connection.cursor() as cursor:

                records = [
                    prepare_price_record(row)
                    for _, row in valid.iterrows()
                ]

                if records:
                    cursor.executemany(
                        """
                        INSERT INTO price_observations (
                            releve_id, date_releve, date_saisie,
                            code_marche, produit, unite_originale,
                            prix_original, devise_originale,
                            devise_normalisee, prix_xof,
                            prix_normalise, unite_reference, import_id
                        )
                        VALUES (
                            %s, %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (releve_id)
                        DO UPDATE SET
                            date_releve = EXCLUDED.date_releve,
                            date_saisie = EXCLUDED.date_saisie,
                            code_marche = EXCLUDED.code_marche,
                            produit = EXCLUDED.produit,
                            unite_originale = EXCLUDED.unite_originale,
                            prix_original = EXCLUDED.prix_original,
                            devise_originale = EXCLUDED.devise_originale,
                            devise_normalisee = EXCLUDED.devise_normalisee,
                            prix_xof = EXCLUDED.prix_xof,
                            prix_normalise = EXCLUDED.prix_normalise,
                            unite_reference = EXCLUDED.unite_reference,
                            import_id = EXCLUDED.import_id,
                            updated_at = NOW()
                        WHERE
                            EXCLUDED.date_saisie > price_observations.date_saisie
                            OR (
                                EXCLUDED.date_saisie = price_observations.date_saisie
                                AND ROW(
                                    EXCLUDED.date_releve,
                                    EXCLUDED.code_marche,
                                    EXCLUDED.produit,
                                    EXCLUDED.unite_originale,
                                    EXCLUDED.prix_original,
                                    EXCLUDED.devise_originale,
                                    EXCLUDED.devise_normalisee,
                                    EXCLUDED.prix_xof,
                                    EXCLUDED.prix_normalise,
                                    EXCLUDED.unite_reference,
                                    EXCLUDED.import_id
                                ) IS DISTINCT FROM ROW(
                                    price_observations.date_releve,
                                    price_observations.code_marche,
                                    price_observations.produit,
                                    price_observations.unite_originale,
                                    price_observations.prix_original,
                                    price_observations.devise_originale,
                                    price_observations.devise_normalisee,
                                    price_observations.prix_xof,
                                    price_observations.prix_normalise,
                                    price_observations.unite_reference,
                                    price_observations.import_id
                                )
                            );
                        """,
                        records
                    )

                cursor.execute("""
                    SELECT import_id, line_number, raw_data
                    FROM raw_releves;
                """)

                raw_lookup = {
                    (imp, line): raw
                    for imp, line, raw in cursor.fetchall()
                }

                quarantine_records = []

                for _, row in rejected.iterrows():
                    key = (int(row["import_id"]), int(row["line_number"]))
                    raw = raw_lookup.get(key)

                    if raw is None:
                        raise ValueError(f"Données brutes introuvables : {key}")

                    for reason in row["motifs_rejet"]:
                        quarantine_records.append(
                            (key[0], key[1], Jsonb(raw), reason)
                        )

                if quarantine_records:
                    cursor.executemany(
                        """
                        INSERT INTO quarantine_records (
                            import_id, line_number, raw_data, rejection_reason
                        )
                        SELECT %s, %s, %s, %s
                        WHERE NOT EXISTS (
                            SELECT 1
                            FROM quarantine_records
                            WHERE import_id = %s
                              AND line_number = %s
                              AND rejection_reason = %s
                        );
                        """,
                        [
                            (imp, line, raw, reason, imp, line, reason)
                            for imp, line, raw, reason in quarantine_records
                        ]
                    )

                for import_id in observations["import_id"].unique():
                    part = observations[
                        observations["import_id"] == import_id
                    ]

                    valid_count = (
                        part["statut_validation"] == "VALIDE"
                    ).sum()

                    rejected_count = (
                        part["statut_validation"] == "REJETE"
                    ).sum()

                    cursor.execute(
                        """
                        UPDATE imports
                        SET status = 'COMPLETED',
                            valid_rows = %s,
                            rejected_rows = %s
                        WHERE id = %s;
                        """,
                        (
                            int(valid_count),
                            int(rejected_count),
                            int(import_id)
                        )
                    )

        print("\n========== ENREGISTREMENT POSTGRESQL ==========")
        print("Versions valides retenues :", len(valid))
        print("Observations rejetées :", len(rejected))
        print("Enregistrement transactionnel réussi.")

    finally:
        connection.close()


# ============================================================
# 11. EXECUTION PRINCIPALE
# ============================================================

def main():
    raw_data = load_raw_observations()
    observations = extract_business_fields(raw_data)

    observations = deduplicate_observations(observations)

    markets = load_market_references()
    conversions = load_unit_conversions()

    observations = normalize_observations(observations, markets)
    observations = validate_observations(observations, conversions)
    observations = detect_extreme_outliers(observations, multiplier=5)

    valid = observations[
        observations["statut_validation"] == "VALIDE"
    ]

    rejected = observations[
        observations["statut_validation"] == "REJETE"
    ]

    print("\n========== RESULTAT FINAL ==========")
    print("Total observations :", len(observations))
    print("Observations valides :", len(valid))
    print("Observations rejetées :", len(rejected))

    print("\n========== REPARTITION DES MOTIFS DE REJET ==========")

    if not rejected.empty:
        print(
            rejected["motifs_rejet"]
            .explode()
            .value_counts()
            .to_string()
        )

    persist_results(observations)


if __name__ == "__main__":
    main()
