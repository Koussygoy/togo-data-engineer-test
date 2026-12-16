
from transform_data import (
    load_raw_observations,
    extract_business_fields,
    deduplicate_observations,
    normalize_observations,
    validate_observations,
)

from load_references import (
    load_market_references,
    load_unit_conversions,
)


def main():
    # 1. Chargement des données
    raw_data = load_raw_observations()
    observations = extract_business_fields(raw_data)

    # 2. Déduplication
    observations = deduplicate_observations(observations)

    # 3. Chargement des références
    markets = load_market_references()
    conversions = load_unit_conversions()

    # 4. Normalisation et validation
    observations = normalize_observations(observations, markets)
    observations = validate_observations(observations, conversions)

    # 5. Sélection des observations valides
    valid = observations[
        observations["statut_validation"] == "VALIDE"
    ].copy()

    valid["prix_normalise"] = valid["prix_normalise"].astype(float)

    print("\n========== ANALYSE DES PRIX PAR PRODUIT ==========")

    statistics = valid.groupby("produit")["prix_normalise"].agg(
        nombre="count",
        minimum="min",
        moyenne="mean",
        mediane="median",
        maximum="max"
    )

    print(statistics.round(2).to_string())

    # 6. Détection statistique des valeurs aberrantes
    outlier_groups = []

    for product, group in valid.groupby("produit"):

        prices = group["prix_normalise"]

        q1 = prices.quantile(0.25)
        q3 = prices.quantile(0.75)
        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outliers = group[
            (prices < lower_bound)
            | (prices > upper_bound)
        ].copy()

        print(f"\nProduit : {product}")
        print(f"Nombre d'observations : {len(group)}")
        print(f"Q1 : {q1:.2f}")
        print(f"Q3 : {q3:.2f}")
        print(f"IQR : {iqr:.2f}")
        print(f"Seuil inférieur : {lower_bound:.2f}")
        print(f"Seuil supérieur : {upper_bound:.2f}")
        print(f"Valeurs suspectes : {len(outliers)}")

        if not outliers.empty:
            outliers["borne_inferieure"] = lower_bound
            outliers["borne_superieure"] = upper_bound
            outlier_groups.append(outliers)

    # 7. Affichage des observations suspectes
    print("\n========== LISTE DES VALEURS SUSPECTES ==========")

    if outlier_groups:
        all_outliers = __import__("pandas").concat(outlier_groups)

        columns = [
            "releve_id",
            "produit",
            "code_marche",
            "date_releve",
            "prix_normalise",
            "unite_reference",
            "borne_inferieure",
            "borne_superieure"
        ]

        print(
            all_outliers[columns]
            .sort_values(["produit", "prix_normalise"])
            .to_string(index=False)
        )

        print("\nTotal de valeurs suspectes :", len(all_outliers))

    else:
        print("Aucune valeur suspecte détectée.")


if __name__ == "__main__":
    main()
