"""Lecture des CSV importés. Signé : équipe 5."""

import pandas as pd
import pytest

from equipe.analyse.lecture_csv import LectureImpossible, lire
from kit import donnees


@pytest.mark.parametrize("sep", [";", ",", "\t", "|"])
def test_separateurs(sep):
    tableau, separateur, _ = lire("a|b|c\n1|2|x\n3|4|y\n".replace("|", sep).encode())
    assert separateur == sep and tableau.shape == (2, 3)


@pytest.mark.parametrize("encodage", ["utf-8", "utf-8-sig", "cp1252"])
def test_accents_conserves(encodage):
    tableau, _, _ = lire("ville;âge\nChâtelet;12\nÉvry;30\n".encode(encodage))
    assert list(tableau.columns) == ["ville", "âge"] and tableau["ville"].tolist() == ["Châtelet", "Évry"]


def test_virgule_decimale_devient_nombre():
    tableau, _, _ = lire(b"d;e\n1,25;2.5\n0;3\n")
    assert tableau["d"].tolist() == [1.25, 0.0] and tableau["e"].tolist() == [2.5, 3.0]


def test_colonne_mixte_reste_texte_sans_perte():
    tableau, _, _ = lire(b"x;y\n1;a\n2;3\n")
    assert not pd.api.types.is_numeric_dtype(tableau["y"]) and tableau["y"].tolist() == ["a", "3"]


def test_seules_les_cellules_vides_sont_manquantes():
    tableau, _, _ = lire(b"a;b\n1;NA\n ;ok\n3;\n")
    assert tableau["a"].isna().tolist() == [False, True, False]
    assert tableau["b"].iloc[0] == "NA" and pd.isna(tableau["b"].iloc[2])


def test_moins_un_et_neuf_inchanges():
    tableau, _, _ = lire(b"a\n-1\n9\n5\n".replace(b"a\n", b"a;b\n").replace(b"\n-1", b"\n-1;1").replace(b"\n9", b"\n9;2").replace(b"\n5", b"\n5;3"))
    assert tableau["a"].tolist() == [-1.0, 9.0, 5.0]


def test_noms_en_double_ou_vides():
    tableau, _, _ = lire(b"a;a;\n1;2;3\n")
    assert list(tableau.columns) == ["a", "a_2", "colonne_3"]


@pytest.mark.parametrize("brut", [b"", b"  \n", b"a;b\n", b"une colonne\nx\ny\n"])
def test_fichiers_inutilisables(brut):
    with pytest.raises(LectureImpossible):
        lire(brut)


def test_ligne_mal_formee():
    with pytest.raises(LectureImpossible):
        lire(b"a;b\n1;2;3;4\n5;6\n")


def test_octets_non_modifies():
    brut = b"a;b\n1,5;2\n"
    copie = bytes(brut)
    lire(brut)
    assert brut == copie


def test_fichier_officiel_relu_donne_les_memes_colonnes_numeriques_et_valeurs_que_le_kit():
    """Régression : l'ancien import ne reconnaissait que 6 colonnes numériques sur 247."""
    tableau, separateur, _ = lire(donnees.FICHIER.read_bytes(), donnees.colonnes())
    kit = donnees.charger()
    assert separateur == ";" and tableau.shape == kit.shape == (4271, 256)
    num_import = {c for c in tableau.columns if pd.api.types.is_numeric_dtype(tableau[c])}
    num_kit = {c for c in kit.columns if pd.api.types.is_numeric_dtype(kit[c])}
    assert num_import == num_kit and len(num_kit) == 247
    for colonne in ("Age", "Act_d_1", "Che_a"):
        pd.testing.assert_series_equal(tableau[colonne].astype(float), kit[colonne].astype(float), check_names=False)
    assert tableau["Age"].isna().sum() == 61


def test_codes_en_liste_du_bloc_clinique_ne_deviennent_pas_des_decimales():
    """« 1,3 » dans Treatment_of_rhinitis = codes 1 et 3 : la colonne reste en texte, comme dans le kit."""
    tableau, _, _ = lire(donnees.FICHIER.read_bytes(), donnees.colonnes())
    assert not pd.api.types.is_numeric_dtype(tableau["Treatment_of_rhinitis"])
    assert (tableau["Treatment_of_rhinitis"] == "1,3").sum() == 6


def test_colonne_inconnue_ambigue_reste_en_texte_avec_avertissement():
    tableau, _, _ = lire(b"id;code;dose\n1;0;0,25\n2;1,3;1,5\n3;2;0,75\n")
    assert not pd.api.types.is_numeric_dtype(tableau["code"]) and tableau["code"].tolist() == ["0", "1,3", "2"]
    assert tableau["dose"].tolist() == [0.25, 1.5, 0.75]  # plusieurs chiffres : une vraie décimale
    assert any("code" in a for a in tableau.attrs["avertissements"])
