"""Le contexte de données actif ne doit jamais retomber sur le CSV officiel."""
import pandas as pd
import pytest

from kit import donnees


def test_charger_lit_le_dataframe_actif_et_revient_au_officiel():
    officiel = donnees.charger()
    actif = pd.DataFrame({
        "Patient_ID": ["X1", "X2"],
        "Chip_Type": ["ALEX", "ISAC_V1"],
        "Age": [12, 24],
        "Act_d_8": [None, 0.42],
    })

    with donnees.utiliser_tableau(actif):
        lu = donnees.charger()
        assert lu["Patient_ID"].tolist() == ["X1", "X2"]
        assert lu["Age"].tolist() == [12, 24]
        assert len(lu) == 2

        dico = donnees.colonnes().set_index("colonne")
        assert "Act_d_8" in dico.index
        assert bool(dico.loc["Act_d_8", "puce_ALEX"]) is False
        assert bool(dico.loc["Act_d_8", "puce_ISAC_V1"]) is True

    pd.testing.assert_frame_equal(donnees.charger(), officiel)


def test_contexte_actif_est_restaure_apres_exception():
    officiel = donnees.charger()
    actif = pd.DataFrame({
        "Patient_ID": ["X1"],
        "Chip_Type": ["ALEX"],
        "Age": [8],
    })
    with pytest.raises(RuntimeError):
        with donnees.utiliser_tableau(actif):
            assert donnees.charger()["Patient_ID"].tolist() == ["X1"]
            raise RuntimeError("test")
    pd.testing.assert_frame_equal(donnees.charger(), officiel)


def test_colonnes_inconnues_ne_recoivent_pas_de_sens_invente():
    actif = pd.DataFrame({
        "Patient_ID": ["X1"],
        "Chip_Type": ["ALEX"],
        "Age": [8],
        "Nouvelle_variable": [123],
    })
    with donnees.utiliser_tableau(actif):
        assert "Nouvelle_variable" not in donnees.colonnes()["colonne"].tolist()


def test_outils_agent_utilisent_le_csv_actif_sans_revenir_au_officiel():
    from equipe.outils.proportion import proportion_positifs
    from equipe.outils.qualite_donnees import qualite_donnees

    officiel = donnees.charger()
    actif = officiel.loc[officiel["Chip_Type"] == "ALEX"].head(40).copy()
    actif["Patient_ID"] = [f"IMPORT-{i:03d}" for i in range(len(actif))]
    assert len(actif) == 40

    with donnees.utiliser_tableau(actif):
        proportion = proportion_positifs("Act_d_1")
        qualite = qualite_donnees("Act_d_1", "ALEX")
        assert "40 mesurés" in proportion
        assert "40 patients (ALEX)" in qualite

    # Une fois le contexte terminé, le fichier officiel est de nouveau utilisé.
    assert len(donnees.charger()) == len(officiel)
