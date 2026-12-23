import pandas as pd

from equipe.analyse.export_csv import csv_securise, securiser_cellules_csv


def test_neutralise_formules_et_conserve_textes_normaux():
    df = pd.DataFrame({
        "texte": ["=1+1", "  +cmd", "-2", "@SUM(A1:A2)", "normal", None],
        "nombre": [-2.0, 3.0, 4.0, 5.0, 6.0, 7.0],
    })
    resultat = securiser_cellules_csv(df)
    assert resultat.loc[0, "texte"] == "'=1+1"
    assert resultat.loc[1, "texte"] == "'  +cmd"
    assert resultat.loc[2, "texte"] == "'-2"
    assert resultat.loc[3, "texte"] == "'@SUM(A1:A2)"
    assert resultat.loc[4, "texte"] == "normal"
    assert resultat.loc[5, "texte"] is None or pd.isna(resultat.loc[5, "texte"])
    assert resultat["nombre"].tolist() == df["nombre"].tolist()
    assert df.loc[0, "texte"] == "=1+1"  # aucune mutation de la source


def test_export_csv_utf8_bom_et_formule_neutralisee():
    contenu = csv_securise(pd.DataFrame({"commentaire": ["=HYPERLINK(\"x\")", "été"]}))
    assert contenu.startswith(bytes.fromhex("efbbbf"))
    assert b"'=HYPERLINK" in contenu
    assert "été".encode("utf-8") in contenu
