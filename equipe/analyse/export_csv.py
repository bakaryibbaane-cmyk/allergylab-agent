"""Export CSV sûr pour ouverture dans un tableur.

Neutralise les cellules textuelles susceptibles d'être interprétées comme des
formules. Les colonnes numériques restent numériques : un nombre négatif n'est
pas préfixé. Les octets CSV sont encodés en UTF-8 avec BOM pour Excel.
"""
from __future__ import annotations

import pandas as pd

# Caractères de contrôle/espace avant le déclencheur inclus pour éviter les
# contournements du type espace + "=" ou tabulation + "+".
_DECLENCHEURS = ("=", "+", "-", "@")


def securiser_cellules_csv(tableau: pd.DataFrame) -> pd.DataFrame:
    """Retourne une copie où les textes pouvant déclencher une formule sont neutralisés."""
    resultat = tableau.copy(deep=True)
    for colonne in resultat.columns:
        serie = resultat[colonne]
        if pd.api.types.is_numeric_dtype(serie) or pd.api.types.is_bool_dtype(serie):
            continue

        def neutraliser(valeur):
            if not isinstance(valeur, str):
                return valeur
            debut = valeur.lstrip(" \\t\\r\\n\\x00")
            if debut.startswith(_DECLENCHEURS):
                return "'" + valeur
            return valeur

        resultat[colonne] = serie.map(neutraliser)
    return resultat


def csv_securise(tableau: pd.DataFrame, *, index: bool = False) -> bytes:
    """Sérialise le tableau après neutralisation des textes à risque."""
    return securiser_cellules_csv(tableau).to_csv(index=index).encode("utf-8-sig")
