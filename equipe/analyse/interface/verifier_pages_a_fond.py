"""Vérification approfondie des 11 pages de l'interface (sans navigateur). Signé : équipe 5.

Chaque page est ouverte, puis utilisée : listes déroulantes, cases, boutons, sur le jeu officiel puis sur des CSV
importés (un petit fichier avec colonne vide et colonne constante, et le fichier officiel relu par l'import).
Tout message d'erreur ou exception est un échec. Ce n'est PAS une vérification visuelle : l'apparence dans un
navigateur reste à regarder à la main.

Lancement (dépendances hors verrouillage) :
  uv run --with streamlit==1.68.0 --with plotly --with scikit-learn python equipe/analyse/interface/verifier_pages_a_fond.py
  ajoutez --rapide pour ne tester qu'un échantillon de variables (environ 1 minute au lieu de 3).
"""
import sys
RAPIDE = "--rapide" in sys.argv
import sys, io, traceback
from pathlib import Path
ROOT = Path.cwd(); sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest
import pandas as pd
APP = str(ROOT / "equipe/analyse/interface/app.py")
problemes, verifs = [], 0

def etat(at):
    return [str(e.value)[:160] for e in at.exception] + [("st.error: " + str(e.value)[:160]) for e in at.error]

def ok(nom, at):
    global verifs
    verifs += 1
    e = etat(at)
    if e: problemes.append((nom, e)); print("PROBLÈME", nom, e)

def ouvrir(page, importe=None):
    at = AppTest.from_file(APP, default_timeout=180)
    at.session_state["navigation"] = page
    if importe is not None:
        at.session_state["active_df"], at.session_state["active_dataset_name"], at.session_state["active_version"] = importe, "essai.csv", 1
    return at.run()


PAGES = ["Accueil","Assistant IA","Jeu de données","Exploration","Questionnaire d’analyse","Qualité des données","Statistiques","Comparaison des puces","Corrélations","Machine Learning","Historique"]
for page in PAGES:
    ok(f"[officiel] {page} (chargement)", ouvrir(page))
at = ouvrir("Exploration"); opts = at.selectbox[0].options
for v in [opts[i] for i in (0, 1, 2, 3, 5, 8, 15, 16, 40, -1)]:
    for p in ["Toutes les puces", "ALEX", "ISAC_V1", "ISAC_V2"]:
        at.selectbox[0].set_value(v); at.selectbox[1].set_value(p).run(); ok(f"[officiel] Exploration {v} / {p}", at)
at = ouvrir("Statistiques"); cols_num = at.selectbox[0].options
echantillon = cols_num[::12] + cols_num[-1:] if RAPIDE else cols_num
for v in echantillon:
    at.selectbox[0].set_value(v).run(); ok(f"[officiel] Statistiques {v}", at)
at = ouvrir("Comparaison des puces")
for v in echantillon:
    at.selectbox[0].set_value(v).run(); ok(f"[officiel] Comparaison {v}", at)
print(f"{len(cols_num)} variables numériques proposées ; {len(echantillon)} testées sur Statistiques et Comparaison")

import equipe.agent as ag

# Questionnaire : chaque objectif, avec variable simple puis variables complémentaires, avec/sans exclusion
at = ouvrir("Questionnaire d’analyse")
objectifs = at.selectbox[0].options
print("objectifs:", objectifs)
cols = at.selectbox[1].options
for obj in objectifs:
    for complementaires in ([], [cols[3], cols[7], cols[12]]):
        for excl in (False, True):
            at = ouvrir("Questionnaire d’analyse")
            at.selectbox[0].set_value(obj); at.selectbox[1].set_value(cols[2])
            if complementaires: at.multiselect[0].set_value(complementaires)
            at.checkbox[0].set_value(excl)
            [b for b in at.button if "exécuter" in b.label][0].click(); at.run()
            ok(f"[officiel] Questionnaire {obj} compl={len(complementaires)} excl={excl}", at)
            if obj == "Corrélations entre variables" and not complementaires:
                print("   (attendu) avertissement:", [w.value for w in at.warning][:1])

# Qualité : blocs + export
at = ouvrir("Qualité des données")
for bloc in ["Tous", "clinique", "dosage"]:
    at.radio[0].set_value(bloc).run(); ok(f"[officiel] Qualité {bloc}", at)
print("download buttons Qualité:", len(at.get("download_button")))

# Corrélations
at = ouvrir("Corrélations")
cand = at.multiselect[0].options
for meth in ["spearman", "pearson", "kendall"]:
    at.selectbox[0].set_value(meth)
    for chosen in (cand[:6], cand[2:4], [cand[2]], cand[:25]):
        at.multiselect[0].set_value(chosen).run(); ok(f"[officiel] Corrélations {meth} n={len(chosen)}", at)

# Machine Learning
at = ouvrir("Machine Learning")
mc = at.multiselect[0].options
for methode in ["PCA", "Clustering KMeans", "Détection d'anomalies"]:
    for excl in (False, True):
        for chosen in (mc[:5], mc[2:4], mc[:12]):
            at = ouvrir("Machine Learning")
            at.multiselect[0].set_value(chosen); at.checkbox[0].set_value(excl); at.selectbox[0].set_value(methode).run()
            [b for b in at.button if "Lancer" in b.label][0].click(); at.run()
            ok(f"[officiel] ML {methode} excl={excl} n={len(chosen)}", at)

# Accueil : accès rapides
for i, cible in enumerate(["Assistant IA", "Questionnaire d’analyse", "Qualité des données", "Corrélations"]):
    at = ouvrir("Accueil"); at.button[i].click().run()
    ok(f"[officiel] Accueil -> {cible}", at)
    if at.session_state["navigation"] != cible: problemes.append((f"Accueil bouton {i}", ["ne change pas de page"])); print("PROBLÈME accès rapide", cible, at.session_state["navigation"])

# Assistant : confirmation, annulation, envoi avec agent factice, effacement
envoyes = []
def faux(q, **kw):
    envoyes.append(q); return {"statut": "reponse", "valeur": "<b>42</b>", "justification": "Test <script>x</script>."}
ag.repondre = faux
at = ouvrir("Assistant IA")
at.button[0].click().run(); ok("[officiel] Assistant : clic suggestion", at)
assert not envoyes, "une suggestion a envoyé la question sans confirmation"
at.button(key="confirmer_annuler").click().run(); ok("[officiel] Assistant : annuler", at)
assert not envoyes
at.button[0].click().run(); at.button(key="confirmer_envoyer").click().run(); ok("[officiel] Assistant : envoyer", at)
html = " ".join(m.value for m in at.markdown)
print("envoyé:", envoyes, "| HTML protégé:", "<script>" not in html and "&lt;b&gt;42" in html)
at.chat_input[0].set_value("Combien de patients ?").run(); ok("[officiel] Assistant : saisie libre", at)
print("envoyés:", envoyes)
[b for b in at.button if "Effacer" in b.label][0].click().run(); ok("[officiel] Assistant : effacer", at)

# Historique : après analyses puis vider
at = ouvrir("Statistiques"); at.run()
at.session_state["navigation"] = "Historique"; at.run(); ok("[officiel] Historique rempli", at)
print("lignes d'historique:", len(at.session_state["analysis_history"]), "| exports:", len(at.get("download_button")))
[b for b in at.button if "Vider" in b.label][0].click().run(); ok("[officiel] Historique vidé", at)

import numpy as np
from equipe.analyse.lecture_csv import lire
from kit import donnees
rng = np.random.default_rng(3)
n = 120
lignes = ["Patient_ID;Chip_Type;Age;Dosage_A;Dosage_B;Vide;Constante;Texte"]
for i in range(n):
    puce = ["ALEX", "ISAC_V1", "ISAC_V2"][i % 3]
    lignes.append(f"P{i};{puce};{int(rng.integers(1, 80))};{rng.gamma(2,1):.2f};{('' if i % 7 == 0 else f'{rng.normal(5,2):.2f}')};;1;{'a' if i%2 else 'b'}".replace(".", ","))
imp, _, _ = lire("\n".join(lignes).encode(), donnees.colonnes())
off_importe, _, _ = lire(donnees.FICHIER.read_bytes(), donnees.colonnes())
print("import mini:", imp.shape, "| officiel réimporté:", off_importe.shape)

for nom, jeu in (("mini", imp), ("officiel-réimporté", off_importe)):
    for page in PAGES:
        ok(f"[{nom}] {page}", ouvrir(page, jeu))

jeu = imp
at = ouvrir("Exploration", jeu)
for v in at.selectbox[0].options:
    for p in at.selectbox[1].options:
        at.selectbox[0].set_value(v); at.selectbox[1].set_value(p).run(); ok(f"[mini] Exploration {v}/{p}", at)
at = ouvrir("Statistiques", jeu)
for v in at.selectbox[0].options: at.selectbox[0].set_value(v).run(); ok(f"[mini] Statistiques {v}", at)
at = ouvrir("Comparaison des puces", jeu)
for v in at.selectbox[0].options: at.selectbox[0].set_value(v).run(); ok(f"[mini] Comparaison {v}", at)
print("colonnes numériques proposées (mini):", at.selectbox[0].options)
at = ouvrir("Corrélations", jeu)
for meth in ["spearman","pearson","kendall"]:
    at.selectbox[0].set_value(meth); at.multiselect[0].set_value(at.multiselect[0].options).run(); ok(f"[mini] Corrélations {meth} toutes", at)
at = ouvrir("Qualité des données", jeu)
for bloc in (at.radio[0].options if at.radio else []): at.radio[0].set_value(bloc).run(); ok(f"[mini] Qualité {bloc}", at)
at = ouvrir("Questionnaire d’analyse", jeu); cols = at.selectbox[1].options
for obj in at.selectbox[0].options:
    for v in cols:
        at = ouvrir("Questionnaire d’analyse", jeu); at.selectbox[0].set_value(obj); at.selectbox[1].set_value(v)
        at.multiselect[0].set_value([c for c in cols if c != v][:2])
        [b for b in at.button if "exécuter" in b.label][0].click(); at.run(); ok(f"[mini] Questionnaire {obj}/{v}", at)
at = ouvrir("Machine Learning", jeu)
for methode in ["PCA","Clustering KMeans","Détection d'anomalies"]:
    at = ouvrir("Machine Learning", jeu); at.selectbox[0].set_value(methode).run()
    [b for b in at.button if "Lancer" in b.label][0].click(); at.run(); ok(f"[mini] ML {methode}", at)


# ---- Classification : les variables cliniques codées ne sont pas des quantités
CODEES = {"Gender", "Blood_Month_sample", "Rural_or_urban_area", "Sensitization", "Skin_Symptoms", "General_cofactors",
          "Treatment_of_rhinitis", "Treatment_of_athsma", "Age_of_onsets", "Treatment_of_atopic_dematitis"}
for page in ("Statistiques", "Comparaison des puces"):
    at = ouvrir(page); verifs += 1
    options = set(at.selectbox[0].options)
    if options & CODEES or "Age" not in options:
        problemes.append((f"{page} : variables codées proposées comme quantités", sorted(options & CODEES))); print("PROBLÈME classification", page)
at = ouvrir("Corrélations"); verifs += 1
if set(at.multiselect[0].options) & CODEES: problemes.append(("Corrélations : variables codées proposées", [])); print("PROBLÈME classification Corrélations")
at = ouvrir("Exploration")
for v, codee in (("Rural_or_urban_area", True), ("Age", False), ("Act_d_1", False)):
    at.selectbox[0].set_value(v).run(); ok(f"[officiel] Exploration {v}", at); verifs += 1
    a_info = any("Variable clinique codée" in str(i.value) for i in at.info)
    if a_info != codee: problemes.append((f"Exploration {v}", [f"message variable codée attendu={codee}, obtenu={a_info}"])); print("PROBLÈME Exploration", v)

# ---- Comparaison descriptive (sans test statistique, conformément à la soutenance) ; Corrélations : détail par paire
at = ouvrir("Comparaison des puces"); at.selectbox[0].set_value("Age").run(); verifs += 1
texte = " ".join(str(m.value) for m in at.markdown)
if "Kruskal-Wallis" in texte: problemes.append(("Comparaison : test statistique inattendu", [])); print("PROBLÈME test statistique présent")
at = ouvrir("Corrélations"); verifs += 1
texte = " ".join(str(m.value) for m in at.markdown)
if "Détail par paire" not in texte: problemes.append(("Corrélations : détail par paire absent", [])); print("PROBLÈME paires absentes")

# ---- Valeurs : le fichier officiel réimporté doit afficher les mêmes chiffres que le jeu officiel
def textes(at): return " ".join(str(m.value) for m in at.markdown)
a_off, a_imp = ouvrir("Accueil"), ouvrir("Accueil", off_importe)
verifs += 1
if not ("4 271" in textes(a_off) and "4 271" in textes(a_imp) and "256" in textes(a_imp)):
    problemes.append(("valeurs Accueil", ["effectifs différents"])); print("PROBLÈME valeurs Accueil")
for v in ("Age", "Act_d_1"):
    s_off, s_imp = ouvrir("Statistiques"), ouvrir("Statistiques", off_importe)
    s_off.selectbox[0].set_value(v).run(); s_imp.selectbox[0].set_value(v).run(); verifs += 1
    m_off, m_imp = [m.value for m in s_off.metric], [m.value for m in s_imp.metric]
    if m_off != m_imp: problemes.append((f"valeurs Statistiques {v}", [f"{m_off} != {m_imp}"])); print("PROBLÈME valeurs", v, m_off, m_imp)

# ---- Assistant bloqué tant qu'un CSV importé est actif, et retour au jeu officiel
envoyes.clear()
at = ouvrir("Assistant IA", imp); verifs += 1
bloque = bool(at.chat_input[0].disabled) and all(b.disabled for b in at.button if b.key and b.key.startswith("suggest_"))
if not bloque: problemes.append(("Assistant bloqué", ["l'envoi reste possible sur un CSV importé"])); print("PROBLÈME assistant non bloqué")
at.button(key="assistant_retour_officiel").click().run(); ok("[import] Assistant : retour au jeu officiel", at); verifs += 1
if at.session_state["active_df"] is not None or at.chat_input[0].disabled: problemes.append(("Retour officiel", ["le jeu officiel n'est pas réactivé"])); print("PROBLÈME retour officiel")
if envoyes: problemes.append(("Assistant", ["une question a été envoyée"]))

print(f"TOTAL : {verifs} vérifications, {len(problemes)} problèmes")
for nom, e in problemes: print(" -", nom, e)
sys.exit(1 if problemes else 0)
