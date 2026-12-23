"""ML exploratoire : lignes complètes, aucune valeur inventée. Signé : équipe 5."""

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")  # scikit-learn est hors verrouillage : uv run --with scikit-learn

from equipe.analyse import ml_exploratoire as ml
from kit import donnees


def table():
    rng = np.random.default_rng(0)
    t = pd.DataFrame({"a": rng.normal(size=40), "b": rng.normal(size=40), "c": rng.normal(size=40)})
    t.loc[:9, "c"] = np.nan  # 10 patients sans la valeur c (non mesuré)
    return t


def test_les_lignes_incompletes_sont_ecartees_pas_completees():
    arr, index, ecartees = ml._prepare(table(), ["a", "b", "c"])
    assert arr.shape == (30, 3) and ecartees == 10 and list(index) == list(range(10, 40))
    assert not np.isnan(arr).any()


def test_standardisation_sur_les_lignes_analysees():
    arr, _, _ = ml._prepare(table(), ["a", "b"])
    assert np.allclose(arr.mean(axis=0), 0, atol=1e-9) and np.allclose(arr.std(axis=0), 1, atol=1e-9)


def test_trop_peu_de_lignes_complete_donne_un_message_clair():
    t = pd.DataFrame({"a": [1, 2, np.nan, np.nan], "b": [np.nan, np.nan, 3, 4]})
    with pytest.raises(ValueError, match="ne sont pas remplacés"):
        ml._prepare(t, ["a", "b"])


def test_codes_speciaux_exclus_sur_demande_sont_traites_comme_des_vides():
    t = pd.DataFrame({"a": [1, 2, 9, 4, 5, 6], "b": [1, 2, 3, -1, 5, 6]})
    arr, index, ecartees = ml._prepare(t, ["a", "b"], exclude_special=True)
    assert len(arr) == 4 and ecartees == 2


def test_resultats_et_reproductibilite():
    t = table()
    c1, m1 = ml.clustering(t, ["a", "b"], 3)
    c2, _ = ml.clustering(t, ["a", "b"], 3)
    assert m1["n_analyse"] == 40 and c1["cluster"].tolist() == c2["cluster"].tolist()
    coords, variance, meta = ml.pca_projection(t, ["a", "b", "c"])
    assert meta["n_analyse"] == 30 and meta["lignes_incompletes_ecartees"] == 10 and len(variance) == 2
    _, meta_a = ml.anomaly_detection(t, ["a", "b"], contamination=0.1)
    assert meta_a["n_atypiques"] == 4


def test_cas_reel_dosages_mesures_par_des_puces_differentes():
    """Régression : quatre allergènes de couverture inégale faisaient imputer 1 920 patients sur 4 271."""
    t = donnees.charger()
    colonnes = ["Act_d_8", "Api_m_1", "Api_m_4"]
    arr, index, ecartees = ml._prepare(t, colonnes)
    assert len(arr) + ecartees == len(t) and len(arr) == int(t[colonnes].notna().all(axis=1).sum())
    assert not t.loc[index, colonnes].isna().any().any()


def test_ml_signale_les_codes_ambigus_et_leur_exclusion():
    t = pd.DataFrame({"a": [1, -1, 3, 4, 5], "b": [1, 2, 9, 4, 5]})
    _, _, meta = ml.pca_projection(t, ["a", "b"], exclude_special=True)
    assert meta["codes_ambigus_observes"] == {"a": {"-1": 1, "9": 0}, "b": {"-1": 0, "9": 1}}
    assert meta["exclusion_codes_ambigus_active"] is True
