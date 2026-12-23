"""Tests statistiques avec numpy seulement (scipy n'est pas dans le verrouillage : règle 6). Signé : équipe 5.

Les p-values viennent de la bêta incomplète régularisée et de la gamma incomplète régularisée (fractions continues).
Elles sont comparées à scipy dans equipe/tests/test_tests_stat.py (valeurs de référence écrites en dur).
Chaque fonction rend des nombres ; None quand le test n'a pas de sens (groupe trop petit, valeurs constantes).
"""

import math

import numpy as np

_EPS, _ITER, _TINY = 1e-14, 500, 1e-300


def _fraction_beta(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (_TINY if abs(d) < _TINY else d)
    h = d
    for m in range(1, _ITER + 1):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + aa * d
            d = 1.0 / (_TINY if abs(d) < _TINY else d)
            c = 1.0 + aa / c
            c = _TINY if abs(c) < _TINY else c
            delta = d * c
            h *= delta
        if abs(delta - 1.0) < _EPS:
            break
    return h


def beta_incomplete(a, b, x):
    """Bêta incomplète régularisée I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    devant = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return devant * _fraction_beta(a, b, x) / a
    return 1.0 - devant * _fraction_beta(b, a, 1.0 - x) / b


def gamma_incomplete_haute(a, x):
    """Gamma incomplète régularisée supérieure Q(a, x)."""
    if x <= 0.0:
        return 1.0
    if x < a + 1.0:
        terme = somme = 1.0 / a
        n = a
        for _ in range(_ITER):
            n += 1.0
            terme *= x / n
            somme += terme
            if abs(terme) < abs(somme) * _EPS:
                break
        return max(0.0, 1.0 - somme * math.exp(-x + a * math.log(x) - math.lgamma(a)))
    b = x + 1.0 - a
    c, d = 1.0 / _TINY, 1.0 / b
    h = d
    for i in range(1, _ITER + 1):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = 1.0 / (_TINY if abs(d) < _TINY else d)
        c = b + an / c
        c = _TINY if abs(c) < _TINY else c
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < _EPS:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def student_p(t, ddl):
    """P(|T| >= |t|), loi de Student à ddl degrés de liberté."""
    return beta_incomplete(ddl / 2.0, 0.5, ddl / (ddl + t * t))


def khi2_p(valeur, ddl):
    return gamma_incomplete_haute(ddl / 2.0, valeur / 2.0)


def rangs(valeurs):
    """Rangs moyens (1 = plus petit)."""
    v = np.asarray(valeurs, dtype=float)
    ordre = np.argsort(v, kind="mergesort")
    tries, res, i = v[ordre], np.empty(len(v)), 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and tries[j + 1] == tries[i]:
            j += 1
        res[ordre[i : j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return res


def kruskal(groupes):
    """Kruskal-Wallis (corrigé des égalités). Rend (H, ddl, p, effectifs) ; None sous 2 groupes non vides ou si tout est égal."""
    gs = [np.asarray(g, dtype=float)[~np.isnan(np.asarray(g, dtype=float))] for g in groupes]
    gs = [g for g in gs if len(g) > 0]
    if len(gs) < 2:
        return None
    r, n = rangs(np.concatenate(gs)), sum(len(g) for g in gs)
    h, debut = 0.0, 0
    for g in gs:
        h += r[debut : debut + len(g)].sum() ** 2 / len(g)
        debut += len(g)
    h = 12.0 / (n * (n + 1)) * h - 3.0 * (n + 1)
    _, effectifs = np.unique(r, return_counts=True)
    correction = 1.0 - float(np.sum(effectifs.astype(float) ** 3 - effectifs)) / (n**3 - n)
    if correction <= 0:
        return None
    h /= correction
    return float(h), len(gs) - 1, khi2_p(h, len(gs) - 1), [len(g) for g in gs]


def correlation_p(x, y, methode="spearman"):
    """(coefficient, p bilatéral, n) sur les paires complètes ; None si moins de 3 paires ou une variable constante.

    Spearman = Pearson sur les rangs. p par la loi de Student (approximation usuelle, fiable dès n ≈ 10).
    """
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = ~(np.isnan(x) | np.isnan(y))
    x, y = x[ok], y[ok]
    if len(x) < 3:
        return None
    if methode == "spearman":
        x, y = rangs(x), rangs(y)
    elif methode != "pearson":
        raise ValueError("Méthode attendue : pearson ou spearman.")
    if x.std() == 0 or y.std() == 0:
        return None
    r = max(-1.0, min(1.0, float(np.corrcoef(x, y)[0, 1])))
    n = len(x)
    p = 0.0 if abs(r) == 1.0 else student_p(r * math.sqrt((n - 2) / (1 - r * r)), n - 2)
    return r, p, n


def benjamini_hochberg(p_values):
    """p ajustées (taux de fausses découvertes) ; None reste None. Même ordre qu'en entrée."""
    p = [(i, v) for i, v in enumerate(p_values) if v is not None]
    ajustees = [None] * len(p_values)
    m, minimum = len(p), 1.0
    for rang, (i, v) in reversed(list(enumerate(sorted(p, key=lambda t: t[1]), start=1))):
        minimum = min(minimum, v * m / rang)
        ajustees[i] = minimum
    return ajustees
