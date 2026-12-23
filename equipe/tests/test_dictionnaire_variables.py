"""Dictionnaire des 256 variables et classification quantitative / catégorielle. Signé : équipe 5."""

import pandas as pd
import pytest

from equipe.analyse import construire_dictionnaire
from equipe.analyse.phase2 import numeric_columns, quantitative_columns
from kit import donnees

CODEES = {"Gender", "Blood_Month_sample", "Rural_or_urban_area", "Sensitization", "Skin_Symptoms", "General_cofactors",
          "Treatment_of_rhinitis", "Treatment_of_athsma", "Age_of_onsets", "Treatment_of_atopic_dematitis"}


@pytest.fixture(scope="module")
def dico():
    return construire_dictionnaire.construire()


def test_une_ligne_par_variable_dans_l_ordre_du_fichier(dico):
    tableau = donnees.charger()
    assert len(dico) == 256 and dico["nom"].tolist() == list(tableau.columns)


def test_effectifs_de_manquants_recalcules_independamment(dico):
    tableau = donnees.charger()
    for _, ligne in dico.iterrows():
        assert ligne["valeurs_manquantes"] == tableau[ligne["nom"]].isna().sum()
        assert ligne["pourcentage_manquantes"] == pytest.approx(100 * tableau[ligne["nom"]].isna().mean(), abs=0.005)


def test_codes_speciaux_comptes_sans_rien_transformer(dico):
    tableau = donnees.charger()
    avant = tableau.copy()
    ligne = dico.set_index("nom").loc["Rural_or_urban_area"]
    assert ligne["compte_9"] == 2980 and ligne["compte_9"] == (tableau["Rural_or_urban_area"] == 9).sum()
    assert dico.set_index("nom").loc["Age", "compte_9"] == 157  # des âges réels, signalés comme tels
    assert "âge réel" in dico.set_index("nom").loc["Age", "problemes_detectes"]
    moins_un = dico[dico.famille.str.startswith("allergologique")]["compte_moins_1"].sum()
    assert moins_un == sum((tableau[c] == -1).sum() for c in tableau.columns[15:])
    pd.testing.assert_frame_equal(tableau, avant)


def test_nature_statistique_des_variables_pieges(dico):
    d = dico.set_index("nom")
    assert d.loc["Gender", "nature_statistique"] == "binaire"
    assert d.loc["Age", "nature_statistique"].startswith("quantitative")
    assert d.loc["Rural_or_urban_area", "nature_statistique"].startswith("catégorielle")
    assert d.loc["Patient_ID", "famille"] == "identifiant" and d.loc["Chip_Type", "famille"] == "technique"
    assert (d[d.famille.str.startswith("allergologique")].nature_statistique == "quantitative continue").all()
    assert d.loc["Rural_or_urban_area", "utilisation_stats"].startswith("fréquences seulement")


def test_aucune_incoherence_entre_valeurs_et_puces_qui_ne_mesurent_pas(dico):
    assert not dico["problemes_detectes"].str.contains("INCOHÉRENCE").any()


def test_ce_qui_n_est_pas_documente_est_dit(dico):
    d = dico.set_index("nom")
    assert d.loc["Sensitization", "fiabilite_de_la_description"] == "NON DOCUMENTÉE"
    assert d.loc["Act_d_1", "fiabilite_de_la_description"].startswith("nom de colonne seul")
    assert "sens non documenté" in d.loc["Act_d_1", "codes_speciaux_documentation"]


def test_le_fichier_livre_est_a_jour():
    livre = pd.read_csv(construire_dictionnaire.SORTIE, sep=";", encoding="utf-8-sig")
    frais = construire_dictionnaire.construire()
    assert livre.shape == frais.shape and livre["nom"].tolist() == frais["nom"].tolist()
    assert livre["valeurs_manquantes"].tolist() == frais["valeurs_manquantes"].tolist()


def test_variables_quantitatives_exclut_les_codes_cliniques():
    """Régression : Rural_or_urban_area avait une « moyenne » de 6.5 (code 9 = non renseigné pour 70 % des patients)."""
    tableau, dictionnaire = donnees.charger(), donnees.colonnes()
    toutes, quanti = set(numeric_columns(tableau)), set(quantitative_columns(tableau, dictionnaire))
    assert CODEES <= toutes and not (CODEES & quanti) and "Age" in quanti
    assert len(quanti) == 242 and quanti == toutes - CODEES
    assert set(quantitative_columns(tableau)) == toutes  # sans dictionnaire : comportement générique inchangé
