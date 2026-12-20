#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Author: Marie Griffon
# Date: 2026

"""
Experiment on the BundleRec dataset.

Our substitutability and complementarity scores and the IC of Sun et al. (2017) are computed on the
user sessions of three domains (electronic, clothing, food). The pairs of items they predict are
compared with a ground truth built from the bundles annotated by humans: two items placed in the same
bundle form a ground-truth pair.

The script writes to results/BundleRec/:
  - an example of session of the food domain, with its annotated bundles and their intents;
  - the statistics of the three datasets;
  - the precision and the recall of the IC and of our scores;
  - the equivalence test of the two precisions (paired bootstrap);
  - the counts quoted in the analysis of the predicted pairs;
  - for each domain, every predicted pair with its ground-truth flag, the false-positive
    substitutability pairs and the top-3 false-positive complements of two items.

Run it from the root of the repository:
    uv run python scripts/run_bundlerec_experiment.py
"""

from __future__ import annotations

__author__ = "Marie Griffon"

import html
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Dict, List, Set, Tuple

import numpy as np
import pandas as pd

from scores.substitution_complementarity_scores import compute_substitutability_and_complementarity
from scores.ic import compute_IC


# ----------------------------
# Config
# ----------------------------
RAW_PATH = Path("data/BundleRec")
OUT_PATH = Path("results/BundleRec")

# Domain (name of its folder in the BundleRec repository) -> name of its result sub-folder
DOMAINS = {
    "electronic": "electronique",
    "clothing": "habillement",
    "food": "alimentation",
}

# Session displayed as an example, with the bundles annotated in it and their intents
EXAMPLE_DOMAIN = "food"
EXAMPLE_SESSION = 3

TOP_K = 3        # pairs or complements displayed per ranking
TOP_N_ITEMS = 2  # items whose false-positive complements are displayed, per domain

EQUIVALENCE_MARGIN = 1.0  # in points of precision: the two precisions are equivalent if their gap is below this margin
N_BOOTSTRAP = 10_000      # resamples of the predicted pairs
BOOTSTRAP_SEED = 0

# French names of the columns of the exported tables
COLUMNS_FR = {
    "rank": "rang",
    "title_x": "titre_x",
    "title_y": "titre_y",
    "substitutability_score": "score_substituabilite",
    "complementarity_score": "score_complementarite",
    "in_groundtruth": "dans_verite_terrain",
    "n_sessions_x": "nb_sessions_x",
    "n_sessions_y": "nb_sessions_y",
    "n_sessions_xy": "nb_sessions_xy",
}

Pair = Tuple[int, int]


# =========================
# Data preparation
# =========================
@dataclass
class Domain:
    """Prepared data of a domain."""
    name: str                          # name of the result sub-folder
    sessions: pd.DataFrame             # [session ID, item ID]
    bundles: pd.DataFrame              # [bundle ID, item ID]
    session_bundles: pd.DataFrame      # [session ID, bundle ID]
    item_titles: pd.Series             # item ID -> title
    preparation: Dict[str, int]        # what the preparation removed
    item_support: pd.Series            # item ID -> number of sessions containing the item
    pair_support: Dict[Pair, int]      # (x, y) with x < y -> number of sessions containing both items
    groundtruth: Set[Pair]             # pairs of items placed in the same annotated bundle


def read_table(raw_name: str, table: str) -> pd.DataFrame:
    path = RAW_PATH / raw_name / f"{table}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path} (see data/README.md)")
    return pd.read_csv(path)


def load_domain(raw_name: str, name: str) -> Domain:
    """Load the tables of a domain, remove the items without a title, the sessions left with fewer
    than 2 items and the bundles of the removed sessions, then build the ground truth."""
    df_item_titles = read_table(raw_name, "item_titles")
    df_session_item = read_table(raw_name, "session_item")
    df_bundle_item = read_table(raw_name, "bundle_item")
    df_session_bundle = read_table(raw_name, "session_bundle")
    n_sessions_raw = df_session_item["session ID"].nunique()

    # 1) Items without a title in item_titles.csv are removed from the sessions
    items_with_title = set(df_item_titles.loc[df_item_titles["titles"].notna(), "item ID"])
    has_title = df_session_item["item ID"].isin(items_with_title)
    n_items_without_title = df_session_item.loc[~has_title, "item ID"].nunique()
    df_session_item = df_session_item[has_title]
    n_sessions_emptied = n_sessions_raw - df_session_item["session ID"].nunique()

    # 2) Removing items can leave sessions with fewer than 2 items: these sessions are removed too
    session_sizes = df_session_item.groupby("session ID")["item ID"].transform("nunique")
    n_sessions_single_item = df_session_item.loc[session_sizes < 2, "session ID"].nunique()
    df_session_item = df_session_item[session_sizes >= 2].reset_index(drop=True)

    # 3) The bundles of the removed sessions are removed
    kept_sessions = set(df_session_item["session ID"])
    in_kept_session = df_session_bundle["session ID"].isin(kept_sessions)
    removed_bundles = set(df_session_bundle.loc[~in_kept_session, "bundle ID"]) - set(df_session_bundle.loc[in_kept_session, "bundle ID"])
    in_removed_bundle = df_bundle_item["bundle ID"].isin(removed_bundles)
    n_bundles_removed = df_bundle_item.loc[in_removed_bundle, "bundle ID"].nunique()
    df_bundle_item = df_bundle_item[~in_removed_bundle].reset_index(drop=True)
    df_session_bundle = df_session_bundle[in_kept_session].reset_index(drop=True)

    preparation = {
        "#Sessions avant préparation": n_sessions_raw,
        "#Items sans titre retirés des sessions": n_items_without_title,
        "#Sessions retirées (aucun item restant)": n_sessions_emptied,
        "#Sessions retirées (un seul item restant)": n_sessions_single_item,
        "#Offres groupées retirées": n_bundles_removed,
    }
    print(", ".join(f"{label}: {value:,}" for label, value in preparation.items()))

    # Item titles (HTML entities such as "&amp;" are decoded)
    item_titles = (
        df_item_titles.drop_duplicates("item ID")
        .set_index("item ID")["titles"]
        .map(lambda title: html.unescape(title) if isinstance(title, str) else title)
    )

    # Number of sessions per item and per co-occurring pair (items deduplicated within a session)
    item_support = df_session_item.groupby("item ID")["session ID"].nunique()
    pair_support: Dict[Pair, int] = defaultdict(int)
    for _, items in df_session_item.groupby("session ID")["item ID"]:
        for item_x, item_y in combinations(sorted({int(item) for item in items}), 2):
            pair_support[(item_x, item_y)] += 1

    # Ground truth: all the unordered pairs of items of each bundle (a pair found in several bundles counts once)
    groundtruth: Set[Pair] = set()
    for _, items in df_bundle_item.groupby("bundle ID")["item ID"]:
        for item_x, item_y in combinations(items.tolist(), 2):
            groundtruth.add((int(min(item_x, item_y)), int(max(item_x, item_y))))

    return Domain(
        name=name,
        sessions=df_session_item,
        bundles=df_bundle_item,
        session_bundles=df_session_bundle,
        item_titles=item_titles,
        preparation=preparation,
        item_support=item_support,
        pair_support=dict(pair_support),
        groundtruth=groundtruth,
    )


def session_example(raw_name: str, domain: Domain, session_id: int) -> pd.DataFrame:
    """Items of a session with, for each item placed in a bundle annotated in this session, the bundle
    and its intent (the purpose the annotators gave to the bundle). One row per item and bundle; an
    item of the session that belongs to none of its bundles has no bundle and no intent."""
    df_bundle_intent = read_table(raw_name, "bundle_intent")
    items = domain.sessions.loc[domain.sessions["session ID"] == session_id, ["item ID"]].drop_duplicates()
    if items.empty:
        raise ValueError(f"Session {session_id} is not in the prepared sessions of the {raw_name} domain")
    bundle_ids = domain.session_bundles.loc[domain.session_bundles["session ID"] == session_id, "bundle ID"]
    bundle_items = domain.bundles[domain.bundles["bundle ID"].isin(bundle_ids)].merge(df_bundle_intent, on="bundle ID", how="left")

    out = items.merge(bundle_items, on="item ID", how="left")
    out["titre"] = out["item ID"].map(domain.item_titles)
    out = out.sort_values(["bundle ID", "item ID"], na_position="last")
    # Bundle ids as integers, left empty for the items without bundle
    out["bundle ID"] = pd.Series(
        [int(bundle) if pd.notna(bundle) else np.nan for bundle in out["bundle ID"]], index=out.index, dtype=object
    )
    out = out.rename(columns={"item ID": "item", "bundle ID": "offre_groupee", "intent": "intention"})
    return out[["item", "titre", "offre_groupee", "intention"]].reset_index(drop=True)


def dataset_statistics(domain: Domain) -> Dict[str, object]:
    session_sizes = domain.sessions.groupby("session ID")["item ID"].nunique()
    bundle_sizes = domain.bundles.groupby("bundle ID")["item ID"].nunique()
    return {
        **domain.preparation,
        "#Items": domain.sessions["item ID"].nunique(),
        "#Sessions": domain.sessions["session ID"].nunique(),
        "#Offres groupées": domain.bundles["bundle ID"].nunique(),
        "Taille moyenne des sessions": round(session_sizes.mean(), 2),
        "Taille moyenne des offres groupées": round(bundle_sizes.mean(), 2),
        "#Paires de la vérité terrain": len(domain.groundtruth),
    }


# =========================
# Predicted pairs
# =========================
def pairs_from_df(df: pd.DataFrame) -> Set[Pair]:
    """Set of unordered item pairs (smaller id first) from a dataframe with `item_x` / `item_y` columns."""
    xs = df["item_x"].astype(int).tolist()
    ys = df["item_y"].astype(int).tolist()
    return {(min(x, y), max(x, y)) for x, y in zip(xs, ys)}


def precision_recall_row(domain: Domain, method: str, pred_compl: Set[Pair], pred_subst: Set[Pair]) -> Dict[str, object]:
    """Row of the precision / recall table. A pair predicted for both relations is counted once."""
    predicted = pred_compl | pred_subst
    n_correct = len(predicted & domain.groundtruth)
    return {
        "domaine": domain.name,
        "methode": method,
        "paires_verite_terrain": len(domain.groundtruth),
        "paires_complementarite": len(pred_compl),
        "paires_substituabilite": len(pred_subst),
        "paires_predites": len(predicted),
        "paires_correctement_predites": n_correct,
        "precision_pct": round(100 * n_correct / len(predicted), 2) if predicted else 0.0,
        "rappel_pct": round(100 * n_correct / len(domain.groundtruth), 2) if domain.groundtruth else 0.0,
    }


def precision_equivalence(groundtruth: Set[Pair], pred_ic: Set[Pair], pred_our: Set[Pair]) -> Dict[str, object]:
    """Equivalence of the precisions of the IC and of our scores: 95 % confidence interval of their gap
    (precision of the IC minus precision of our scores, in points) by a paired bootstrap over the pairs
    predicted by at least one approach. The two precisions are declared equivalent when this interval
    lies entirely within the equivalence margin.

    A pair is described by (predicted by the IC, predicted by our scores, in the ground truth).
    Resampling the pairs with replacement amounts to drawing the number of pairs of each of these
    8 kinds from a multinomial distribution."""
    union_pairs = sorted(pred_ic | pred_our)
    kind_of_pair = np.array(
        [4 * (pair in pred_ic) + 2 * (pair in pred_our) + (pair in groundtruth) for pair in union_pairs], dtype=np.int64
    )
    kind_counts = np.bincount(kind_of_pair, minlength=8)
    resampled_counts = np.random.default_rng(BOOTSTRAP_SEED).multinomial(
        len(union_pairs), kind_counts / kind_counts.sum(), size=N_BOOTSTRAP
    )
    kinds = np.arange(8)
    by_ic, by_our, in_gt = (kinds & 4) > 0, (kinds & 2) > 0, (kinds & 1) > 0

    def precision_gap(counts: np.ndarray) -> np.ndarray:
        precision_ic = counts[..., by_ic & in_gt].sum(axis=-1) / counts[..., by_ic].sum(axis=-1)
        precision_our = counts[..., by_our & in_gt].sum(axis=-1) / counts[..., by_our].sum(axis=-1)
        return 100 * (precision_ic - precision_our)

    gap = float(precision_gap(kind_counts))
    gap_low, gap_high = (float(bound) for bound in np.percentile(precision_gap(resampled_counts), [2.5, 97.5]))
    equivalent = -EQUIVALENCE_MARGIN < gap_low and gap_high < EQUIVALENCE_MARGIN
    return {
        "Précision de l'IC (%)": round(100 * len(pred_ic & groundtruth) / len(pred_ic), 2),
        "Précision de nos scores (%)": round(100 * len(pred_our & groundtruth) / len(pred_our), 2),
        "Écart : IC - nos scores (points)": round(gap, 3),
        "Borne inférieure de l'IC à 95 % de l'écart (points)": round(gap_low, 3),
        "Borne supérieure de l'IC à 95 % de l'écart (points)": round(gap_high, 3),
        "Marge d'équivalence (points)": EQUIVALENCE_MARGIN,
        "Précisions équivalentes (IC à 95 % de l'écart dans la marge)": "oui" if equivalent else "non",
    }


# =========================
# Tables of pairs
# =========================
def ranked_pairs(domain: Domain, df: pd.DataFrame, score_col: str, tie_break: str, ascending: bool = False) -> pd.DataFrame:
    """Pairs of `df` with the titles and the supports of their items, from the highest score to the
    lowest (from the lowest to the highest if `ascending`). Ties are broken by `tie_break`
    (descending), then by item ids: `n_sessions_min` is the number of sessions of the less frequent
    item of the pair, `n_sessions_xy` the number of sessions in which the two items co-occur."""
    out = df[["item_x", "item_y", score_col]].copy()
    out["item_x"] = out["item_x"].astype(int)
    out["item_y"] = out["item_y"].astype(int)
    out["n_sessions_x"] = out["item_x"].map(domain.item_support).fillna(0).astype(int)
    out["n_sessions_y"] = out["item_y"].map(domain.item_support).fillna(0).astype(int)
    out["n_sessions_xy"] = [domain.pair_support.get((min(x, y), max(x, y)), 0) for x, y in zip(out["item_x"], out["item_y"])]
    out["n_sessions_min"] = out[["n_sessions_x", "n_sessions_y"]].min(axis=1)
    out = out.sort_values([score_col, tie_break, "item_x", "item_y"], ascending=[ascending, False, True, True])
    out["title_x"] = out["item_x"].map(domain.item_titles)
    out["title_y"] = out["item_y"].map(domain.item_titles)
    out.insert(0, "rank", range(1, len(out) + 1))
    columns = ["rank", "item_x", "title_x", "item_y", "title_y", score_col, "n_sessions_x", "n_sessions_y", "n_sessions_xy"]
    return out[columns].reset_index(drop=True)


def false_positive_pairs(domain: Domain, df: pd.DataFrame, score_col: str, ascending: bool = False) -> pd.DataFrame:
    """Pairs of `df` that are not in the ground truth, ranked by score, then by the number of
    sessions of the less frequent item of the pair, then by item ids."""
    is_false_positive = np.array(
        [(min(int(x), int(y)), max(int(x), int(y))) not in domain.groundtruth for x, y in zip(df["item_x"], df["item_y"])],
        dtype=bool,
    )
    return ranked_pairs(domain, df.loc[is_false_positive], score_col, tie_break="n_sessions_min", ascending=ascending)


def pairs_with_groundtruth(domain: Domain, df: pd.DataFrame, score_col: str, ascending: bool = False) -> pd.DataFrame:
    """Pairs of `df` with their titles and a flag telling whether the pair belongs to the ground truth, sorted by score."""
    out = df[["item_x", "item_y", score_col]].copy()
    out["item_x"] = out["item_x"].astype(int)
    out["item_y"] = out["item_y"].astype(int)
    out["title_x"] = out["item_x"].map(domain.item_titles)
    out["title_y"] = out["item_y"].map(domain.item_titles)
    out["in_groundtruth"] = [(min(x, y), max(x, y)) in domain.groundtruth for x, y in zip(out["item_x"], out["item_y"])]
    return (
        out[["item_x", "title_x", "item_y", "title_y", score_col, "in_groundtruth"]]
        .sort_values([score_col, "item_x", "item_y"], ascending=[ascending, True, True])
        .reset_index(drop=True)
    )


def false_positive_complements_of(domain: Domain, df: pd.DataFrame, item: int, score_col: str) -> pd.DataFrame:
    """Complements of `item` in `df` whose pair with `item` is not in the ground truth, sorted by
    score, then by number of co-occurrences, then by id."""
    as_y = df.loc[df["item_y"] == item, ["item_x", score_col]].rename(columns={"item_x": "complement"})
    as_x = df.loc[df["item_x"] == item, ["item_y", score_col]].rename(columns={"item_y": "complement"})
    out = pd.concat([as_y, as_x], ignore_index=True)
    out["complement"] = out["complement"].astype(int)
    pairs = [(min(item, complement), max(item, complement)) for complement in out["complement"]]
    out = out[[pair not in domain.groundtruth for pair in pairs]].copy()
    out["n_sessions_xy"] = [domain.pair_support.get((min(item, c), max(item, c)), 0) for c in out["complement"]]
    return out.sort_values([score_col, "n_sessions_xy", "complement"], ascending=[False, False, True]).reset_index(drop=True)


def top_false_positive_complements(domain: Domain, compl_df: pd.DataFrame, ic_compl_df: pd.DataFrame) -> pd.DataFrame:
    """Top-k false-positive complements, for our complementarity score and for the IC, of the
    TOP_N_ITEMS items that appear in the largest number of sessions among those having at least
    TOP_K false-positive complements for both methods (ties broken by item id)."""
    fp_compl_our = pairs_from_df(compl_df) - domain.groundtruth
    fp_compl_ic = pairs_from_df(ic_compl_df) - domain.groundtruth
    n_fp_our = pd.Series([item for pair in fp_compl_our for item in pair], dtype="int64").value_counts()
    n_fp_ic = pd.Series([item for pair in fp_compl_ic for item in pair], dtype="int64").value_counts()
    candidates = [item for item in n_fp_our.index if n_fp_our[item] >= TOP_K and n_fp_ic.get(item, 0) >= TOP_K]
    candidates.sort(key=lambda item: (-int(domain.item_support.get(item, 0)), item))
    selected_items = [int(item) for item in candidates[:TOP_N_ITEMS]]
    print("Items selected for the false-positive complements:", selected_items)

    rows = []
    for item in selected_items:
        for method, df, score_col in [
            ("notre score", compl_df, "complementarity_score"),
            ("IC", ic_compl_df, "IC"),
        ]:
            top = false_positive_complements_of(domain, df, item, score_col).head(TOP_K)
            for rank, row in enumerate(top.itertuples(index=False), start=1):
                complement = int(row.complement)
                rows.append({
                    "item": item,
                    "titre_item": domain.item_titles.get(item),
                    "nb_sessions_item": int(domain.item_support.get(item, 0)),
                    "methode": method,
                    "rang": rank,
                    "complement": complement,
                    "titre_complement": domain.item_titles.get(complement),
                    "score": getattr(row, score_col),
                    "nb_sessions_xy": int(row.n_sessions_xy),
                })
    columns = ["item", "titre_item", "nb_sessions_item", "methode", "rang", "complement", "titre_complement", "score", "nb_sessions_xy"]
    return pd.DataFrame(rows, columns=columns)


# =========================
# Main
# =========================
def measures_table(stats: Dict[str, Dict[str, object]]) -> pd.DataFrame:
    """Table with one row per measure and one column per domain, from {domain: {measure: value}}.
    Counts are kept as integers."""
    measures = list(next(iter(stats.values())))
    table = pd.DataFrame(
        {domain: [values[measure] for measure in measures] for domain, values in stats.items()},
        index=measures,
        dtype=object,
    )
    table.index.name = "mesure"
    return table


def show(title: str, table: pd.DataFrame, index: bool = True) -> None:
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(table.to_string(index=index, float_format=lambda value: f"{value:.4f}", na_rep="/"))


def save(table: pd.DataFrame, path: Path, index: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table.rename(columns=COLUMNS_FR).to_csv(path, index=index, encoding="utf-8")


def run_domain(raw_name: str, name: str) -> Dict[str, object]:
    print(f"\n==================== DOMAIN: {raw_name} ====================")
    domain = load_domain(raw_name, name)
    out_dir = OUT_PATH / name

    if raw_name == EXAMPLE_DOMAIN:
        example = session_example(raw_name, domain, EXAMPLE_SESSION)
        save(example, out_dir / "exemple_session.csv")
        show(f"{name}: session {EXAMPLE_SESSION}, with the bundles annotated in it and their intents", example, index=False)

    print("\n[Our scores]")
    subst_df, compl_df, _ = compute_substitutability_and_complementarity(
        domain.sessions,
        session_col="session ID",
        item_col="item ID",
        return_item_map=False,
        factorize_items=False,
    )

    print("\n[IC]")
    ic_df, _ = compute_IC(
        domain.sessions,
        session_col="session ID",
        item_col="item ID",
        return_item_map=False,
        factorize_items=False,
    )
    # IC > 1: complementarity, IC < 1: substitutability ("alternative"), IC = 1: independent items (not a relation)
    ic_df = ic_df[~np.isclose(ic_df["IC"], 1.0)]
    ic_compl_df = ic_df[ic_df["IC"] > 1]
    ic_subst_df = ic_df[ic_df["IC"] < 1]

    # Predicted pairs: every pair with a positive score for our scores, every co-occurring pair with IC != 1 for the IC
    pred_subst, pred_compl = pairs_from_df(subst_df), pairs_from_df(compl_df)
    pred_ic_subst, pred_ic_compl = pairs_from_df(ic_subst_df), pairs_from_df(ic_compl_df)
    pred_our = pred_subst | pred_compl
    pred_ic = pred_ic_subst | pred_ic_compl

    # Every predicted pair, with its ground-truth flag
    for file_name, table in [
        ("paires_substituabilite_notre_score", pairs_with_groundtruth(domain, subst_df, "substitutability_score")),
        ("paires_complementarite_notre_score", pairs_with_groundtruth(domain, compl_df, "complementarity_score")),
        ("paires_substituabilite_IC", pairs_with_groundtruth(domain, ic_subst_df, "IC", ascending=True)),
        ("paires_complementarite_IC", pairs_with_groundtruth(domain, ic_compl_df, "IC")),
    ]:
        save(table, out_dir / f"{file_name}.csv")
        print(f"Saved {name}/{file_name}.csv: {len(table):,} pairs, {int(table['in_groundtruth'].sum()):,} in the ground truth")

    # False-positive substitutability pairs (highest substitutability score, lowest IC)
    fp_subst_our = false_positive_pairs(domain, subst_df, "substitutability_score")
    fp_subst_ic = false_positive_pairs(domain, ic_subst_df, "IC", ascending=True)
    save(fp_subst_our, out_dir / "faux_positifs_substituabilite_notre_score.csv")
    save(fp_subst_ic, out_dir / "faux_positifs_substituabilite_IC.csv")
    show(f"{name}: top-{TOP_K} false-positive substitutability pairs, our score", fp_subst_our.head(TOP_K), index=False)

    # Top-k false-positive complements of the selected items, our score vs IC
    top_complements = top_false_positive_complements(domain, compl_df, ic_compl_df)
    save(top_complements, out_dir / "top3_complements_faux_positifs.csv")
    show(f"{name}: top-{TOP_K} false-positive complements of the selected items, our score vs IC", top_complements, index=False)

    # Counts quoted in the analysis of the predicted pairs. IC(x, y) = n_xy * |S| / (n_x * n_y) < 1 requires
    # n_x * n_y > |S|: the largest product n_x * n_y is reached by the two most frequent items.
    two_most_frequent = domain.item_support.sort_values(ascending=False).head(2)
    details = {
        "#Sessions": domain.sessions["session ID"].nunique(),
        "#Sessions de l'item le plus fréquent": int(two_most_frequent.iloc[0]),
        "#Sessions du deuxième item le plus fréquent": int(two_most_frequent.iloc[1]),
        "Plus grand produit n_x * n_y": int(two_most_frequent.iloc[0]) * int(two_most_frequent.iloc[1]),
        "Plus petite IC observée": round(float(ic_df["IC"].min()), 4),
        "Mêmes paires de complémentarité pour l'IC et pour notre score": "oui" if pred_compl == pred_ic_compl else "non",
        "#Paires de substituabilité (notre score)": len(pred_subst),
        "#Paires de substituabilité sans co-occurrence dans une session (notre score)": len(pred_subst - set(domain.pair_support)),
        "#Paires de substituabilité de score de complémentarité non nul (notre score)": len(pred_subst & pred_compl),
        "#Faux positifs de substituabilité (notre score)": len(pred_subst - domain.groundtruth),
        "#Faux positifs de substituabilité (IC)": len(pred_ic_subst - domain.groundtruth),
        "#Faux positifs de complémentarité (notre score)": len(pred_compl - domain.groundtruth),
        "#Faux positifs de complémentarité (IC)": len(pred_ic_compl - domain.groundtruth),
    }

    return {
        "statistics": dataset_statistics(domain),
        "precision_recall": [
            precision_recall_row(domain, "IC", pred_ic_compl, pred_ic_subst),
            precision_recall_row(domain, "nos scores", pred_compl, pred_subst),
        ],
        "equivalence": precision_equivalence(domain.groundtruth, pred_ic, pred_our),
        "details": details,
    }


def main() -> None:
    OUT_PATH.mkdir(parents=True, exist_ok=True)
    results = {name: run_domain(raw_name, name) for raw_name, name in DOMAINS.items()}

    statistics = measures_table({name: result["statistics"] for name, result in results.items()})
    save(statistics, OUT_PATH / "statistiques_jeux_de_donnees.csv", index=True)
    show("Statistics of the BundleRec datasets", statistics)

    precision_recall = pd.DataFrame([row for result in results.values() for row in result["precision_recall"]])
    save(precision_recall, OUT_PATH / "precision_rappel.csv")
    show("Precision and recall of the IC and of our scores", precision_recall, index=False)

    equivalence = measures_table({name: result["equivalence"] for name, result in results.items()})
    save(equivalence, OUT_PATH / "equivalence_precisions.csv", index=True)
    show("Equivalence of the precisions of the IC and of our scores (paired bootstrap)", equivalence)

    details = measures_table({name: result["details"] for name, result in results.items()})
    save(details, OUT_PATH / "details_paires_predites.csv", index=True)
    show("Details of the predicted pairs", details)

    print(f"\nSaved: {OUT_PATH.resolve()}")


if __name__ == "__main__":
    main()
