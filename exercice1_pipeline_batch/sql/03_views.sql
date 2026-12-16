-- =====================================================
-- VUE 1 : EVOLUTION MENSUELLE DES PRIX
-- =====================================================

CREATE OR REPLACE VIEW core.v_prix_mensuels AS
SELECT
    DATE_TRUNC('month', date_releve)::DATE AS mois,
    code_marche,
    produit,
    unite_reference,
    COUNT(*) AS nombre_observations,
    ROUND(AVG(prix_normalise), 2) AS prix_moyen,
    ROUND(MIN(prix_normalise), 2) AS prix_minimum,
    ROUND(MAX(prix_normalise), 2) AS prix_maximum
FROM core.price_observations
GROUP BY
    DATE_TRUNC('month', date_releve)::DATE,
    code_marche,
    produit,
    unite_reference;


-- =====================================================
-- VUE 2 : ALERTES DE HAUSSE SUPERIEURE A 15 %
-- =====================================================

CREATE OR REPLACE VIEW core.v_alertes_hausse AS

WITH evolution AS (
    SELECT
        mois,
        code_marche,
        produit,
        unite_reference,
        prix_moyen,

        LAG(mois) OVER (
            PARTITION BY code_marche, produit, unite_reference
            ORDER BY mois
        ) AS mois_precedent,

        LAG(prix_moyen) OVER (
            PARTITION BY code_marche, produit, unite_reference
            ORDER BY mois
        ) AS prix_moyen_precedent

    FROM core.v_prix_mensuels
)

SELECT
    mois,
    mois_precedent,
    code_marche,
    produit,
    unite_reference,
    prix_moyen_precedent,
    prix_moyen,
    ROUND(
        ((prix_moyen - prix_moyen_precedent)
        / NULLIF(prix_moyen_precedent, 0)) * 100,
        2
    ) AS hausse_pourcentage
FROM evolution
WHERE prix_moyen_precedent > 0
  AND prix_moyen > prix_moyen_precedent * 1.15;