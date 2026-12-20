#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Author: Marie Griffon
# Date: 2026

"""
Experiment on the INCA2 dataset.

Our substitutability score is compared with the substitutability score of Akkoyunlu et al. (2017)
and with the IC of Sun et al. (2017), on three sets of sessions (meals of the adults): breakfast and
lunch, breakfast only, lunch only. An item is a sub-group of food items.

The script writes to results/INCA2/:
  - the statistics of the three datasets and of their session graphs;
  - the validation of our implementation of the score of Akkoyunlu et al. against their Table 2;
  - the top-3 substitutes of the food items discussed in the article;
  - every pair of items found by each score, one sub-folder per dataset.

Run it from the root of the repository:
    uv run python scripts/run_inca2_experiment.py
"""

from __future__ import annotations

__author__ = "Marie Griffon"

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from scores.substitution_complementarity_scores import compute_substitutability_and_complementarity
from scores.ic import compute_IC
from scores.akkoyunlu import compute_akkoyunlu_substitutability


# ----------------------------
# Config
# ----------------------------
RAW_PATH = Path("data/INCA2")
OUT_PATH = Path("results/INCA2")

# Codes of the INCA2 tables
ADULT_SAMPLE = 1    # `ech`: sample of the adults (18-79 years old)
UNCODED_FOOD = 1    # `codal` of the generic food item "aliment non codifié"
UNCODED_GROUP = 45  # `codgr` of the group of this food item
NO_SUBGROUP = 99    # `sougr` of the food items without sub-group ("sans")
BREAKFAST = 1       # `tyrep`
LUNCH = 3           # `tyrep`

# Dataset (name of its result sub-folder) -> meal types of its sessions
DATASETS = {
    "petit_dejeuner_dejeuner": [BREAKFAST, LUNCH],
    "petit_dejeuner": [BREAKFAST],
    "dejeuner": [LUNCH],
}

# Food items whose substitutes are reported in the article
FOODS = [
    "pain",
    "café",
    "thé et infusions",
    "cacao, poudres et boissons cacaotées",
    "beurre",
    "lait en bouteille ou en brique",
    "vin",
    "cidre",
    "pizzas",
    "pommes de terre et apparentés",
    "légumes tiges",
]
TOP_K = 3

# French names of the score columns in the exported tables
SCORE_COLUMNS_FR = {
    "substitutability_score": "score_substituabilite",
    "complementarity_score": "score_complementarite",
}

# Table 2 of Akkoyunlu et al. (2017): top-3 substitutes of nine food items with their score,
# on the three datasets.
AKKOYUNLU_2017 = {
    "petit_dejeuner_dejeuner": {
        "Bread":    [("Rusk", 0.2234), ("Viennoiserie", 0.1359), ("Cakes", 0.0745)],
        "Coffee":   [("Tea", 0.2799), ("Cocoa", 0.1729), ("Chicory", 0.1486)],
        "Tea":      [("Coffee", 0.2799), ("Cocoa", 0.1721), ("Chicory", 0.1289)],
        "Cocoa":    [("Chicory", 0.2171), ("Coffee", 0.1729), ("Tea", 0.1289)],
        "Butter":   [("Margarine", 0.2413), ("Honey/jam", 0.0924), ("Chocolate spread", 0.0786)],
        "Milk":     [("Juice", 0.1409), ("Yogurt", 0.1264), ("Sugar", 0.1089)],
        "Wine":     [("Sodas", 0.0814), ("Beer", 0.0704), ("Tap water", 0.0412)],
        "Pizza":    [("Sandwiches baguette", 0.2429), ("Other sandwiches", 0.1729),
                     ("Meals with pasta or potatoes", 0.1513)],
        "Potatoes": [("Pasta", 0.1111), ("Green beans", 0.0922), ("Rice", 0.0602)],
    },
    "petit_dejeuner": {
        "Bread":    [("Rusk", 0.3716), ("Viennoiserie", 0.2010), ("Cakes", 0.1243)],
        "Coffee":   [("Tea", 0.4219), ("Chicory", 0.2550), ("Cocoa", 0.2255)],
        "Tea":      [("Coffee", 0.4219), ("Chicory", 0.1965), ("Cocoa", 0.1462)],
        "Cocoa":    [("Chicory", 0.2211), ("Coffee", 0.2077), ("Tea", 0.1965)],
        "Butter":   [("Margarine", 0.4030), ("Chocolate spread", 0.1240), ("Honey/jam", 0.1175)],
        "Milk":     [("Yogurt", 0.1815), ("Juice", 0.1504), ("Tap water", 0.1361)],
        "Wine":     [],
        "Pizza":    [],
        "Potatoes": [],
    },
    "dejeuner": {
        "Bread":    [("Fruits", 0.0497), ("Yogurt", 0.0490), ("Potatoes", 0.0468)],
        "Coffee":   [("Sodas", 0.065), ("Yogurt", 0.0642), ("Fruits", 0.0633)],
        "Tea":      [("Cakes", 0.0536), ("Viennoiserie", 0.0417), ("Coffee", 0.0412)],
        "Cocoa":    [("Cereal bars", 0.25), ("Preprocessed vegetables", 0.0526), ("Hamburgers", 0.0256)],
        "Butter":   [("Margarine", 0.0602), ("Fruits", 0.0431), ("Sauces", 0.0431)],
        "Milk":     [("Doughnut", 0.0869), ("Other milk", 0.0666), ("Milk in powder", 0.0625)],
        "Wine":     [("Sodas", 0.0860), ("Tap water", 0.0755), ("Beer", 0.0746)],
        "Pizza":    [("Sandwiches baguette", 0.2810), ("Other sandwiches", 0.2177),
                     ("Meals with pasta or potatoes", 0.1658)],
        "Potatoes": [("Pasta", 0.1142), ("Green beans", 0.0941), ("Rice", 0.0616)],
    },
}

# English labels of the published table -> INCA2 labels of the items
EN_TO_FR = {
    "Bread": "pain",
    "Coffee": "café",
    "Tea": "thé et infusions",
    "Cocoa": "cacao, poudres et boissons cacaotées",
    "Butter": "beurre",
    "Milk": "lait en bouteille ou en brique",
    "Wine": "vin",
    "Pizza": "pizzas",
    "Potatoes": "pommes de terre et apparentés",
    "Rusk": "biscottes et panification sèche",
    "Viennoiserie": "viennoiserie",
    "Cakes": "gâteaux",
    "Chicory": "chicorée et poudre maltée",
    "Margarine": "margarine",
    "Honey/jam": "confiture et miel",
    "Chocolate spread": "pâte chocolatée à tartiner",
    "Juice": "jus de fruits (purs et à base de concentré)",
    "Yogurt": "yaourts et assimilés",
    "Sugar": "sucre et assimilés",
    "Sodas": "sodas et colas",
    "Beer": "bière",
    "Tap water": "eau du robinet",
    "Sandwiches baguette": "sandwichs baguette",
    "Other sandwiches": "autres sandwichs",
    "Meals with pasta or potatoes": "plats à base de pâtes ou de pommes de terre",
    "Pasta": "pâtes alimentaires",
    "Green beans": "haricots verts et petits pois (légumes potagers)",
    "Rice": "riz",
    "Fruits": "fruits",
    "Hamburgers": "hamburgers et hot-dog",
    "Sauces": "sauces",
    "Doughnut": "beignets, crêpes et gaufres",
    "Other milk": "autre lait",
    "Cereal bars": "barres céréalières",
    "Preprocessed vegetables": "légumes secs préparés",
    "Milk in powder": "lait concentré ou en poudre",
}

# Label swap in the published table: the row "Cocoa" of the lunch dataset holds the substitutes of
# chicory, so it is compared with the substitutes we obtain for chicory.
PUBLISHED_ROW_OVERRIDES = {("dejeuner", "Cocoa"): "chicorée et poudre maltée"}


# =========================
# Data preparation
# =========================
def read_inca2_table(name: str, **kwargs) -> pd.DataFrame:
    """Read an INCA2 table. The files distributed on data.gouv.fr are encoded in Windows-1252; a copy
    converted to UTF-8 is read as well."""
    path = RAW_PATH / name
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path} (see data/README.md)")
    try:
        return pd.read_csv(path, sep=";", encoding="utf-8", **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(path, sep=";", encoding="cp1252", **kwargs)


def load_adult_consumption() -> pd.DataFrame:
    """Consumption records of the adults, with the label `lib` of the item of each record: the
    sub-group of the food item, or its group when the food item has no sub-group."""
    df_food = read_inca2_table("Nomenclature_3.csv")
    df_indiv = read_inca2_table("Table_indiv.csv", usecols=["nomen", "ech"])
    df_conso = read_inca2_table("Table_conso.csv", usecols=["nomen", "nojour", "tyrep", "codal", "sougr"])
    print(f"#Observations: CONSO {len(df_conso):,}, NOMENCLATURE {len(df_food):,}, INDIV {len(df_indiv):,}")

    # The group of the uncoded food items is removed from the nomenclature and from the records
    df_food = df_food[df_food["codgr"] != UNCODED_GROUP]
    adults = df_indiv.loc[df_indiv["ech"] == ADULT_SAMPLE, "nomen"]
    df_conso = df_conso[df_conso["nomen"].isin(adults) & (df_conso["codal"] != UNCODED_FOOD)]

    df_conso = df_conso.merge(df_food[["codal", "libgr", "libsougr"]], on="codal", how="left")
    df_conso["lib"] = np.where(df_conso["sougr"] == NO_SUBGROUP, df_conso["libgr"], df_conso["libsougr"])
    return df_conso


def build_sessions(df_conso: pd.DataFrame, meal_types: List[int]) -> pd.DataFrame:
    """Sessions of a dataset: one session per meal, i.e. per (individual, day, meal type)."""
    df = df_conso[df_conso["tyrep"].isin(meal_types)].copy()
    df["meal_id"] = df.groupby(["nomen", "nojour", "tyrep"]).ngroup()
    return df[["meal_id", "lib"]].reset_index(drop=True)


# =========================
# Tables
# =========================
def pairs_table(df: pd.DataFrame, score_col: str, ascending: bool = False) -> pd.DataFrame:
    """Unordered pairs of `df` (items sorted alphabetically within the pair) with their score, sorted by score."""
    out = df[["item_x", "item_y", score_col]].copy()
    out["item_x"] = out["item_x"].astype(str)
    out["item_y"] = out["item_y"].astype(str)
    swap = out["item_x"] > out["item_y"]
    out.loc[swap, ["item_x", "item_y"]] = out.loc[swap, ["item_y", "item_x"]].to_numpy()
    out = out.sort_values([score_col, "item_x", "item_y"], ascending=[ascending, True, True]).reset_index(drop=True)
    return out.rename(columns=SCORE_COLUMNS_FR)


def ranked_substitutes(df: pd.DataFrame, item: str, score_col: str, ascending: bool = False) -> pd.DataFrame:
    """Substitutes of `item` in `df`, whichever side of the pair it is on, from the strongest to the
    weakest (decreasing score, or increasing score if `ascending`). Ties are broken by the label of
    the substitute. Returns a DataFrame with columns ['substitute', 'score']."""
    is_x = df["item_x"] == item
    is_y = df["item_y"] == item
    out = pd.DataFrame({
        "substitute": df.loc[is_x, "item_y"].tolist() + df.loc[is_y, "item_x"].tolist(),
        "score": df.loc[is_x, score_col].tolist() + df.loc[is_y, score_col].tolist(),
    })
    return out.sort_values(["score", "substitute"], ascending=[ascending, True]).reset_index(drop=True)


def measures_table(stats: Dict[str, Dict[str, object]]) -> pd.DataFrame:
    """Table with one row per measure and one column per dataset, from {dataset: {measure: value}}.
    Counts are kept as integers."""
    measures = list(next(iter(stats.values())))
    table = pd.DataFrame(
        {dataset: [values[measure] for measure in measures] for dataset, values in stats.items()},
        index=measures,
        dtype=object,
    )
    table.index.name = "mesure"
    return table


def top_substitutes_table(columns: List[Tuple[str, str, pd.DataFrame, str, bool]]) -> pd.DataFrame:
    """Top-k substitutes of each food item of FOODS, one row per (food item, rank).

    `columns` lists the rankings placed side by side: (name of the substitute column, name of the
    score column, pairs, score column of the pairs, ascending). A food item with fewer than k
    substitutes leaves empty cells."""
    rows = []
    for food in FOODS:
        tops = [ranked_substitutes(df, food, score_col, ascending).head(TOP_K) for _, _, df, score_col, ascending in columns]
        for rank in range(TOP_K):
            row = {"aliment": food, "rang": rank + 1}
            for (substitute_name, score_name, _, _, _), top in zip(columns, tops):
                row[substitute_name] = top["substitute"].iloc[rank] if rank < len(top) else np.nan
                row[score_name] = top["score"].iloc[rank] if rank < len(top) else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


# =========================
# Validation of the implementation of the score of Akkoyunlu et al.
# =========================
def normalize_label(label: str) -> str:
    """Collapse repeated spaces (some INCA2 labels contain a double space)."""
    return " ".join(str(label).split())


def validate_akkoyunlu(akkoyunlu_scores: Dict[str, pd.DataFrame]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Compare the published (item, substitute) pairs of AKKOYUNLU_2017 with the scores obtained with
    our implementation. Returns one row per published pair, and the summary of the comparison."""
    rows = []
    for dataset, published in AKKOYUNLU_2017.items():
        scores = akkoyunlu_scores[dataset]
        scores = scores.assign(
            item_x=scores["item_x"].map(normalize_label),
            item_y=scores["item_y"].map(normalize_label),
        )
        for item_en, substitutes in published.items():
            item_fr = normalize_label(PUBLISHED_ROW_OVERRIDES.get((dataset, item_en), EN_TO_FR[item_en]))
            obtained = ranked_substitutes(scores, item_fr, "substitutability_score")
            obtained["rank"] = np.arange(1, len(obtained) + 1)
            obtained = obtained.set_index("substitute")
            for published_rank, (substitute_en, published_score) in enumerate(substitutes, start=1):
                substitute_fr = normalize_label(EN_TO_FR[substitute_en])
                found = substitute_fr in obtained.index
                rows.append({
                    "jeu_de_donnees": dataset,
                    "aliment": item_en,
                    "substitut": substitute_en,
                    "aliment_inca2": item_fr,
                    "substitut_inca2": substitute_fr,
                    "rang_publie": published_rank,
                    "score_publie": published_score,
                    "score_obtenu": float(obtained.loc[substitute_fr, "score"]) if found else 0.0,
                    "rang_obtenu": int(obtained.loc[substitute_fr, "rank"]) if found else np.nan,
                })
    pairs = pd.DataFrame(rows)
    pairs["ecart_absolu"] = (pairs["score_obtenu"] - pairs["score_publie"]).abs()
    pairs["dans_top3"] = pairs["rang_obtenu"] <= TOP_K

    # A published pair is "found" when our implementation gives it a non-null score
    found = pairs[pairs["rang_obtenu"].notna()]
    n_identical = int((found["score_obtenu"].round(4) == found["score_publie"].round(4)).sum())
    pearson = found[["score_publie", "score_obtenu"]].corr().iloc[0, 1]
    summary = pd.DataFrame(
        {
            "valeur": [
                len(pairs),
                len(found),
                int(pairs["dans_top3"].sum()),
                round(found["ecart_absolu"].median(), 4),
                round(found["ecart_absolu"].mean(), 4),
                round(found["ecart_absolu"].max(), 4),
                n_identical,
                round(pearson, 4),
                round(pairs["ecart_absolu"].median(), 4),
            ]
        },
        index=[
            "#Paires publiées",
            "#Paires publiées de score obtenu non nul",
            f"#Paires publiées parmi nos {TOP_K} premiers substituts",
            "Écart absolu médian (paires de score obtenu non nul)",
            "Écart absolu moyen (paires de score obtenu non nul)",
            "Écart absolu maximal (paires de score obtenu non nul)",
            "#Paires identiques à 4 décimales",
            "Coefficient de corrélation de Pearson (paires de score obtenu non nul)",
            "Écart absolu médian (toutes les paires publiées, score 0 si absente)",
        ],
        dtype=object,
    )
    summary.index.name = "mesure"
    return pairs, summary


# =========================
# Main
# =========================
def show(title: str, table: pd.DataFrame, index: bool = True) -> None:
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(table.to_string(index=index, float_format=lambda value: f"{value:.4f}", na_rep="/"))


def main() -> None:
    OUT_PATH.mkdir(parents=True, exist_ok=True)
    df_conso = load_adult_consumption()

    dataset_stats = {}
    graph_stats = {}
    subst, compl, akkoyunlu, ic_subst, ic_compl = {}, {}, {}, {}, {}

    for dataset, meal_types in DATASETS.items():
        print(f"\n==================== DATASET: {dataset} ====================")
        df_sessions = build_sessions(df_conso, meal_types)
        session_sizes = df_sessions.groupby("meal_id")["lib"].nunique()
        dataset_stats[dataset] = {
            "#Items": df_sessions["lib"].nunique(),
            "#Sessions": df_sessions["meal_id"].nunique(),
            "Taille moyenne des sessions": round(session_sizes.mean(), 2),
        }

        print("\n[Our scores]")
        subst[dataset], compl[dataset], _ = compute_substitutability_and_complementarity(
            df_sessions,
            session_col="meal_id",
            item_col="lib",
            return_item_map=False,
        )

        print("\n[Score of Akkoyunlu et al.]")
        akkoyunlu[dataset], stats = compute_akkoyunlu_substitutability(
            df_sessions,
            session_col="meal_id",
            item_col="lib",
        )
        graph_stats[dataset] = {
            "#Sommets": stats["n_nodes"],
            "#Arêtes": stats["n_edges"],
            "#Cliques substituables": stats["n_substitutable_cliques"],
        }

        print("\n[IC]")
        ic, _ = compute_IC(
            df_sessions,
            session_col="meal_id",
            item_col="lib",
            return_item_map=False,
        )
        # IC < 1: substitutability (the lower, the stronger); IC > 1: complementarity (the higher, the stronger)
        ic_subst[dataset] = ic[ic["IC"] < 1]
        ic_compl[dataset] = ic[ic["IC"] > 1]

        # Every pair found by each score
        out_dir = OUT_PATH / dataset
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, table in [
            ("paires_substituabilite_notre_score", pairs_table(subst[dataset], "substitutability_score")),
            ("paires_substituabilite_akkoyunlu", pairs_table(akkoyunlu[dataset], "substitutability_score")),
            ("paires_substituabilite_IC", pairs_table(ic_subst[dataset], "IC", ascending=True)),
            ("paires_complementarite_notre_score", pairs_table(compl[dataset], "complementarity_score")),
            ("paires_complementarite_IC", pairs_table(ic_compl[dataset], "IC")),
        ]:
            table.to_csv(out_dir / f"{name}.csv", index=False, encoding="utf-8")
            print(f"Saved {dataset}/{name}.csv: {len(table):,} pairs")

    # Statistics of the datasets and of their session graphs
    dataset_stats_df = measures_table(dataset_stats)
    dataset_stats_df.to_csv(OUT_PATH / "statistiques_jeux_de_donnees.csv", encoding="utf-8")
    show("Statistics of the INCA2 datasets", dataset_stats_df)

    graph_stats_df = measures_table(graph_stats)
    graph_stats_df.to_csv(OUT_PATH / "statistiques_graphes_de_sessions.csv", encoding="utf-8")
    show("Statistics of the INCA2 session graphs", graph_stats_df)

    # Validation of our implementation of the score of Akkoyunlu et al.
    validation_pairs, validation_summary = validate_akkoyunlu(akkoyunlu)
    validation_pairs.to_csv(OUT_PATH / "validation_akkoyunlu_paires.csv", index=False, encoding="utf-8")
    validation_summary.to_csv(OUT_PATH / "validation_akkoyunlu_synthese.csv", encoding="utf-8")
    show("Validation of the implementation of the score of Akkoyunlu et al. (published Table 2)", validation_summary)

    # Top-3 substitutes of the three scores on the breakfast and lunch sessions
    top_three_scores = top_substitutes_table([
        ("substitut_akkoyunlu", "score_akkoyunlu", akkoyunlu["petit_dejeuner_dejeuner"], "substitutability_score", False),
        ("substitut_IC", "IC", ic_subst["petit_dejeuner_dejeuner"], "IC", True),
        ("substitut_notre_score", "notre_score", subst["petit_dejeuner_dejeuner"], "substitutability_score", False),
    ])
    top_three_scores.to_csv(OUT_PATH / "top3_substituts_petit_dejeuner_dejeuner.csv", index=False, encoding="utf-8")
    show("Top-3 substitutes on the breakfast and lunch sessions: Akkoyunlu et al., IC, our score", top_three_scores, index=False)

    # Top-3 substitutes of our score on the breakfast sessions and on the lunch sessions
    top_by_meal_type = top_substitutes_table([
        ("substitut_petit_dejeuner", "score_petit_dejeuner", subst["petit_dejeuner"], "substitutability_score", False),
        ("substitut_dejeuner", "score_dejeuner", subst["dejeuner"], "substitutability_score", False),
    ])
    top_by_meal_type.to_csv(OUT_PATH / "top3_substituts_notre_score_par_type_de_repas.csv", index=False, encoding="utf-8")
    show("Top-3 substitutes of our score: breakfast sessions, lunch sessions", top_by_meal_type, index=False)

    print(f"\nSaved: {OUT_PATH.resolve()}")


if __name__ == "__main__":
    main()
