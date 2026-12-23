"""Tests de mesure.py, hors ligne, sur la table inventée de kit/exemple/.

La table inventée compte 4 patients par puce. Le seuil réel (30) n'y est
jamais atteint : pour tester « effectif suffisant », on baisse le seuil le
temps d'un test. Le fichier réel n'est jamais ouvert. Signé : équipe 5.
"""

from pathlib import Path

import pytest

from equipe.outils import mesure
from kit import donnees

MINI = Path(__file__).resolve().parents[2] / "kit" / "exemple" / "mini.csv"


@pytest.fixture
def tableau(monkeypatch):
    """La table inventée à la place du fichier réel, pour tout le module mesure."""
    table = donnees.charger(MINI)
    monkeypatch.setattr(mesure.donnees, "charger", lambda: table)
    return table


def test_colonne_inconnue(tableau):
    assert mesure.effectif_mesure("Colonne_Inventee") == 0
    assert mesure.verifier_perimetre("Colonne_Inventee").startswith("abstention")
    # Connue du dictionnaire, absente de la table inventée : pas de devinette non plus.
    assert mesure.effectif_mesure("Ory_c_2") == 0
    assert mesure.valeurs_speciales("Colonne_Inventee") == [0, 0]


def test_puce_inconnue(tableau):
    assert mesure.effectif_mesure("Act_d_1", "ISAC_V3") == 0
    assert "inconnue" in mesure.verifier_perimetre("Act_d_1", "ISAC_V3")


def test_colonne_non_mesuree_par_la_puce(tableau):
    # Aca_m n'est renseignée que pour ALEX.
    assert mesure.effectif_mesure("Aca_m", "ISAC_V1") == 0
    assert "n'est mesurée par aucune puce" in mesure.verifier_perimetre("Aca_m", "ISAC_V1")
    assert mesure.effectif_mesure("Aca_m", "ALEX") == 4


def test_effectif_sous_le_seuil(tableau):
    # 4 patients ALEX mesurés, seuil de 30.
    texte = mesure.verifier_perimetre("Act_d_1", "ALEX")
    assert texte.startswith("abstention")
    assert "4 patients" in texte and "minimum 30" in texte


def test_effectif_suffisant(tableau, monkeypatch):
    monkeypatch.setattr(mesure, "EFFECTIF_MINIMAL", 3)
    assert mesure.verifier_perimetre("Act_d_1", "ALEX") == 4
    assert mesure.verifier_perimetre("Act_d_1") == 12


def test_taux_de_renseignement_dans_le_perimetre(tableau, monkeypatch):
    monkeypatch.setattr(mesure, "EFFECTIF_MINIMAL", 3)
    # Api_m_1 : ALEX et ISAC_V1, soit 8 patients : le périmètre est ces deux puces, pas les 12 lignes.
    assert mesure.verifier_perimetre("Api_m_1") == 8
    # Aca_m : ALEX seule. Ses 4 patients sont tous mesurés : plus d'abstention à 33 %.
    assert mesure.verifier_perimetre("Aca_m") == 4
    # Un vide n'est pas un zéro : seuls les patients mesurés comptent.
    assert mesure.effectif_mesure("Aca_m") == 4
    # Le seuil de 50 % s'applique dans le périmètre : 1 patient ALEX mesuré sur 4.
    alex = tableau.index[tableau["Chip_Type"] == "ALEX"]
    tableau.loc[alex[1:], "Aca_m"] = None
    monkeypatch.setattr(mesure, "EFFECTIF_MINIMAL", 1)
    texte = mesure.verifier_perimetre("Aca_m")
    assert texte.startswith("abstention") and "25%" in texte and "ALEX seule" in texte


def test_perimetre_en_mots(tableau):
    assert mesure.perimetre("Aca_m") == "ALEX seule"
    assert mesure.perimetre("Api_m_1") == "ALEX et ISAC_V1"
    assert mesure.perimetre("Act_d_1") == "tout le fichier"
    assert mesure.perimetre("Aca_m", "ISAC_V1") == "la puce ISAC_V1"
    assert mesure.prefixe("Aca_m") == "Calculé sur ALEX seule : "
    assert mesure.prefixe("Act_d_1") == "" and mesure.prefixe("Aca_m", "ALEX") == ""


def test_seuil_de_30_dans_le_perimetre(tableau):
    # Sans changer le seuil : Aca_m, ALEX seule, 4 patients mesurés < 30.
    texte = mesure.verifier_perimetre("Aca_m")
    assert texte.startswith("abstention") and "4 patients" in texte and "ALEX seule" in texte


def test_colonne_mesuree_par_aucune_puce_reste_une_abstention(tableau, monkeypatch):
    dictionnaire = donnees.colonnes()
    dictionnaire.loc[dictionnaire["colonne"] == "Aca_m", ["puce_ALEX", "puce_ISAC_V1", "puce_ISAC_V2"]] = False
    monkeypatch.setattr(mesure.donnees, "colonnes", lambda: dictionnaire)
    texte = mesure.verifier_perimetre("Aca_m")
    assert texte.startswith("abstention") and "aucune puce" in texte
    assert mesure.effectif_mesure("Aca_m") == 0


def test_valeurs_speciales_signalees_sans_recodage(tableau):
    tableau.loc[0, "Act_d_1"] = -1  # patient ALEX
    tableau.loc[1, "Act_d_1"] = -1  # patient ISAC_V1
    tableau.loc[3, "Age_of_onsets"] = "9"  # colonne restée en texte, patient ALEX
    assert mesure.valeurs_speciales("Act_d_1") == [2, 0]
    assert mesure.valeurs_speciales("Act_d_1", "ALEX") == [1, 0]
    assert mesure.valeurs_speciales("Age_of_onsets") == [0, 1]
    # Signalées, pas exclues : l'effectif les compte encore.
    assert mesure.effectif_mesure("Act_d_1") == 12
    assert tableau.loc[0, "Act_d_1"] == -1


def test_9_est_signale_et_conserve_dans_toutes_les_colonnes(tableau):
    for ligne in (0, 1, 2):
        tableau.loc[ligne, "Rural_or_urban_area"] = 9
    assert mesure.effectif_mesure("Rural_or_urban_area") == 12
    assert mesure.valeurs_speciales("Rural_or_urban_area") == [0, 3]
    assert mesure.valeurs_speciales("Rural_or_urban_area", "ALEX") == [0, 1]
    tableau.loc[3, "Treatment_of_rhinitis"] = "9"
    assert mesure.effectif_mesure("Treatment_of_rhinitis") == 12
    assert mesure.valeurs_speciales("Treatment_of_rhinitis") == [0, 1]


def test_9_ne_fait_pas_baisser_le_denominateur(tableau, monkeypatch):
    for ligne in (0, 1, 2):
        tableau.loc[ligne, "Rural_or_urban_area"] = 9
    monkeypatch.setattr(mesure, "EFFECTIF_MINIMAL", 10)
    assert mesure.verifier_perimetre("Rural_or_urban_area") == 12


def test_9_est_signale_sauf_pour_age(tableau):
    tableau.loc[0, "Age"] = 9
    assert mesure.valeurs_speciales("Age")[1] == 0
    assert mesure.effectif_mesure("Age") == 12

    for colonne in ("Blood_Month_sample", "Act_d_1", "Treatment_of_athsma"):
        valeur = "9" if str(tableau[colonne].dtype) in ("string", "str", "object") else 9
        tableau.loc[0, colonne] = valeur
        assert mesure.valeurs_speciales(colonne)[1] >= 1
        assert mesure.effectif_mesure(colonne) == 12

    assert mesure.COLONNES_9_NON_RENSEIGNE == ()



def test_est_clinique(tableau):
    assert mesure.est_clinique("Rural_or_urban_area") and mesure.est_clinique("Age")
    assert not mesure.est_clinique("Act_d_1")
    assert not mesure.est_clinique("Colonne_Inventee")
