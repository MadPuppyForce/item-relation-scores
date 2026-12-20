## Installation des jeux de données

Les deux jeux de données utilisés dans l'article, INCA2 et BundleRec, ne sont pas inclus dans ce dépôt. Ils doivent être téléchargés depuis leur source d'origine et placés dans le dossier `data/`.

Ce fichier indique, pour chacun, sa source d'origine, les fichiers utilisés et la procédure de téléchargement.

---

## INCA2

L'étude INCA2 (Étude Individuelle Nationale des Consommations Alimentaires 2, 2006-2007) a été menée par l'Afssa, devenue l'Anses. Ses données sont diffusées en libre accès sous Licence Ouverte sur la plateforme data.gouv.fr :

https://www.data.gouv.fr/datasets/donnees-de-consommations-et-habitudes-alimentaires-de-letude-inca-2-3

### Fichiers nécessaires

Trois des neuf tables de l'étude sont utilisées :

| Table sur data.gouv.fr | Fichier | Variables utilisées |
|---|---|---|
| Table des consommations | `Table_conso.csv` | `nomen`, `nojour`, `tyrep`, `codal`, `sougr` |
| Nomenclature INCA2 | `Nomenclature_3.csv` | `codgr`, `libgr`, `sougr`, `libsougr`, `codal`, `libal` |
| Table de description des individus | `Table_indiv.csv` | `nomen`, `ech` |

La signification des variables est donnée dans la notice d'utilisation fournie avec les données (`notice_utilisation_inca2_2.pdf`).

### Procédure de téléchargement

1. Ouvrir la page du jeu de données sur data.gouv.fr (lien ci-dessus).
2. Télécharger les trois fichiers `Table_conso.csv`, `Nomenclature_3.csv` et `Table_indiv.csv`.
3. Les placer dans `data/INCA2/` sans les renommer.

### Arborescence attendue

```
data/
└── INCA2/
    ├── Table_conso.csv
    ├── Nomenclature_3.csv
    └── Table_indiv.csv
```

Important :

* Créer le dossier `data/INCA2/` à la main avant d'y placer les fichiers (il n'est pas inclus dans le dépôt).
* Ne pas renommer les fichiers.
* Les fichiers sont diffusés avec le séparateur `;` et l'encodage Windows-1252. Ils peuvent être utilisés tels quels : le script lit aussi bien les fichiers d'origine qu'une copie convertie en UTF-8.

### Citation

AFSSA (2009). *Étude Individuelle Nationale des Consommations Alimentaires 2 (INCA 2) (2006-2007)*. Rapport. Agence française de sécurité sanitaire des aliments.

---

## BundleRec

Le jeu de données BundleRec (Sun et al., 2022, 2024) contient des sessions d'utilisateurs issues des jeux de données Amazon, dans lesquelles des annotateurs ont identifié des offres groupées (*bundles*), c'est-à-dire des groupes d'items répondant à une même intention. Il est diffusé dans le dépôt officiel :

https://github.com/BundleRec/bundle_recommendation

Ses fichiers ne sont pas inclus dans ce dépôt : ils doivent être téléchargés depuis le dépôt officiel.

### Fichiers nécessaires

Le jeu de données couvre trois domaines, chacun dans son propre dossier du dépôt officiel (`dataset/<domaine>/`) : `electronic`, `clothing` et `food`. Quatre fichiers sont utilisés pour chaque domaine, et un cinquième, `bundle_intent.csv`, pour le domaine `food` uniquement :

| Fichier | Contenu | Colonnes utilisées |
|---|---|---|
| `session_item.csv` | Items de chaque session | `session ID`, `item ID` |
| `bundle_item.csv` | Items de chaque offre groupée | `bundle ID`, `item ID` |
| `session_bundle.csv` | Offres groupées annotées dans chaque session | `session ID`, `bundle ID` |
| `item_titles.csv` | Titre des items | `item ID`, `titles` |
| `bundle_intent.csv` (domaine `food` uniquement) | Intention de chaque offre groupée, utilisée pour l'exemple de session | `bundle ID`, `intent` |

### Procédure de téléchargement

1. Ouvrir le dépôt officiel (lien ci-dessus) et aller dans le dossier `dataset/`.
2. Pour chacun des trois domaines (`electronic`, `clothing`, `food`), télécharger les quatre fichiers `session_item.csv`, `bundle_item.csv`, `session_bundle.csv` et `item_titles.csv`.
3. Pour le domaine `food`, télécharger aussi le fichier `bundle_intent.csv`.
4. Placer les fichiers dans `data/BundleRec/<domaine>/` sans les renommer.

### Arborescence attendue

```
data/
└── BundleRec/
    ├── electronic/
    │   ├── session_item.csv
    │   ├── bundle_item.csv
    │   ├── session_bundle.csv
    │   └── item_titles.csv
    │
    ├── clothing/
    │   ├── session_item.csv
    │   ├── bundle_item.csv
    │   ├── session_bundle.csv
    │   └── item_titles.csv
    │
    └── food/
        ├── session_item.csv
        ├── bundle_item.csv
        ├── session_bundle.csv
        ├── item_titles.csv
        └── bundle_intent.csv
```

Important :

* Créer le dossier `data/BundleRec/` et ses trois sous-dossiers à la main avant d'y placer les fichiers (ils ne sont pas inclus dans le dépôt).
* Conserver les noms de dossiers du dépôt officiel (`electronic`, `clothing`, `food`) et ne pas renommer les fichiers.

### Citation

Sun, Z., Yang, J., Feng, K., Fang, H., Qu, X., Ong, Y. S. (2022). Revisiting Bundle Recommendation: Datasets, Tasks, Challenges and Opportunities for Intent-Aware Product Bundling. *Proceedings of the 45th International ACM SIGIR Conference on Research and Development in Information Retrieval*.

Sun, Z., Feng, K., Yang, J., Fang, H., Qu, X., Ong, Y.-S., Liu, W. (2024). Revisiting Bundle Recommendation for Intent-aware Product Bundling. *ACM Transactions on Recommender Systems*, 2(3).
