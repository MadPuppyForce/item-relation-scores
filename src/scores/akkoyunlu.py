# -*- coding: utf-8 -*-
# Author: Marie Griffon
# Date: 2026

__author__ = "Marie Griffon"

import itertools
from collections import defaultdict
from typing import Dict, List, Tuple

import networkx as nx
import pandas as pd


def build_session_graph(sessions: List[frozenset]) -> nx.Graph:
    """
    Graph G of Akkoyunlu et al. (2017): one node per distinct session, one edge between two sessions
    that differ by at most one item (|s1 \\ s2| <= 1 and |s2 \\ s1| <= 1).

    To avoid comparing every pair of sessions, each session s is indexed under its own key and under
    each of its subsets of size |s| - 1. Two sessions that differ by at most one item share one of
    these keys: either one is the other plus one item, or they have the same size and differ by the
    swap of one item. Only the sessions sharing a key are compared.

    Nodes are the positions of the sessions in `sessions`.
    """
    index = defaultdict(set)  # key (set of items) -> positions of the sessions indexed under this key
    for position, session in enumerate(sessions):
        index[session].add(position)
        for item in session:
            index[session - {item}].add(position)

    graph = nx.Graph()
    graph.add_nodes_from(range(len(sessions)))
    for candidates in index.values():
        if len(candidates) < 2:
            continue
        for i, j in itertools.combinations(sorted(candidates), 2):
            if graph.has_edge(i, j):
                continue
            if len(sessions[i] - sessions[j]) <= 1 and len(sessions[j] - sessions[i]) <= 1:
                graph.add_edge(i, j)
    return graph


def find_substitutable_cliques(graph: nx.Graph, sessions: List[frozenset]) -> Tuple[List[Tuple[frozenset, frozenset]], int]:
    """
    Enumerate the maximal cliques of the session graph (Bron-Kerbosch, `networkx.find_cliques`) and
    keep the substitutable ones: the cliques whose context (the intersection of their sessions) has
    exactly one item less than their largest session.

    Returns the list of (context, substitutable set) of the substitutable cliques, and the total
    number of maximal cliques. The substitutable set gathers the items of s \\ context for every
    session s of the clique.
    """
    substitutable_cliques = []
    n_maximal_cliques = 0
    for clique in nx.find_cliques(graph):
        n_maximal_cliques += 1
        members = [sessions[i] for i in clique]
        context = frozenset.intersection(*members)
        if max(len(session) for session in members) - len(context) != 1:
            continue
        substitutable_set = frozenset(item for session in members for item in session - context)
        substitutable_cliques.append((context, substitutable_set))
    return substitutable_cliques, n_maximal_cliques


def compute_akkoyunlu_substitutability(
    out_df: pd.DataFrame,
    session_col: str = "session_id",
    item_col: str = "item_id",
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """
    Substitutability score of Akkoyunlu et al. (2017), "Investigating substitutability of food items
    in consumption data", HealthRecSys'17.

    Definitions:
        The sessions made of the same items are merged into one node of the session graph G, whose
        edges link the sessions that differ by at most one item. Each substitutable clique of G gives
        a context c (the intersection of its sessions) and a substitutable set Sub_c (the items that
        complete c into a session of the clique).

        For each item x, C_x = { c : x in Sub_c } is the set of contexts in which x is substitutable.

        For a pair (x, y):
            |C_x ∩ C_y|  number of contexts in which both x and y are substitutable
            |A_{x:y}|    = |{ c in C_x : y in c }|  (contexts of x in which y appears)

        Substitutability score:
            f(x, y) = |C_x ∩ C_y| / ( |C_x ∪ C_y| + |A_{x:y}| + |A_{y:x}| )

    Parameters
    ----------
    out_df : DataFrame with [session_col, item_col]
    session_col : column name for sessions
    item_col    : column name for items

    Returns
    -------
    substitutability_df : DataFrame with columns
      ['item_x','item_y','substitutability_score'], one row per pair of items sharing at least one
      context (the other pairs have a null score), sorted by decreasing score

    graph_stats : dict with the number of sessions, the number of nodes and edges of the session
      graph, and the number of maximal and substitutable cliques
    """
    df = out_df[[session_col, item_col]].dropna()

    # 1) Distinct sessions, in a fixed order so that two runs enumerate the cliques in the same order
    session_sets = df.groupby(session_col)[item_col].apply(frozenset)
    n_sessions = len(session_sets)
    print(f"Processing {n_sessions:,} sessions...")
    sessions = sorted(set(session_sets), key=lambda session: sorted(session))

    # 2) Session graph
    graph = build_session_graph(sessions)
    print(f"Session graph: {graph.number_of_nodes():,} nodes, {graph.number_of_edges():,} edges")

    # 3) Substitutable cliques
    substitutable_cliques, n_maximal_cliques = find_substitutable_cliques(graph, sessions)
    print(f"Maximal cliques: {n_maximal_cliques:,}, of which substitutable: {len(substitutable_cliques):,}")

    # 4) C_x for each item x, and for each context the items that are substitutable in it
    item_contexts = defaultdict(set)        # x -> C_x
    context_substitutes = defaultdict(set)  # c -> { x : c in C_x }
    for context, substitutable_set in substitutable_cliques:
        context_substitutes[context] |= substitutable_set
        for x in substitutable_set:
            item_contexts[x].add(context)

    # 5) |C_x ∩ C_y|, stored with x < y
    cardi_inter = defaultdict(int)
    for substitutes in context_substitutes.values():
        for x, y in itertools.combinations(sorted(substitutes), 2):
            cardi_inter[(x, y)] += 1

    # 6) |A_{x:y}|, directed
    cardi_assoc = defaultdict(int)
    for x, contexts in item_contexts.items():
        for context in contexts:
            for y in context:
                cardi_assoc[(x, y)] += 1

    # 7) f(x, y) = inter / (union + assoc_xy + assoc_yx) for every pair sharing at least one context
    rows = []
    for (x, y), cardi_inter_cx_cy in cardi_inter.items():
        cardi_union_cx_cy = len(item_contexts[x]) + len(item_contexts[y]) - cardi_inter_cx_cy
        denom = cardi_union_cx_cy + cardi_assoc.get((x, y), 0) + cardi_assoc.get((y, x), 0)
        rows.append((x, y, cardi_inter_cx_cy / denom))

    substitutability_df = (
        pd.DataFrame(rows, columns=["item_x", "item_y", "substitutability_score"])
        .sort_values(["substitutability_score", "item_x", "item_y"], ascending=[False, True, True])
        .reset_index(drop=True)
    )
    print(f"Computing scores: {len(substitutability_df):,} substitutability pairs")

    graph_stats = {
        "n_sessions": n_sessions,
        "n_nodes": graph.number_of_nodes(),
        "n_edges": graph.number_of_edges(),
        "n_maximal_cliques": n_maximal_cliques,
        "n_substitutable_cliques": len(substitutable_cliques),
    }
    return substitutability_df, graph_stats
