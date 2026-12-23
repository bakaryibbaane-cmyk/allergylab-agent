"""Construit le dictionnaire de référence des 256 variables. Signé : équipe 5.

    uv run python -m equipe.analyse.construire_dictionnaire

Sources : le fichier officiel (lu par kit.donnees.charger, sans modification), kit/colonnes.csv (bloc, lecture,
puces qui mesurent chaque colonne) et le dictionnaire officiel donnees/acc-dictionnaire-final.xls.

Règle de prudence : une signification n'est écrite que si le dictionnaire officiel la donne et si la correspondance
avec le nom de la colonne est évidente. Sinon la case dit « non documenté » ou « à confirmer ». Les valeurs -1 et 9 ne
sont jamais transformées : on les compte, et on dit ce que le dictionnaire permet d'affirmer (ou non).
"""

import pandas as pd

from kit import donnees

SORTIE = donnees.RACINE / "equipe" / "analyse" / "dictionnaire_variables.csv"
PUCES = ("ALEX", "ISAC_V1", "ISAC_V2")

# Variables cliniques : (description, nature statistique, famille, valeurs possibles, sens des codes, fiabilité de la correspondance)
CLINIQUES = {
    "Patient_ID": ("Identifiant anonymisé du patient", "identifiant", "identifiant", "texte unique", "", "documenté par le nom"),
    "Chip_Type": ("Technologie de puce utilisée (ALEX, ISAC_V1, ISAC_V2)", "catégorielle nominale", "technique", "ALEX, ISAC_V1, ISAC_V2", "", "documenté par le nom"),
    "Age": ("Âge du patient (unité non précisée dans le dictionnaire fourni ; années entières observées)", "quantitative discrète", "démographique", "entiers de 0 à 102",
            "aucun code documenté ; la valeur 9 est un âge réel", "documenté par le nom"),
    "Gender": ("Sexe : 1 = masculin (M), 0 = féminin (F)", "binaire", "démographique", "0, 1", "aucun", "dictionnaire officiel « Sexe »"),
    "Blood_Month_sample": ("Mois du prélèvement (1 à 12)", "catégorielle ordinale cyclique", "démographique", "1 à 12",
                           "la valeur 9 est le mois de septembre, pas un code", "dictionnaire officiel « Mois du prélèvement »"),
    "French_Residence_Department": ("Département de résidence, anonymisé (999 = non renseigné d'après le dictionnaire)", "catégorielle nominale", "démographique",
                                    "étiquettes anonymisées (deptA…)", "999 = non renseigné (dictionnaire) ; absent du fichier", "dictionnaire officiel « Département de résidence »"),
    "French_Region": ("Région de France, anonymisée", "catégorielle nominale", "démographique", "étiquettes anonymisées (regionA…)", "", "dictionnaire officiel « Région de France »"),
    "Rural_or_urban_area": ("Type d'habitat : 0 = rural, 1 = urbain, 9 = non renseigné", "catégorielle nominale (binaire + code 9)", "démographique", "0, 1, 9",
                            "9 = non renseigné (dictionnaire officiel « Type d'habitat »)", "dictionnaire officiel « Type d'habitat »"),
    "Sensitization": ("Sensibilisation (0/1) : variable absente du dictionnaire officiel fourni", "binaire", "clinique", "0, 1", "non documenté", "NON DOCUMENTÉE"),
    "Treatment_of_rhinitis": ("Traitement de la rhinite : 0 aucun, 1 anti-H1 local, 2 anti-H1 général, 3 anti-H1 + CS local, 4 CS général, 9 non renseigné", "catégorielle nominale, réponses multiples possibles (« 1,3 »)",
                              "clinique", "codes 0 à 4, 9 et listes de codes", "9 = non renseigné (dictionnaire officiel « Traitement rhinite »)", "correspondance par le nom, à confirmer"),
    "Treatment_of_athsma": ("Traitement de l'asthme (échelle GINA), codes 0 à 8 et 10, 9 non renseigné", "catégorielle nominale, réponses multiples possibles", "clinique",
                            "codes 0 à 8, 10, 9 et listes de codes", "9 = non renseigné (dictionnaire officiel « Traitement (New) GINA »)", "correspondance par le nom, à confirmer"),
    "Age_of_onsets": ("Âge d'apparition (allergie alimentaire) : 0 aucune, 1 avant 6 mois, 2 de 6 mois à 2 ans, 3 de 2 à 3 ans, 4 de 3 à 10 ans, 5 de 10 à 20 ans, 6 après 20 ans, 9 non renseigné",
                      "catégorielle ordinale (codes 1 à 6), réponses multiples possibles", "clinique", "codes 0 à 6, 9 et listes de codes",
                      "9 = non renseigné (dictionnaire officiel « Age d'apparition AA »)", "correspondance par le nom, à confirmer"),
    "Skin_Symptoms": ("Symptômes cutanés (0/1, 9 = sans objet ou non renseigné)", "catégorielle nominale (binaire + code 9)", "clinique", "0, 1, 9",
                      "9 = sans objet / non renseigné (dictionnaire officiel, variable « Peau/urticaire » probable)", "correspondance probable, à confirmer"),
    "General_cofactors": ("Cofacteurs généraux : 0 aucun connu, 1 effort, 2 AINS, 3 alcool, … 12 IPP, 9 non renseigné", "catégorielle nominale, réponses multiples possibles", "clinique",
                          "codes 0 à 12, 9 et listes de codes", "9 = non renseigné (dictionnaire officiel « COFACTEURS généraux »)", "correspondance par le nom, à confirmer"),
    "Treatment_of_atopic_dematitis": ("Traitement actuel de la dermatite atopique, codes 0 à 7, 9 non renseigné", "catégorielle nominale, réponses multiples possibles", "clinique",
                                      "codes 0 à 7, 9 et listes de codes", "9 = non renseigné (dictionnaire officiel « Traitement actuel DA »)", "correspondance par le nom, à confirmer"),
}


def _special(serie):
    """Comptage des valeurs spéciales possibles, sans rien transformer."""
    if not pd.api.types.is_numeric_dtype(serie):
        texte = serie.dropna().astype(str)
        return {"9": int((texte == "9").sum()), "999": int((texte == "999").sum())}
    return {str(v): int((serie == v).sum()) for v in (-1, 9, 999, 9999)}


def construire():
    t, d = donnees.charger(), donnees.colonnes().set_index("colonne")
    lignes = []
    for position, colonne in enumerate(t.columns, start=1):
        s, ligne = t[colonne], d.loc[colonne]
        bloc, n, manq = ligne["bloc"], len(t), int(t[colonne].isna().sum())
        mesurantes = [p for p in PUCES if str(ligne[f"puce_{p}"]).lower() in ("vrai", "true", "1")]
        pas_mesurantes = [p for p in PUCES if p not in mesurantes]
        problemes, correction = [], []
        if bloc == "clinique":
            desc, nature, famille, valeurs, codes, fiabilite = CLINIQUES[colonne]
            numerique = pd.api.types.is_numeric_dtype(s)
            utilisation_stats = "oui (quantitative)" if nature.startswith("quantitative") else "fréquences seulement (aucune moyenne)" if famille != "identifiant" else "non (identifiant)"
            graphique = "histogramme, boîte à moustaches" if nature.startswith("quantitative") else "diagramme en barres" if famille != "identifiant" else "aucun"
            ml = "oui" if nature.startswith("quantitative") else "après encodage (catégorie)" if famille != "identifiant" else "non (identifiant)"
            if fiabilite.startswith("correspondance") or fiabilite == "NON DOCUMENTÉE":
                problemes.append(f"signification : {fiabilite}")
                correction.append("faire valider la correspondance avec le dictionnaire officiel par la personne qui connaît les données")
            cnt = _special(s)
            if numerique and colonne not in ("Age", "Blood_Month_sample") and cnt.get("9"):
                problemes.append(f"code 9 = non renseigné pour {cnt['9']} patients ({100 * cnt['9'] / n:.1f} %) : ne pas le traiter comme une quantité")
                correction.append("exclure ou isoler le code 9 dans toute analyse de cette variable ; ne jamais calculer de moyenne sur les codes")
            if not numerique and colonne not in ("Patient_ID", "Chip_Type", "French_Residence_Department", "French_Region"):
                nombre_9 = int((s.astype(str) == "9").sum())
                problemes.append(f"colonne lue en texte (listes de codes du type « 1,3 ») ; code 9 pour {nombre_9} patients ({100 * nombre_9 / n:.1f} %)")
                correction.append("séparer les codes multiples avant toute analyse par modalité")
            if colonne == "Age":
                problemes.append(f"{manq} valeurs vides ({100 * manq / n:.1f} %) ; la valeur 9 ({int((s == 9).sum())} patients) est un âge réel, pas un code")
            if colonne == "Gender":
                problemes.append(f"{manq} valeurs vides ; variable binaire stockée en nombre : pas de moyenne")
        else:
            desc = f"Dosage d'IgE spécifiques, colonne {colonne} (nomenclature de l'allergène ou du composant ; unité et seuil de positivité non précisés dans le dictionnaire fourni)"
            nature, famille, valeurs = "quantitative continue", "allergologique (résultat)", f"nombres de {s.min():g} à {s.max():g}"
            fiabilite, utilisation_stats, graphique, ml = "nom de colonne seul : signification à confirmer dans la documentation de la puce", "oui (quantitative)", "histogramme, boîte à moustaches", "oui (quantitative ; vide = non mesuré)"
            cnt = _special(s)
            codes = "-1 : sens non documenté dans le dictionnaire officiel (ni recodé ni exclu) ; 9 : valeur de dosage réelle possible"
            if cnt["-1"]:
                problemes.append(f"{cnt['-1']} valeurs égales à -1 (sens non documenté)")
                correction.append("faire confirmer le sens de -1 (non interprétable ? invalide ?) avant de les inclure dans un calcul")
            if cnt["9"]:
                problemes.append(f"{cnt['9']} valeurs égales à 9 (valeur réelle ou code ? non documenté)")
            if pas_mesurantes:
                hors = int(t.loc[t["Chip_Type"].isin(pas_mesurantes), colonne].notna().sum())
                if hors:
                    problemes.append(f"INCOHÉRENCE : {hors} valeurs renseignées pour des puces qui ne mesurent pas cette colonne")
            vides_mesurantes = int(t.loc[t["Chip_Type"].isin(mesurantes), colonne].isna().sum()) if mesurantes else 0
            effectif_mesurantes = int(t["Chip_Type"].isin(mesurantes).sum())
            if pas_mesurantes:
                problemes.append(f"vide structurel : non mesurée par {', '.join(pas_mesurantes)} (ce n'est pas de la donnée manquante)")
            if effectif_mesurantes and vides_mesurantes:
                problemes.append(f"{vides_mesurantes} vides parmi les {effectif_mesurantes} patients des puces qui la mesurent ({100 * vides_mesurantes / effectif_mesurantes:.1f} %)")
            correction.append("calculer taux et moyennes sur les patients testés par une puce qui mesure la colonne, jamais sur 4 271")
        if s.nunique(dropna=True) <= 1:
            problemes.append("colonne constante")
        lignes.append({
            "rang": position, "nom": colonne, "description": desc, "bloc_kit": bloc, "famille": famille,
            "type_reel": str(s.dtype), "nature_statistique": nature, "valeurs_possibles": valeurs,
            "valeurs_distinctes": int(s.nunique(dropna=True)),
            "minimum": f"{s.min():g}" if pd.api.types.is_numeric_dtype(s) and s.notna().any() else "",
            "maximum": f"{s.max():g}" if pd.api.types.is_numeric_dtype(s) and s.notna().any() else "",
            "codes_speciaux_documentation": codes,
            "compte_moins_1": cnt.get("-1", ""), "compte_9": cnt.get("9", ""), "compte_999": cnt.get("999", ""), "compte_9999": cnt.get("9999", ""),
            "valeurs_manquantes": manq, "pourcentage_manquantes": round(100 * manq / n, 2),
            "puces_qui_mesurent": ", ".join(mesurantes),
            "utilisation_stats": utilisation_stats, "utilisation_graphiques": graphique, "utilisation_ml": ml,
            "fiabilite_de_la_description": fiabilite,
            "problemes_detectes": " | ".join(problemes), "correction_recommandee": " | ".join(correction),
        })
    tableau = pd.DataFrame(lignes)
    for colonne in ("compte_moins_1", "compte_9", "compte_999", "compte_9999"):
        tableau[colonne] = pd.to_numeric(tableau[colonne], errors="coerce").astype("Int64")
    return tableau


if __name__ == "__main__":
    tableau = construire()
    tableau.to_csv(SORTIE, index=False, sep=";", encoding="utf-8-sig")
    print(f"{len(tableau)} variables écrites dans {SORTIE.relative_to(donnees.RACINE)}")
