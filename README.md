# Code de reproduction de l'article

Griffon, M., Delestre, N., Guériau, M., Zanni-Merk, C. **Scores de substituabilité et de complémentarité entre items pour l'évaluation des systèmes de recommandation**. Article soumis à la *Revue Ouverte d'Ingénierie des Systèmes d'Information* (ROISI).

Cet article est la version étendue de :

Griffon, M., Delestre, N., Guériau, M., Zanni-Merk, C. (2026). Scores de substituabilité et de complémentarité entre items pour l'évaluation des systèmes de recommandation. *INFormatique des ORganisations et Systèmes d'Information et de Décision (INFORSID 2026)*, Toulouse, France, p. 17-32. [⟨hal-05639630⟩](https://hal.science/hal-05639630)

**Différence avec l'article INFORSID 2026.** Sur le jeu de données BundleRec, les précisions et les rappels de l'IC et de nos scores (tableau 5.9 de la version étendue) diffèrent de ceux publiés dans l'article INFORSID 2026, car la préparation des données a changé entre les deux versions :

* dans l'article INFORSID 2026, les scores sont calculés sur les sessions telles qu'elles sont fournies dans le jeu de données ;
* dans la version étendue, les items sans titre sont d'abord retirés des sessions, puis les sessions qui comptent alors moins de deux items sont retirées.

Ce changement vient de l'analyse qualitative des paires prédites, ajoutée dans la version étendue : pour interpréter une relation de substituabilité ou de complémentarité entre deux items, il faut connaître leur titre. Les items sans titre sont donc écartés avant le calcul des scores, afin que toutes les paires prédites puissent être examinées et que la précision et le rappel portent sur les mêmes données que cette analyse. Ce retrait écarte 1 444 items dans l'électronique, 1 952 dans l'habillement et 1 305 dans l'alimentation, et le nombre de sessions passe de 1 145 à 968, de 1 181 à 980 et de 1 161 à 1 000 (détail dans `results/BundleRec/statistiques_jeux_de_donnees.csv`).

Le tableau suivant compare les résultats des deux versions :

| Domaine | Méthode | Paires prédites (INFORSID 2026) | Précision (INFORSID 2026) | Paires prédites (version étendue) | Précision (version étendue) |
|---|---|---|---|---|---|
| Électronique | IC | 18 777 | 49,99 % | 12 686 | 73,99 % |
| Électronique | Nos scores | 18 783 | 49,98 % | 12 709 | 73,86 % |
| Habillement | IC | 19 697 | 43,43 % | 11 689 | 73,18 % |
| Habillement | Nos scores | 19 699 | 43,42 % | 11 690 | 73,17 % |
| Alimentation | IC | 18 029 | 52,48 % | 12 644 | 74,83 % |
| Alimentation | Nos scores | 18 033 | 52,47 % | 12 667 | 74,70 % |

La vérité terrain est la même dans les deux versions (9 387 paires dans l'électronique, 8 554 dans l'habillement et 9 462 dans l'alimentation), et les deux approches la retrouvent entièrement : le rappel reste de 100 %. Seul le nombre de paires prédites diminue, car les paires qui comprennent un item sans titre ne sont plus prédites. Aucune de ces paires n'appartient à la vérité terrain, puisqu'aucune offre groupée annotée ne contient d'item sans titre : le nombre de paires correctement prédites est donc inchangé et la précision augmente.

Le code de ce dépôt reproduit les résultats de la version étendue, et non ceux de l'article INFORSID 2026.

---

# Présentation

Ce dépôt contient le code permettant de reproduire les expérimentations de l'article.

L'article propose deux scores qui quantifient les relations de **substituabilité** et de **complémentarité** entre items à partir de sessions d'utilisateurs. Ces scores reposent sur les co-occurrences d'items et sur la notion de contexte d'un item dans une session. Ils sont comparés à deux scores de la littérature :

* le score de substituabilité de Akkoyunlu et al. (2017), « Investigating substitutability of food items in consumption data », HealthRecSys'17 ;
* l'IC (*Item Co-occurrence*) de Sun et al. (2017), « Exploiting both Vertical and Horizontal Dimensions of Feature Hierarchy for Effective Recommendation », AAAI 2017.

Le dépôt fournit :

1. l'implémentation de nos scores de substituabilité et de complémentarité ;
2. notre implémentation du score de Akkoyunlu et al. et de l'IC de Sun et al. ;
3. les scripts des expérimentations menées sur les jeux de données INCA2 et BundleRec ;
4. les résultats obtenus, dont l'ensemble des paires d'items et de leurs scores.

---

# Structure du dépôt

```
item-relation-scores/
│
├── pyproject.toml
├── uv.lock
├── README.md
│
├── data/
│   ├── INCA2/            # tables INCA2 (à télécharger)
│   ├── BundleRec/        # tables BundleRec (à télécharger)
│   └── README.md         # instructions de téléchargement
│
├── src/
│   └── scores/
│       ├── substitution_complementarity_scores.py   # nos scores
│       ├── akkoyunlu.py                              # score de Akkoyunlu et al. (2017)
│       └── ic.py                                     # IC de Sun et al. (2017)
│
├── scripts/
│   ├── run_inca2_experiment.py
│   └── run_bundlerec_experiment.py
│
└── results/
    ├── INCA2/
    └── BundleRec/
```

---

# Installation de l'environnement

Le projet utilise **uv** pour gérer l'environnement Python.

## Installer uv

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Créer l'environnement virtuel

```
uv venv
```

## Installer les dépendances

```
uv sync
```

---

# Installation des jeux de données

Les jeux de données INCA2 et BundleRec ne sont pas inclus dans le dépôt : ils doivent être téléchargés depuis leur source d'origine et placés dans le dossier `data/`. Les sources, les fichiers utilisés et les instructions de téléchargement sont donnés dans :

```
data/README.md
```

L'arborescence attendue est :

```
data/
├── INCA2/
│   ├── Table_conso.csv
│   ├── Nomenclature_3.csv
│   └── Table_indiv.csv
│
└── BundleRec/
    ├── electronic/
    │   ├── session_item.csv
    │   ├── bundle_item.csv
    │   ├── session_bundle.csv
    │   └── item_titles.csv
    ├── clothing/
    │   └── ...                  # les quatre mêmes fichiers
    └── food/
        ├── ...                  # les quatre mêmes fichiers
        └── bundle_intent.csv
```

---

# Reproduire les expérimentations

Les commandes sont à lancer depuis la racine du dépôt. Les résultats sont identiques d'une exécution à l'autre : le seul tirage aléatoire, celui du bootstrap de l'expérimentation BundleRec, utilise une graine fixée.

---

## Expérimentation sur le jeu de données INCA2

```
uv run python scripts/run_inca2_experiment.py
```

Ce script :

* construit les sessions à partir des tables INCA2 : une session est l'ensemble des sous-groupes d'aliments consommés par un adulte lors d'un repas (le groupe est retenu pour les aliments sans sous-groupe, et les aliments non codifiés sont exclus) ;
* forme trois jeux de données selon le type de repas : petit-déjeuner et déjeuner, petit-déjeuner, déjeuner ;
* calcule sur chacun notre score de substituabilité, le score de Akkoyunlu et al. et l'IC de Sun et al. ;
* valide notre implémentation du score de Akkoyunlu et al. en confrontant ses résultats au tableau 2 de leur article ;
* classe les trois principaux substituts des aliments discutés dans l'article.

Les résultats sont enregistrés dans `results/INCA2/` :

| Fichier | Contenu | Dans l'article |
|---|---|---|
| `statistiques_jeux_de_donnees.csv` | Nombre d'items, nombre de sessions et taille moyenne des sessions des trois jeux de données | Tableau 5.3 |
| `statistiques_graphes_de_sessions.csv` | Nombre de sommets, d'arêtes et de cliques substituables des graphes de sessions | Tableau 5.4 |
| `validation_akkoyunlu_synthese.csv` | Synthèse de la comparaison entre les scores publiés par Akkoyunlu et al. et ceux de notre implémentation | Section 5.1.2 |
| `validation_akkoyunlu_paires.csv` | Détail de cette comparaison pour chaque paire (aliment, substitut) publiée | Section 5.1.2 |
| `top3_substituts_petit_dejeuner_dejeuner.csv` | Trois principaux substituts selon le score de Akkoyunlu et al., l'IC et notre score, sur les sessions de petit-déjeuner et de déjeuner | Tableau 5.5 |
| `top3_substituts_notre_score_par_type_de_repas.csv` | Trois principaux substituts selon notre score, sur les sessions de petit-déjeuner et sur les sessions de déjeuner | Tableau 5.6 |

L'ensemble des paires d'items trouvées par chaque score est enregistré dans un sous-dossier par jeu de données (`petit_dejeuner_dejeuner/`, `petit_dejeuner/`, `dejeuner/`) :

| Fichier | Contenu |
|---|---|
| `paires_substituabilite_notre_score.csv` | Paires de score de substituabilité non nul selon notre score |
| `paires_substituabilite_akkoyunlu.csv` | Paires de score de substituabilité non nul selon le score de Akkoyunlu et al. |
| `paires_substituabilite_IC.csv` | Paires d'IC inférieure à 1, triées par IC croissante (plus l'IC est faible, plus la relation est forte) |
| `paires_complementarite_notre_score.csv` | Paires de score de complémentarité non nul selon notre score |
| `paires_complementarite_IC.csv` | Paires d'IC supérieure à 1 |

Dans ces fichiers, les paires sont non ordonnées : les deux items d'une paire sont rangés par ordre alphabétique.

Précisions sur les classements :

* un item porte le libellé INCA2 de son sous-groupe d'aliments, ou de son groupe lorsqu'il n'a pas de sous-groupe ;
* les substituts ex æquo sont départagés par l'ordre alphabétique de leur libellé ;
* les paires qui ne co-apparaissent dans aucune session n'ont pas d'IC et sont absentes des classements de l'IC ;
* dans le tableau publié par Akkoyunlu et al., la ligne « Cocoa » du déjeuner contient les substituts de la chicorée : elle est comparée aux substituts que nous obtenons pour la chicorée.

---

## Expérimentation sur le jeu de données BundleRec

```
uv run python scripts/run_bundlerec_experiment.py
```

Ce script traite les trois domaines du jeu de données (électronique, habillement, alimentation). Pour chacun, il :

* prépare les données : les items sans titre sont retirés des sessions, puis les sessions qui comptent alors moins de deux items sont retirées, ainsi que leurs offres groupées ;
* construit la vérité terrain : deux items placés dans une même offre groupée annotée forment une paire de la vérité terrain ;
* calcule nos scores de substituabilité et de complémentarité et l'IC de Sun et al. sur les sessions ;
* compare les paires prédites à la vérité terrain (précision et rappel) ;
* teste l'équivalence des précisions de l'IC et de nos scores par un bootstrap apparié ;
* classe les faux positifs de chaque approche.

Il affiche aussi, à titre d'exemple, une session du domaine de l'alimentation avec les offres groupées qui y ont été annotées et leur intention.

Une paire est prédite par nos scores lorsque son score de substituabilité ou son score de complémentarité est non nul. Elle est prédite par l'IC lorsque ses deux items co-apparaissent dans au moins une session et que son IC est différente de 1 : complémentarité si l'IC est supérieure à 1, substituabilité si elle est inférieure à 1. Une paire prédite pour les deux relations n'est comptée qu'une fois.

Les résultats sont enregistrés dans `results/BundleRec/` :

| Fichier | Contenu | Dans l'article |
|---|---|---|
| `statistiques_jeux_de_donnees.csv` | Effet de la préparation des données, nombre d'items, de sessions et d'offres groupées, tailles moyennes des sessions et des offres groupées, nombre de paires de la vérité terrain | Tableau 5.8 |
| `precision_rappel.csv` | Nombre de paires prédites, précision et rappel de l'IC et de nos scores | Tableau 5.9 |
| `details_paires_predites.csv` | Nombre de sessions des deux items les plus fréquents, plus petite IC observée, répartition des paires de substituabilité et nombre de faux positifs de chaque approche | Section 5.2.3 |
| `equivalence_precisions.csv` | Écart entre la précision de l'IC et celle de nos scores, intervalle de confiance à 95 % de cet écart et conclusion du test d'équivalence | Section 5.2.3 |

Les paires d'items de chaque domaine sont enregistrées dans un sous-dossier par domaine (`electronique/`, `habillement/`, `alimentation/`) :

| Fichier | Contenu | Dans l'article |
|---|---|---|
| `exemple_session.csv` (dossier `alimentation/` uniquement) | Items de la session 3 du domaine de l'alimentation, avec les offres groupées annotées dans cette session et leur intention | Figure 4 |
| `faux_positifs_substituabilite_notre_score.csv` | Paires de substituabilité selon notre score absentes de la vérité terrain, triées par score décroissant | Tableau 5.10 (trois premières lignes) |
| `faux_positifs_substituabilite_IC.csv` | Paires d'IC inférieure à 1 absentes de la vérité terrain, triées par IC croissante | Section 5.2.3 |
| `top3_complements_faux_positifs.csv` | Trois principaux compléments absents de la vérité terrain de deux items, selon notre score de complémentarité et selon l'IC | Tableau 5.11 |
| `paires_substituabilite_notre_score.csv` | Paires de score de substituabilité non nul selon notre score | |
| `paires_complementarite_notre_score.csv` | Paires de score de complémentarité non nul selon notre score | |
| `paires_substituabilite_IC.csv` | Paires d'IC inférieure à 1, triées par IC croissante | |
| `paires_complementarite_IC.csv` | Paires d'IC supérieure à 1 | |

Dans les quatre fichiers `paires_*.csv`, la colonne `dans_verite_terrain` indique si la paire appartient à la vérité terrain. Les items sont désignés par leur identifiant BundleRec et par leur titre, et les paires sont non ordonnées : l'item de plus petit identifiant est placé en premier.

Précisions sur le protocole :

* **Faux positifs de substituabilité.** Les paires de même score sont départagées par le nombre de sessions de l'item le moins fréquent de la paire (décroissant), puis par les identifiants des items.
* **Compléments faux positifs.** Les deux items retenus dans chaque domaine sont ceux qui apparaissent dans le plus grand nombre de sessions parmi les items ayant au moins trois compléments faux positifs pour les deux approches (les ex æquo sont départagés par leur identifiant). Les compléments de même score sont départagés par leur nombre de co-occurrences avec l'item (décroissant), puis par leur identifiant.
* **Équivalence des précisions.** Les paires prédites par au moins une des deux approches sont rééchantillonnées avec remise (10 000 tirages, graine fixée). Les deux précisions sont déclarées équivalentes lorsque l'intervalle de confiance à 95 % de leur écart est entièrement compris dans la marge d'équivalence, fixée à 1 point.

---

# Configuration matérielle

Les expérimentations ont été exécutées sur :

* **Système d'exploitation :** Ubuntu 22.04
* **Processeur :** Intel Core i9-12900K
* **Mémoire vive :** 64 Go
* **Python :** 3.10.12

---

# Citation

Si vous utilisez ce code, merci de citer :

```bibtex
@inproceedings{griffon2026scores,
  author    = {Griffon, Marie and Delestre, Nicolas and Gu{\'e}riau, Maxime and Zanni-Merk, Cecilia},
  title     = {Scores de substituabilit{\'e} et de compl{\'e}mentarit{\'e} entre items pour l'{\'e}valuation des syst{\`e}mes de recommandation},
  booktitle = {INFormatique des ORganisations et Syst{\`e}mes d'Information et de D{\'e}cision (INFORSID 2026)},
  address   = {Toulouse, France},
  year      = {2026},
  pages     = {17--32},
  note      = {hal-05639630}
}
```

Merci de citer également les sources des jeux de données. Pour INCA2 :

```bibtex
@techreport{afssa2009inca2,
  author      = {{AFSSA}},
  title       = {{\'E}tude Individuelle Nationale des Consommations Alimentaires 2 (INCA 2) (2006-2007)},
  institution = {Agence fran{\c c}aise de s{\'e}curit{\'e} sanitaire des aliments},
  year        = {2009}
}
```

Pour BundleRec :

```bibtex
@inproceedings{sun2022revisiting,
  title={Revisiting Bundle Recommendation: Datasets, Tasks, Challenges and Opportunities for Intent-Aware Product Bundling},
  author={Sun, Zhu and Yang, Jie and Feng, Kaidong and Fang, Hui and Qu, Xinghua and Ong, Yew Soon},
  booktitle={Proceedings of the 45th International ACM SIGIR Conference on Research and Development in Information Retrieval},
  year={2022}
}

@article{sun2024revisiting,
  title={Revisiting Bundle Recommendation for Intent-aware Product Bundling},
  author={Sun, Zhu and Feng, Kaidong and Yang, Jie and Fang, Hui and Qu, Xinghua and Ong, Yew-Soon and Liu, Wenyuan},
  journal={ACM Transactions on Recommender Systems},
  year={2024},
  publisher={ACM New York, NY}
}
```

---

# Licence

Ce projet est distribué sous licence MIT.
