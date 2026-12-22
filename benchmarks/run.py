"""Benchmarks comparés des algorithmes du projet.

Usage : python -m benchmarks.run [--max 1000000] [--repetitions 5]
"""

import argparse
import random
import time

from catalog.bst import construire_abr
from catalog.search import recherche_naive
from catalog.sorting import tri_fusion
from data.generator import generer_catalogue
from player.hash_table import TableHachage
from player.heap import top_k
from recommendation.dynamic import playlist_optimale
from recommendation.greedy import playlist_gloutonne

TAILLES = (1_000, 10_000, 100_000, 1_000_000)


def mesurer(f, repetitions=3):
    """Temps moyen d'un appel en ms, et le dernier résultat."""
    total = 0.0
    for _ in range(repetitions):
        t0 = time.perf_counter()
        r = f()
        total += time.perf_counter() - t0
    return total / repetitions * 1000, r


def entete(titre, colonnes):
    print(f"\n## {titre}\n", flush=True)
    print("| " + " | ".join(colonnes) + " |")
    print("|" + "|".join("---:" for _ in colonnes) + "|")


def ligne(*valeurs):
    print("| " + " | ".join(v if isinstance(v, str) else f"{v:,.3f}" for v in valeurs) + " |", flush=True)


def bench_recherche(catalogues, rep):
    entete("1. Recherche par artiste (µs par recherche ; construction en ms)",
           ["n", "naïve", "ABR aléatoire", "hauteur", "ABR trié", "hauteur trié", "construction ABR (ms)"])
    for n, cat in catalogues.items():
        rng = random.Random(n)
        cibles = [cat[rng.randrange(n)].artiste for _ in range(20)]
        t_naif, _ = mesurer(lambda: [recherche_naive(cat, c) for c in cibles], 1)
        t_build, abr = mesurer(lambda: construire_abr(cat), 1)
        t_abr, _ = mesurer(lambda: [abr.rechercher_artiste(c) for c in cibles], rep)
        if n <= 10_000:
            # Insérer un catalogue déjà trié donne un arbre dégénéré (une liste) :
            # sa construction coûte O(n · nb_artistes), d'où la limite de taille.
            trie = sorted(cat, key=lambda m: m.artiste.lower())
            abr_trie = construire_abr(trie)
            t_trie, _ = mesurer(lambda: [abr_trie.rechercher_artiste(c) for c in cibles], rep)
            t_trie, h_trie = t_trie / 20 * 1000, str(abr_trie.hauteur())
        else:
            t_trie, h_trie = "—", "—"
        ligne(f"{n:,}", t_naif / 20 * 1000, t_abr / 20 * 1000, str(abr.hauteur()), t_trie, h_trie, t_build)


def bench_tri(catalogues, rep):
    entete("2. Tri par titre (ms)", ["n", "tri_fusion", "sorted (référence)"])
    for n, cat in catalogues.items():
        r = 1 if n >= 100_000 else rep
        t_fusion, _ = mesurer(lambda: tri_fusion(cat, "titre"), r)
        t_sorted, _ = mesurer(lambda: sorted(cat, key=lambda m: m.titre.lower()), r)
        ligne(f"{n:,}", t_fusion, t_sorted)


def bench_top10(catalogues, rep):
    entete("3. Top 10 des plus longs (ms)", ["n", "top_k (tas, O(n log k))", "tri_fusion complet"])
    for n, cat in catalogues.items():
        r = 1 if n >= 100_000 else rep
        t_tas, a = mesurer(lambda: top_k(cat, 10, cle=lambda m: m.duree), r)
        t_tri, b = mesurer(lambda: tri_fusion(cat, "duree", decroissant=True)[:10], 1)
        assert [m.duree for m in a] == [m.duree for m in b]
        ligne(f"{n:,}", t_tas, t_tri)


def bench_hachage(catalogues, rep):
    entete("4. Recherche de 1 000 morceaux par id (ms)",
           ["n", "construction table", "TableHachage", "parcours de liste"])
    for n, cat in catalogues.items():
        if n > 100_000:
            continue  # construire 1M entrées en Python pur prend trop de temps pour un bench rapide
        rng = random.Random(n)
        ids = [rng.randrange(n) for _ in range(1000)]
        t_build, table = mesurer(lambda: _indexer(cat), 1)
        t_table, _ = mesurer(lambda: [table[i] for i in ids], rep)
        petits = ids[:20]  # le parcours linéaire est trop lent pour 1 000 recherches
        t_liste, _ = mesurer(lambda: [next(m for m in cat if m.id == i) for i in petits], 1)
        ligne(f"{n:,}", t_build, t_table, t_liste * 1000 / len(petits))


def _indexer(cat):
    t = TableHachage(capacite=2 * len(cat))
    for m in cat:
        t[m.id] = m
    return t


def bench_playlist(rep):
    entete("5. Playlist de 60 min : glouton contre DP", ["candidats", "glouton ms", "glouton s",
                                                      "DP ms", "DP s", "DP pas=10 ms", "DP pas=10 s"])
    cat = generer_catalogue(5000, seed=99)
    for n in (50, 200, 1000):
        cands = cat[:n]
        tg, (_, dg, _) = mesurer(lambda: playlist_gloutonne(cands, 3600), rep)
        td, (_, dd, _) = mesurer(lambda: playlist_optimale(cands, 3600), 1)
        tp, (_, dp, _) = mesurer(lambda: playlist_optimale(cands, 3600, pas=10), 1)
        ligne(str(n), tg, str(dg), td, str(dd), tp, str(dp))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--max", type=int, default=100_000, help="taille maximale du catalogue")
    p.add_argument("--repetitions", type=int, default=3)
    args = p.parse_args()

    print("# Benchmarks — Music Streaming")
    catalogues = {}
    for n in TAILLES:
        if n <= args.max:
            t, catalogues[n] = mesurer(lambda: generer_catalogue(n, seed=n), 1)
            print(f"- catalogue de {n:,} morceaux généré en {t:,.0f} ms")

    bench_recherche(catalogues, args.repetitions)
    bench_tri(catalogues, args.repetitions)
    bench_top10(catalogues, args.repetitions)
    bench_hachage(catalogues, args.repetitions)
    bench_playlist(args.repetitions)


if __name__ == "__main__":
    main()
