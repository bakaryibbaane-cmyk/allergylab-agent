> **Mise à jour de reprise du 16 décembre 2026 :** les constats historiques ci-dessous décrivent l'état lors du premier audit. Pour l'état corrigé, lire impérativement la section « Reprise finale — conformité à la soutenance AllergyLab » en fin de document. La comparaison est désormais descriptive sans test statistique, les codes `-1` et `9` sont conservés sans recodage, et l'assistant reçoit le DataFrame actif.

# Audit d'AllergyLab Agent (reprise, jour 21)

Équipe 5. Ce rapport dit ce qui a été réellement fait, avec un statut par point. **Aucun navigateur n'était disponible**
(téléchargement impossible dans l'environnement d'audit) : tout ce qui est visuel est « non testé ».

Statuts : VALIDÉ · CORRIGÉ ET TESTÉ · ANOMALIE CONFIRMÉE · À CORRIGER · À CONFIRMER · NON TESTÉ.

## 1. Anomalies confirmées et corrigées

| # | Anomalie | Gravité | Fichiers | Statut |
|---|---|---|---|---|
| 1 | L'import d'un CSV ne reconnaissait que 6 colonnes numériques sur 247 (dosages à virgule décimale lus comme du texte) : sur le fichier officiel relu par la page « Jeu de données », presque toutes les analyses étaient vides | haute | `equipe/analyse/lecture_csv.py` (nouveau), `app.py` | CORRIGÉ ET TESTÉ (`test_lecture_csv.py`, 21 tests ; même forme, mêmes colonnes numériques et mêmes valeurs que le chargeur du kit) |
| 2 | Piège découvert pendant la correction : dans le bloc clinique, « 1,3 » est une liste de codes, pas une décimale (`Treatment_of_rhinitis`) | haute | `lecture_csv.py` | CORRIGÉ ET TESTÉ (règle du kit par bloc ; cas ambigus gardés en texte avec avertissement) |
| 3 | Dix variables cliniques codées (Gender, Rural_or_urban_area, Sensitization, Skin_Symptoms, Blood_Month_sample, General_cofactors, Age_of_onsets, trois Treatment_*) étaient proposées comme quantités : moyenne de `Rural_or_urban_area` = 6,5 alors que 9 = « non renseigné » pour 70 % des patients | haute | `phase2.py` (`quantitative_columns`), `app.py` | CORRIGÉ ET TESTÉ (242 variables quantitatives proposées au lieu de 252 ; fréquences par modalité dans Exploration) |
| 4 | Machine learning : les vides étaient remplacés par la médiane. Sur 4 allergènes mesurés par des puces différentes, 1 920 patients sur 4 271 (45 %) avaient des valeurs inventées | haute | `ml_exploratoire.py` | CORRIGÉ ET TESTÉ (lignes complètes seulement, nombre de lignes écartées affiché ; `test_ml_exploratoire.py`) |
| 5 | La page Comparaison annonçait « description ≠ significativité » mais n'offrait aucun test | moyenne | `tests_stat.py` (nouveau), `app.py` | CORRIGÉ ET TESTÉ (Kruskal-Wallis, effectifs par puce ; 54 comparaisons avec scipy dans un environnement jetable, références en dur dans les tests) |
| 6 | Corrélations : ni effectif par paire, ni p-value, ni correction des tests multiples | moyenne | `phase2.py` (`correlation_pairs`), `app.py` | CORRIGÉ ET TESTÉ (coefficient, n, p, p ajustée Benjamini-Hochberg ; Kendall sans p) |
| 7 | Questionnaire : une PCA avec une seule variable affichait une erreur rouge | basse | `app.py` | CORRIGÉ ET TESTÉ |
| 8 | Assistant : avec un CSV importé actif, il répondait sur le jeu officiel (simple avertissement) | haute | `app.py` | CORRIGÉ ET TESTÉ pour le blocage (envoi désactivé, bouton de retour au jeu officiel) ; faire interroger le fichier importé par l'agent : À CORRIGER |
| 9 | 8 échecs de tests variables sous Linux : le faux modèle remplaçait `time.sleep` pour toute la machine et comptait les attentes internes de `git` comme des tentatives | moyenne | `kit/tests/conftest.py` | CORRIGÉ ET TESTÉ (3 passages identiques) ; modification dans `kit/` à signaler à l'animateur |
| 10 | Test « aucune adresse e-mail » produisant un faux positif dans le PDF de présentation (octets binaires interprétés comme du texte) | basse | kit/tests/test_environnement.py | CORRIGÉ ET TESTÉ (les PDF sont exclus de ce contrôle textuel ; le PDF est conservé) |
| 11 | `uv run pytest -q` ne lançait que les 184 tests du kit, pas ceux de l'équipe | basse | `pyproject.toml` | CORRIGÉ ET TESTÉ (`testpaths` inclut `equipe`) |

## 2. Résultats mesurés

- Tests : `uv run --with scikit-learn pytest -q` → **398 réussis, 1 ignoré** (pas de dépôt git dans l'archive), deux passages identiques. Sans scikit-learn : 391 réussis, 2 ignorés. Les « 184 » annoncés auparavant étaient 184 tests **collectés** dans le kit (183 réussis + 1 ignoré), pas 184 réussis sur l'ensemble.
- Pages : `verifier_pages_a_fond.py` utilise réellement chaque page (listes, cases, boutons) sur le jeu officiel, un petit CSV (colonne vide, colonne constante) et le fichier officiel relu par l'import : **731 vérifications, 0 problème** (242 variables testées sur Statistiques et Comparaison). `verifier_interface.py` : 16 contrôles OK.
- Données : 4 271 patients × 256 variables retrouvés (séparateur `;`), fichier officiel non modifié (comparaison octet à octet), 0 doublon de ligne, 0 identifiant dupliqué, 0 espace superflu dans les noms de colonnes.

## 3. Les 256 variables

Fichier : `equipe/analyse/dictionnaire_variables.csv` (nom, description, type réel, nature statistique, valeurs possibles, codes spéciaux, manquants, pourcentage, puces qui mesurent, utilisation en statistiques / graphiques / ML, problèmes, correction). Les compteurs sont recalculés indépendamment dans `test_dictionnaire_variables.py`.

- VALIDÉ : nom, type, manquants, distincts, minimum, maximum, -1 / 9 / 999 / 9999 pour les 256 colonnes ; 0 valeur renseignée pour une puce qui ne mesure pas la colonne.
- 15 variables cliniques : description tirée du dictionnaire officiel quand la correspondance est évidente (sexe, habitat, mois, département, région). Pour 8 d'entre elles, la correspondance se fait par le nom : « à confirmer ». `Sensitization` n'est **pas documentée** dans le dictionnaire fourni.
- 241 dosages : la signification repose sur le nom de colonne seul ; l'unité et le seuil de positivité ne sont pas documentés : À CONFIRMER. 38 colonnes contiennent -1 (sens non documenté, non recodé) et 9 colonnes contiennent 9 (valeur de dosage possible).
- Le code 9 = « non renseigné » est documenté pour les variables cliniques codées ; il ne vaut pas pour `Age` (157 enfants de 9 ans) ni pour `Blood_Month_sample` (septembre).

## 4. Interface et CSS

- Pages : fonctionnelles d'après les contrôles automatiques (voir 2). **Rendu visuel : NON TESTÉ.**
- Contrastes : 15 couples texte/fond calculés selon WCAG, tous ≥ 4,5:1 (calcul, pas observation).
- CSS (analyse statique) : 59 règles, 13 `!important`, aucun sélecteur dupliqué, une seule règle `@media` (bulles du chat sous 760 px). Les sélecteurs ciblent des éléments internes de Streamlit : À CONFIRMER avec une autre version que la 1.68.0 (testée), d'où la version figée dans les commandes du README.
- Responsive (ordinateur, tablette, smartphone) : NON TESTÉ. Streamlit empile ses colonnes sur petit écran ; rien n'a été observé.
- Polices chargées depuis Google Fonts (repli sur les polices système hors connexion) : à connaître pour une démonstration sans réseau.
- Pas de captures d'écran avant/après : aucun navigateur.

## 5. Statistiques, corrélations, machine learning

- Dénominateurs : les pages utilisent les patients ayant une valeur ; pour les dosages, un vide peut signifier « non mesuré par cette puce » (vide structurel). À CONFIRMER : le taux de sensibilisation par allergène (dénominateur = patients des puces qui mesurent l'allergène) n'a pas été recalculé dans cet audit.
- Comparaisons : seule la comparaison des puces existe (Kruskal-Wallis ajouté). Pas de comparaison hommes/femmes, groupes d'âge ou zones dans l'application : NON TESTÉ (inexistant). Pas de test post-hoc ni de vérification des conditions au-delà des effectifs.
- Corrélations : Pearson sur des dosages très asymétriques à interpréter avec prudence ; les valeurs -1 restent incluses : À CONFIRMER.
- Machine learning : PCA, KMeans, IsolationForest, tous **non supervisés** : pas de cible, pas de découpage train/test, pas de fuite possible, pas de métriques de classification ou de régression. Les graines sont fixées (reproductible, testé). Résultats non diagnostiques.
- Allergènes communs entre puces, unités, seuils : NON TESTÉ (documentation de référence absente du dépôt).

## 6. Agent IA et sécurité

- Agent avec le vrai modèle : NON TESTÉ (aucune clé d'API dans l'environnement). Les 10 cas demandés ne sont pas exécutés ici.
- Exécution de code : l'agent smolagents exécute du code Python sur la machine locale, ce n'est pas un bac à sable. Cet audit ne l'a pas re-testé : NON TESTÉ.
- Clé d'API : aucune clé réelle dans le code ni dans l'archive (recherche de `sk-ant-` suivi de 20 caractères : aucune correspondance) ; message d'erreur de l'assistant affiche l'exception brute : À CONFIRMER (risque faible en local).
- Import CSV : taille, séparateur et lignes mal formées gérés ; cellules de texte commençant par `=`, `+`, `-`, `@` non neutralisées à l'export : À CORRIGER si les exports CSV sont ouverts dans un tableur.

## 7. Ce qui reste à faire (décisions ou moyens manquants)

1. Ouvrir l'application dans un navigateur (ordinateur, tablette, téléphone) : c'est la seule vérification du CSS réellement possible.
2. Clé d'API : lancer les 10 cas d'agent et les lots du kit.
3. Faire interroger le fichier importé par l'agent (les outils lisent le fichier officiel et son dictionnaire).
4. Faire valider les points « à confirmer » du dictionnaire (sens de -1, unités, `Sensitization`, correspondances par le nom) par la personne qui connaît les données.


## 8. Reprise indépendante — corrections complémentaires

Cette reprise a été effectuée après l'audit ci-dessus, à partir de l'archive fournie.
Elle ne remplace pas les validations qui nécessitent un navigateur, une clé API ou
une validation scientifique du dictionnaire.

### Correction appliquée : neutralisation des formules CSV
- Nouveau module `equipe/analyse/export_csv.py`.
- Les exports texte neutralisent désormais les cellules commençant par `=`, `+`,
  `-` ou `@`, y compris après espaces/tabulations/retours à la ligne.
- Les colonnes numériques restent numériques : les nombres négatifs ne sont pas
  transformés en texte.
- Les trois exports de l'interface (qualité, corrélations, historique) utilisent
  ce sérialiseur.
- Tests ajoutés dans `equipe/tests/test_export_csv.py`.

### Clarification de l'interprétation des corrélations
- La page Corrélations rappelle explicitement que les valeurs `-1` restent
  incluses faute de définition documentée et que leur sens doit être vérifié
  avant interprétation. Aucun recodage arbitraire n'a été introduit.

### Vérifications exécutées pendant cette reprise
- `py_compile` sur le nouveau module et l'interface : réussi.
- Tests ciblés `test_export_csv.py`, `test_phase2.py`, `test_tests_stat.py`,
  `test_lecture_csv.py` : **34 réussis**.
- Suite complète : non exécutée, car le chargement de `kit/tests/conftest.py`
  échoue dans l'environnement de reprise (`ModuleNotFoundError: httpx2`).
  Ce résultat ne permet ni de valider ni d'invalider les résultats précédemment
  annoncés par l'équipe.

### Points toujours ouverts — ne pas les présenter comme corrigés
1. L'agent IA ne sait toujours pas interroger le CSV importé : l'interface bloque
   son utilisation quand un import est actif, afin d'éviter une réponse sur le
   mauvais dataset. Une refonte des outils de l'agent est nécessaire pour passer
   explicitement le dataset actif et son dictionnaire à chaque outil.
2. Le dénominateur du taux de sensibilisation par allergène n'est pas implémenté
   dans une analyse dédiée. Ne pas déduire une positivité d'une cellule vide.
3. La signification de `-1`, les unités, seuils et plusieurs descriptions cliniques
   restent à confirmer par le propriétaire des données.
4. Les tests post-hoc et les hypothèses du test de Kruskal-Wallis ne sont pas
   traités dans l'interface.
5. Le rendu visuel et le responsive n'ont pas été observés dans un navigateur.
6. L'agent réel avec clé API n'a pas été testé. `smolagents` exécute du code Python
   localement : il ne faut pas le considérer comme un bac à sable.


## 7. Reprise complémentaire — agent sur le jeu actif

| Point | État après reprise |
|---|---|
| Passage du DataFrame importé à `equipe.agent.repondre` | CORRIGÉ DANS LE CODE |
| Lecture du même DataFrame par les outils historiques `kit.donnees.charger()` | CORRIGÉ DANS LE CODE via un contexte temporaire `ContextVar` |
| Dictionnaire limité aux colonnes connues réellement présentes | CORRIGÉ DANS LE CODE ; aucune sémantique n'est inventée pour les colonnes inconnues |
| Mesure par puce pour le jeu importé | Dérivée des valeurs effectivement présentes par `Chip_Type` |
| Restauration du jeu officiel après l'appel | Vérifiée par test direct du contexte |
| Appel réel du modèle avec clé API | NON TESTÉ dans cet environnement |
| Exécution des outils par le moteur CodeAgent en conservant le contexte | À CONFIRMER en test d'intégration avec smolagents installé |

La page Assistant IA transmet maintenant le DataFrame actif au lieu de bloquer les questions sur un import. Les outils ne voient que les colonnes reconnues par `kit/colonnes.csv` ; une colonne inconnue ne reçoit pas de décodage ni de signification inventée.

**Limite importante :** cette correction suppose que l'exécution locale des outils par CodeAgent conserve le contexte d'exécution. Le test d'intégration réel avec smolagents et un modèle configuré reste indispensable avant de déclarer la fonctionnalité validée.


## Reprise finale — conformité à la soutenance AllergyLab (PDF 11 pages)

- L'assistant reçoit maintenant explicitement le DataFrame actif (`repondre(q, tableau_actif=df)`), qu'il s'agisse du jeu officiel ou d'un CSV importé. Le contexte temporaire est restauré après l'appel et ne remplace jamais le CSV du dépôt.
- La règle de la diapositive 3 prévaut : les cellules vides restent des absences de mesure ; les codes `-1` et `9` sont comptés et signalés, sans recodage ni exclusion automatique. Le décodeur ne donne pas de sens non confirmé à ces codes.
- Les dénominateurs des proportions reposent sur les cellules effectivement renseignées dans le périmètre des puces qui mesurent la colonne. Les codes ambigus restent visibles dans les effectifs et les avertissements.
- La page « Comparaison des puces » est descriptive (tableau et boîtes à moustaches), sans test statistique, conformément à la diapositive 9.
- Les métadonnées ML affichent les codes `-1` et `9` présents et indiquent si l'option d'exclusion a été activée pour l'analyse. Le fichier source n'est jamais modifié.
- Limites : le CodeAgent exécute du code local et n'est pas isolé ; la validation visuelle navigateur/mobile et un essai API réel restent à réaliser dans l'environnement de l'équipe.


## Mise à jour du 23 décembre 2026

- Suite complète exécutée dans l'environnement du projet : **398 tests réussis, 1 ignoré**.
- Le contrôle des adresses électroniques exclut désormais les fichiers PDF afin d'éviter les faux positifs liés aux octets binaires.
- La comparaison des puces reste descriptive, sans test de significativité, conformément à la version finale de la méthodologie.
