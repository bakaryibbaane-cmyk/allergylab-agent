"""Chargement du fichier de données et de son dictionnaire des colonnes.

charger() rend le tableau tel que le fichier le contient. Il règle la façon
de lire chaque colonne et ne fait rien d'autre : aucun recodage, aucun
filtrage, aucune colonne retirée ou renommée, aucune valeur manquante
comblée. Ce que les valeurs veulent dire reste à la charge de l'équipe.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
NOM_FICHIER = "allergenchipchallenge-data-corrected-final-hdh-sfa.csv"
FICHIER = RACINE / "donnees" / NOM_FICHIER
DICTIONNAIRE = RACINE / "kit" / "colonnes.csv"

# La table inventée de douze lignes, pour les tests et les démonstrations.
EXEMPLE = RACINE / "kit" / "exemple" / "mini.csv"

# Le fichier que lit charger() appelé sans argument. `uv run kit evaluer
# --exemple` le remplace un moment par la table inventée (voir utiliser).
en_cours = FICHIER

# Contexte isolé par exécution : le CSV actif n'est jamais écrit dans le fichier officiel.
_tableau_actif = ContextVar('allergylab_tableau_actif', default=None)
_dictionnaire_actif = ContextVar('allergylab_dictionnaire_actif', default=None)

# Les quinze premières colonnes forment le bloc clinique ; toutes les
# suivantes forment le bloc dosage.
NB_CLINIQUES = 15

# La colonne qui donne le type de puce de chaque patient.
COLONNE_PUCE = "Chip_Type"

# Une virgule, ou une lettre accentuée ou non.
VIRGULE_OU_LETTRE = r",|[^\W\d_]"


@contextmanager
def utiliser(chemin):
    """Le temps du bloc with, charger() appelé sans argument lit chemin au lieu du fichier publié.

    C'est ainsi que la batterie d'exemple porte sur la table inventée sans
    que l'agent de l'équipe, qui appelle charger(), change une ligne.
    """
    global en_cours
    avant, en_cours = en_cours, chemin
    try:
        yield
    finally:
        en_cours = avant


@contextmanager
def utiliser_tableau(tableau, dictionnaire=None):
    """Expose temporairement un DataFrame aux outils de l'agent, sans changer le CSV officiel.

    Le contexte est isolé par exécution et restauré même en cas d'erreur.
    Le dictionnaire est limité aux colonnes connues réellement présentes.
    """
    import pandas as pd

    if not isinstance(tableau, pd.DataFrame):
        raise TypeError("Le jeu actif doit être un DataFrame pandas.")
    table = tableau.copy(deep=True)
    if dictionnaire is None:
        base = colonnes()
        base = base[base["colonne"].isin(table.columns)].copy()
        if COLONNE_PUCE in table.columns:
            for nom in [c for c in base.columns if c.startswith("puce_")]:
                puce = nom.removeprefix("puce_")
                sous_groupe = table.loc[table[COLONNE_PUCE].astype(str) == puce]
                base[nom] = [
                    bool(not sous_groupe.empty and c in sous_groupe.columns and sous_groupe[c].notna().any())
                    for c in base["colonne"]
                ]
        dictionnaire = base.reset_index(drop=True)
    else:
        dictionnaire = dictionnaire.copy(deep=True)
        dictionnaire = dictionnaire[dictionnaire["colonne"].isin(table.columns)].reset_index(drop=True)

    token_table = _tableau_actif.set(table)
    token_dict = _dictionnaire_actif.set(dictionnaire)
    try:
        yield
    finally:
        _dictionnaire_actif.reset(token_dict)
        _tableau_actif.reset(token_table)


def charger(chemin=None):
    """Rend le tableau complet, une colonne par colonne du fichier.

    Sans chemin, le fichier publié (ou la table que utiliser() a mise à sa place).

    Règles de lecture :
    - séparateur « ; », encodage UTF-8 (le BOM éventuel est retiré du nom
      de la première colonne) ;
    - seule une cellule vide devient une valeur manquante ;
    - bloc dosage : nombres, avec la virgule comme séparateur décimal ;
    - bloc clinique : une colonne dont une cellule contient une virgule ou
      une lettre reste en texte, telle quelle ; les autres sont des nombres.
    """
    actif = _tableau_actif.get()
    if chemin is None and actif is not None:
        return actif.copy(deep=True)

    # Tout est d'abord lu en texte, pour décider ensuite colonne par colonne.
    # keep_default_na=False : un texte comme « NA » reste un texte.
    tableau = pd.read_csv(
        chemin or en_cours,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
        na_values=[""],
    )
    for position, nom in enumerate(tableau.columns):
        cellules = tableau[nom]
        if position >= NB_CLINIQUES:
            nombres = cellules.str.replace(",", ".", regex=False)
            tableau[nom] = _en_nombres(nombres, nom)
        elif cellules.str.contains(VIRGULE_OU_LETTRE, regex=True, na=False).any():
            pass  # une virgule ou une lettre : la colonne reste en texte
        else:
            tableau[nom] = _en_nombres(cellules, nom)
    return tableau


def lecture(colonne):
    """« nombre » ou « texte », selon la façon dont charger() a lu la colonne."""
    return "nombre" if pd.api.types.is_numeric_dtype(colonne) else "texte"


def colonnes(chemin=DICTIONNAIRE):
    """Rend le dictionnaire des colonnes (kit/colonnes.csv) sous forme de tableau.

    Une ligne par colonne du fichier : colonne, bloc (clinique ou dosage),
    lecture (nombre ou texte), puis une colonne puce_<type> par type de
    puce, vraie si la colonne est renseignée pour au moins un patient de
    cette puce.
    """
    actif = _dictionnaire_actif.get()
    if chemin == DICTIONNAIRE and actif is not None:
        return actif.copy(deep=True)
    return pd.read_csv(
        chemin,
        encoding="utf-8",
        dtype={"colonne": str, "bloc": str, "lecture": str},
        true_values=["vrai"],
        false_values=["faux"],
    )


def _en_nombres(cellules, nom):
    """Convertit une colonne en nombres, avec un message clair si c'est impossible."""
    try:
        return pd.to_numeric(cellules)
    except ValueError as erreur:
        raise ValueError(
            f"Colonne {nom} : une cellule ne se lit pas comme un nombre ({erreur})."
        ) from None
