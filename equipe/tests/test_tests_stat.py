"""tests_stat.py contre des références scipy calculées hors du projet (valeurs écrites en dur). Signé : équipe 5."""

import math

import numpy as np
import pytest

from equipe.analyse import tests_stat as ts
from kit import donnees

A = [23, 25, 31, 28, 40, 35, 22, 29, 33, 27, 38, 30]
B = [41, 39, 45, 50, 38, 44, 47, 52, 43, 40, 46, 49]
C = [30, 28, 35, 33, 31, 29, 36, 34, 32, 30, 37, 31]


def proche(a, b, tol=1e-7):
    return math.isclose(a, b, rel_tol=tol, abs_tol=1e-15)


def test_lois():
    assert proche(ts.khi2_p(3.84, 1), 0.05004352124870519, 1e-8) and proche(ts.khi2_p(10, 4), 0.04042768199451279, 1e-8)
    assert ts.khi2_p(0, 3) == 1.0


def test_kruskal_contre_scipy():
    h, ddl, p, effectifs = ts.kruskal([A, B, C])
    assert ddl == 2 and effectifs == [12, 12, 12] and proche(h, 23.000902527075805, 1e-9) and proche(p, 1.0125523288038928e-05)


def test_spearman_contre_scipy():
    r, p, n = ts.correlation_p([1, 2, 3, 4, 5, 6, 7, 8], [2, 1, 4, 3, 6, 5, 8, 7], "spearman")
    assert n == 8 and proche(r, 0.9047619047619048, 1e-9) and proche(p, 0.002008275505429469)


def test_benjamini_hochberg_contre_scipy():
    attendu = [0.02, 0.04, 0.04, 0.02]
    assert all(proche(a, b, 1e-9) for a, b in zip(ts.benjamini_hochberg([0.01, 0.04, 0.03, 0.005]), attendu))
    assert ts.benjamini_hochberg([0.5, None, 0.01])[1] is None


def test_cas_limites():
    assert ts.kruskal([[1, 2, 3]]) is None and ts.kruskal([[], [1, 2], []]) is None and ts.kruskal([[5, 5], [5, 5]]) is None
    assert ts.correlation_p([1, 2], [1, 2]) is None and ts.correlation_p([1, 1, 1], [1, 2, 3]) is None
    assert ts.correlation_p([1, 2, 3, np.nan], [1, 2, 4, 5], "pearson")[2] == 3
    with pytest.raises(ValueError):
        ts.correlation_p([1, 2, 3], [1, 2, 4], "kendall")


def test_sur_les_vraies_donnees_age_par_puce_et_age_act_d_1():
    t = donnees.charger()
    groupes = [t[t.Chip_Type == k].Age.dropna() for k in ("ALEX", "ISAC_V1", "ISAC_V2")]
    h, ddl, p, effectifs = ts.kruskal(groupes)
    assert effectifs == [1139, 2351, 720] and proche(h, 73.87140639251042, 1e-9) and proche(p, 9.099717641579596e-17, 1e-5)
    r, p, n = ts.correlation_p(t.Age, t.Act_d_1, "spearman")
    assert n == 4210 and proche(r, -0.10855257099796932, 1e-9) and proche(p, 1.639269336211668e-12, 1e-5)
    r, p, _ = ts.correlation_p(t.Age, t.Act_d_1, "pearson")
    assert proche(r, -0.08539329627617791, 1e-9) and proche(p, 2.8698777337228426e-08, 1e-5)


def test_paires_de_correlation_effectif_p_et_ajustement():
    from equipe.analyse.phase2 import correlation_pairs

    t = donnees.charger()
    paires = correlation_pairs(t, ["Age", "Act_d_1", "Bet_v_1"], "spearman")
    assert len(paires) == 3 and set(paires.columns) == {"variable_a", "variable_b", "coefficient", "n", "p", "p_ajustee_BH"}
    ligne = paires[(paires.variable_a == "Age") & (paires.variable_b == "Act_d_1")].iloc[0]
    assert ligne["n"] == 4210 and proche(ligne["coefficient"], -0.10855257099796932, 1e-9)
    assert (paires["p_ajustee_BH"] >= paires["p"]).all()
    kendall = correlation_pairs(t.head(300), ["Age", "Act_d_1"], "kendall")
    assert kendall["p"].isna().all() and kendall["n"].iloc[0] > 0
