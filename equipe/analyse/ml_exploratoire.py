# Nécessite scikit-learn, non installé dans le verrouillage du projet (règle 6, test_dependances_figees) ; lancer avec uv run --with scikit-learn
"""Méthodes ML exploratoires (non supervisées : pas de cible, pas de découpage train/test). Résultats non diagnostiques et non causaux.

Analyse sur lignes complètes : aucune valeur n'est imputée. La standardisation est apprise sur les lignes analysées."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

SPECIAL = (-1, 9)


def _prepare(df: pd.DataFrame, columns: list[str], exclude_special: bool = False):
    if not columns:
        raise ValueError("Sélectionner au moins une variable.")
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise KeyError(f"Colonnes absentes : {missing}")
    x = df[columns].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    if exclude_special:
        x = x.mask(x.isin(SPECIAL))
    # Lignes complètes seulement : un vide n'est pas remplacé. Dans les dosages, un vide veut souvent dire
    # « non mesuré par cette puce » ; l'imputer par la médiane inventait des valeurs (1 920 patients sur 4 271
    # pour quatre allergènes mesurés par des puces différentes) et mélangeait des populations.
    complete = x.notna().all(axis=1)
    exclues = int((~complete).sum())
    x = x.loc[complete]
    if len(x) < 3:
        raise ValueError(
            f"Moins de trois patients ont une valeur pour toutes les variables choisies ({exclues} lignes incomplètes écartées). "
            "Les vides ne sont pas remplacés : choisissez des variables mesurées par les mêmes puces."
        )
    arr = StandardScaler().fit_transform(x)
    return arr, x.index, exclues



def _special_counts(df: pd.DataFrame, columns: list[str], exclude_special: bool) -> dict:
    """Compte les codes ambigus dans les variables sélectionnées, avant exclusion éventuelle."""
    counts = {}
    for column in columns:
        values = pd.to_numeric(df[column], errors="coerce")
        n_minus = int((values == -1).sum())
        n_nine = int((values == 9).sum())
        if n_minus or n_nine:
            counts[column] = {"-1": n_minus, "9": n_nine}
    return {
        "codes_ambigus_observes": counts,
        "exclusion_codes_ambigus_active": bool(exclude_special),
    }

def pca_projection(df: pd.DataFrame, columns: list[str], exclude_special: bool = False):
    arr, index, excluded = _prepare(df, columns, exclude_special)
    if arr.shape[1] < 2:
        raise ValueError("La PCA nécessite au moins deux variables.")
    model = PCA(n_components=2, random_state=42)
    coords = model.fit_transform(arr)
    out = pd.DataFrame({"PC1": coords[:, 0], "PC2": coords[:, 1]}, index=index)
    meta = {"n_analyse": len(out), "lignes_incompletes_ecartees": excluded}
    meta.update(_special_counts(df, columns, exclude_special))
    return out, model.explained_variance_ratio_, meta


def clustering(df: pd.DataFrame, columns: list[str], n_clusters: int = 3, exclude_special: bool = False):
    arr, index, excluded = _prepare(df, columns, exclude_special)
    if not 2 <= n_clusters <= min(10, len(arr) - 1):
        raise ValueError("Le nombre de groupes doit être compris entre 2 et min(10, n-1).")
    labels = KMeans(n_clusters=n_clusters, random_state=42, n_init=10).fit_predict(arr)
    meta = {"n_analyse": len(index), "lignes_incompletes_ecartees": excluded, "methode": "KMeans"}
    meta.update(_special_counts(df, columns, exclude_special))
    return pd.DataFrame({"cluster": labels.astype(str)}, index=index), meta


def anomaly_detection(df: pd.DataFrame, columns: list[str], contamination: float = 0.03,
                      exclude_special: bool = False):
    arr, index, excluded = _prepare(df, columns, exclude_special)
    if not 0.001 <= contamination <= 0.2:
        raise ValueError("contamination doit être entre 0,001 et 0,2.")
    labels = IsolationForest(contamination=contamination, random_state=42).fit_predict(arr)
    out = pd.DataFrame({"statut": np.where(labels == -1, "atypique", "habituel")}, index=index)
    return out, {"n_analyse": len(index), "lignes_incompletes_ecartees": excluded,
                 "n_atypiques": int((labels == -1).sum()), "methode": "IsolationForest"}
