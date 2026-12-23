"""Lecture d'un CSV importé dans l'interface : encodage, séparateur, décimales, manquants. Signé : équipe 5.

Défaut corrigé : l'ancien import laissait pandas deviner les types, et un nombre écrit avec une virgule
décimale (« 1,5 », cas de tous les dosages du fichier officiel) restait du texte. Sur le fichier officiel
relu par cet import, 6 colonnes sur 247 seulement étaient numériques.

Règles :
- les octets reçus ne sont jamais modifiés ; la lecture se fait sur une copie en mémoire ;
- encodage : utf-8-sig, puis cp1252, puis latin-1 ;
- séparateur : celui qui donne le même nombre de champs (> 1) sur le plus de lignes de l'échantillon ;
- seule une cellule vide (ou d'espaces) est une valeur manquante ; « NA », « ? » restent du texte ;
- une colonne devient numérique seulement si TOUTES ses cellules renseignées sont des nombres
  (point ou virgule décimale) ; sinon elle reste en texte, sans perte ;
- piège : dans le bloc clinique du fichier officiel, une virgule sépare des CODES (« 1,3 » = codes 1 et 3),
  pas une décimale. Pour une colonne connue du dictionnaire, la règle de kit/donnees.py s'applique par bloc ;
  pour une colonne inconnue, un cas ambigu (virgules à un chiffre dans une colonne de petits codes) reste
  en texte et un avertissement est rendu dans tableau.attrs["avertissements"] ;
- les valeurs -1 et 9 ne sont pas touchées (leur sens est vérifié dans le dictionnaire, pas ici).
"""

import csv
import io
import re

import pandas as pd

ENCODAGES = ("utf-8-sig", "cp1252", "latin-1")
SEPARATEURS = (";", ",", "\t", "|")
_POINT = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")
_VIRGULE = re.compile(r"^[+-]?(\d+,\d*|,\d+)$")


class LectureImpossible(ValueError):
    """Le message dit pourquoi le fichier n'est pas lisible et quoi faire."""


def _decoder(brut):
    for encodage in ENCODAGES[:-1]:
        try:
            return brut.decode(encodage), encodage
        except UnicodeDecodeError:
            continue
    return brut.decode("latin-1"), "latin-1"


def _separateur(texte):
    echantillon = texte[:200_000].splitlines()[:60]
    meilleur, score_max = None, (0, 0)
    for separateur in SEPARATEURS:
        try:
            tailles = [len(ligne) for ligne in csv.reader(echantillon, delimiter=separateur) if ligne]
        except csv.Error:
            continue
        if not tailles:
            continue
        courant = max(set(tailles), key=tailles.count)
        if courant >= 2 and (tailles.count(courant), courant) > score_max:
            meilleur, score_max = separateur, (tailles.count(courant), courant)
    return meilleur


def _nombre(cellule):
    t = cellule.strip()
    if _POINT.match(t):
        return float(t)
    if _VIRGULE.match(t):
        return float(t.replace(",", "."))
    return None


def _en_nombres(serie):
    """Série de flottants si toutes les cellules renseignées sont des nombres, sinon None."""
    renseignees = serie.dropna()
    if renseignees.empty:
        return None
    lues = {}
    for texte in renseignees.unique():
        valeur = _nombre(texte)
        if valeur is None:
            return None
        lues[texte] = valeur
    return serie.map(lues).astype(float)


_LISTE_DE_CODES = re.compile(r"^\d,\d$")


def _ressemble_a_des_codes(serie):
    """Colonne de petits codes entiers où quelques cellules portent « c,c » : la virgule sépare sans doute des codes."""
    avec_virgule = serie[serie.str.contains(",", na=False)]
    autres = serie.dropna().drop(avec_virgule.index)
    if avec_virgule.empty or not avec_virgule.str.match(_LISTE_DE_CODES).all():
        return False
    return bool(autres.str.match(r"^\d{1,2}$").all()) and serie.nunique() <= 15


def lire(brut, dictionnaire=None):
    """Lit un CSV (octets). Rend (tableau, séparateur, encodage). Lève LectureImpossible avec un message clair.

    `dictionnaire` (facultatif) : tableau avec les colonnes « colonne » et « bloc » (kit.donnees.colonnes()).
    Il sert à lire les colonnes connues comme le fait le kit.
    """
    if not brut or not brut.strip():
        raise LectureImpossible("Le fichier est vide. Choisissez un CSV avec une ligne d'en-tête et au moins une ligne de données.")
    texte, encodage = _decoder(brut)
    separateur = _separateur(texte)
    if separateur is None:
        raise LectureImpossible("Aucun séparateur reconnu (« ; », « , », tabulation ou « | ») : vérifiez que le fichier est un CSV à deux colonnes ou plus.")
    try:
        brut_pd = pd.read_csv(io.StringIO(texte), sep=separateur, dtype=str, keep_default_na=False, na_values=[""], header=None, on_bad_lines="error")
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as erreur:
        raise LectureImpossible(f"Le CSV est mal formé ({str(erreur)[:120]}). Vérifiez les guillemets et le nombre de champs par ligne.") from None
    noms = []
    for position, nom in enumerate(brut_pd.iloc[0].tolist(), start=1):
        propre = ("" if pd.isna(nom) else str(nom)).replace("\ufeff", "").strip() or f"colonne_{position}"
        while propre in noms:  # doublon : « x », « x_2 », « x_3 »
            propre = f"{propre}_2" if not re.search(r"_\d+$", propre) else re.sub(r"_(\d+)$", lambda m: f"_{int(m.group(1)) + 1}", propre)
        noms.append(propre)
    tableau = brut_pd.iloc[1:].reset_index(drop=True)
    tableau.columns = noms
    if tableau.empty:
        raise LectureImpossible("Le fichier n'a qu'une ligne d'en-tête et aucune ligne de données.")
    blocs = dict(zip(dictionnaire["colonne"], dictionnaire["bloc"])) if dictionnaire is not None else {}
    avertissements = []
    for colonne in tableau.columns:
        propre = tableau[colonne].astype("string").str.strip()
        propre = propre.where(propre != "", pd.NA)
        bloc = blocs.get(colonne)
        if bloc == "clinique" and propre.str.contains(r",|[A-Za-z]", regex=True, na=False).any():
            nombres = None  # règle du kit : virgule ou lettre dans le bloc clinique, la colonne reste en texte
        elif bloc is None and _ressemble_a_des_codes(propre):
            nombres = None
            avertissements.append(f"{colonne} : des cellules du type « 1,3 » peuvent être des listes de codes plutôt que des décimales ; colonne gardée en texte.")
        else:
            nombres = _en_nombres(propre)
        tableau[colonne] = nombres if nombres is not None else propre
    tableau.attrs["avertissements"] = avertissements
    return tableau, separateur, encodage
