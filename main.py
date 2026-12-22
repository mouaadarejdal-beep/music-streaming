"""Démonstration de bout en bout du projet Music Streaming.

Usage : python main.py [--reel | --morceaux N] [--utilisateurs U] [--seed S]
"""

import argparse
import time

from catalog.bst import construire_abr
from catalog.merge_servers import fusionner_classements
from catalog.search import recherche_naive
from catalog.sorting import tri_fusion
from data.catalogue_reel import charger_catalogue
from data.generator import (
    generer_catalogue,
    generer_historique,
    generer_utilisateurs,
    genre_principal_par_artiste,
)
from player.lecteur import Lecteur
from recommendation.dynamic import playlist_optimale
from recommendation.greedy import playlist_gloutonne
from recommendation.recommend import MoteurRecommandation


def titre(texte):
    print(f"\n=== {texte} " + "=" * max(0, 60 - len(texte)))


def fmt(m):
    return f"#{m.id} « {m.titre} » — {m.artiste} ({m.duree // 60}:{m.duree % 60:02d}, {m.genre})"


def chrono(f, *args, **kwargs):
    t0 = time.perf_counter()
    r = f(*args, **kwargs)
    return r, (time.perf_counter() - t0) * 1000


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--morceaux", type=int, default=50_000)
    p.add_argument("--reel", action="store_true", help="vrais morceaux de data/morceaux.csv")
    p.add_argument("--utilisateurs", type=int, default=500)
    p.add_argument("--ecoutes", type=int, default=60, help="écoutes par utilisateur")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    titre("Données")
    if args.reel:
        catalogue, ms = chrono(charger_catalogue)
    else:
        catalogue, ms = chrono(generer_catalogue, args.morceaux, seed=args.seed)
    utilisateurs = generer_utilisateurs(args.utilisateurs, catalogue, seed=args.seed + 1)
    historique = generer_historique(utilisateurs, catalogue, args.ecoutes, seed=args.seed + 2)
    nb_artistes = len({m.artiste for m in catalogue})
    print(f"{len(catalogue)} morceaux, {nb_artistes} artistes chargés en {ms:.0f} ms")
    print(f"{len(utilisateurs)} utilisateurs, {len(historique)} écoutes")

    # --- Piste 1 ----------------------------------------------------
    titre("Piste 1 — Recherche")
    artiste = catalogue[len(catalogue) // 2].artiste
    naif, t_naif = chrono(recherche_naive, catalogue, artiste)
    abr, t_abr_build = chrono(construire_abr, catalogue)
    trouve, t_abr = chrono(abr.rechercher_artiste, artiste)
    print(f"Recherche de « {artiste} » : {len(naif)} morceaux")
    print(f"  naïve : {t_naif:.3f} ms | ABR : {t_abr:.4f} ms (construction {t_abr_build:.0f} ms, hauteur {abr.hauteur()})")
    entre = abr.lister_entre_lettres("B", "D")
    print(f"Artistes de B à D : {len(entre)}, par exemple {entre[:5]}")

    titre("Piste 1 — Tri et fusion multi-serveurs")
    echantillon = catalogue[:3000]
    serveurs = [tri_fusion(echantillon[i::3], cle="duree", decroissant=True) for i in range(3)]
    global_ = fusionner_classements(serveurs, cle="duree", decroissant=True)
    print(f"3 serveurs de {len(serveurs[0])} morceaux fusionnés : {len(global_)} morceaux, le plus long :")
    print("  " + fmt(global_[0]))

    # --- Piste 2 ----------------------------------------------------
    titre("Piste 2 — Lecteur")
    u = utilisateurs[0]
    lecteur = Lecteur()
    fav = lecteur.creer_playlist("Favoris", [m for m in catalogue[:2000] if m.artiste in u.artistes_favoris][:5])
    if len(fav) < 3:
        fav = lecteur.creer_playlist("Favoris", catalogue[:5])
    fav.deplacer(fav[len(fav) - 1].id, 0)
    print(f"Playlist « {fav.nom} » ({len(fav)} morceaux, {fav.duree_totale() // 60} min)")
    lecteur.charger_playlist(fav)
    lecteur.jouer_ensuite(catalogue[-1], priorite=5)
    print("Lecture :")
    for _ in range(3):
        print("  ▶ " + fmt(lecteur.suivant()))
    print("  ◀ précédent : " + fmt(lecteur.precedent()))
    print(f"  file restante : {len(lecteur.file)}, historique : {len(lecteur.historique)}")

    # --- Piste 3 ----------------------------------------------------
    titre("Piste 3 — Top 10 des morceaux les plus écoutés")
    moteur, t_moteur = chrono(MoteurRecommandation, catalogue, historique)
    for rang, (m, nb) in enumerate(moteur.top_morceaux(10), 1):
        print(f"{rang:>2}. {nb:>3} écoutes  {fmt(m)}")
    print(f"(moteur construit en {t_moteur:.0f} ms, graphe : {moteur.graphe.nb_sommets()} artistes, "
          f"{moteur.graphe.nb_aretes()} arêtes)")

    titre("Piste 3 — Playlist de 60 minutes : glouton contre DP")
    candidats = [m for m, _ in moteur.top_morceaux(120)]
    popularite = lambda m: moteur.ecoutes.get(m.id, 0)
    (pg, dg, sg), tg = chrono(playlist_gloutonne, candidats, 3600, popularite)
    (pd, dd, sd), td = chrono(playlist_optimale, candidats, 3600, popularite)
    print(f"Glouton : {len(pg)} morceaux, {dg} s, popularité {sg}  ({tg:.1f} ms)")
    print(f"DP      : {len(pd)} morceaux, {dd} s, popularité {sd}  ({td:.1f} ms)")
    (_, dg2, _), _ = chrono(playlist_gloutonne, candidats, 3600)
    (_, dd2, _), _ = chrono(playlist_optimale, candidats, 3600)
    print(f"Remplissage seul : glouton {dg2} s, DP {dd2} s (cible 3600 s)")

    titre(f"Piste 3 — Recommandations pour {u.pseudo}")
    print(f"Genres : {', '.join(u.genres_preferes)} | favoris : {', '.join(u.artistes_favoris)}")
    for m in moteur.recommander_morceaux(u.id, k=5):
        print("  • " + fmt(m))
    fav_artiste = u.artistes_favoris[0]
    print(f"Artistes proches de {fav_artiste} : {moteur.artistes_similaires(fav_artiste, 5)}")

    autre = utilisateurs[-1].artistes_favoris[0]
    dist, chemin = moteur.chemin_entre_artistes(fav_artiste, autre)
    print(f"Chemin {fav_artiste} → {autre} : {' → '.join(chemin) or 'aucun'} (coût {dist:.3f})")

    titre("Piste 3 — Communautés d'artistes")
    genre_de = genre_principal_par_artiste(catalogue)
    comms, t_comm = chrono(moteur.communautes)
    print(f"Propagation d'étiquettes : {len(comms)} communautés ({t_comm:.0f} ms)")
    for comm in comms[:8]:
        genres = [genre_de[a] for a in comm]
        dominant = max(set(genres), key=genres.count)
        part = genres.count(dominant) / len(genres)
        print(f"  {len(comm):>5} artistes, {part:.0%} en {dominant} — ex. {', '.join(comm[:3])}")
    comps = moteur.composantes(seuil=3)
    print(f"À comparer : composantes connexes (poids ≥ 3) : {len(comps)} groupes, "
          f"tailles max {[len(c) for c in comps[:5]]}")


if __name__ == "__main__":
    main()
