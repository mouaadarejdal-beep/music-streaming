"""Construction gloutonne d'une playlist sous contrainte de durée."""

from catalog.sorting import tri_fusion


def playlist_gloutonne(candidats, duree_max=3600, score=None):
    """Remplit une playlist d'au plus duree_max secondes. O(n log n).

    - Avec `score` (fonction morceau -> nombre) : prend les morceaux par
      score / durée décroissant tant qu'ils rentrent.
    - Sans `score` : cherche à remplir le temps, les plus longs d'abord
      (First Fit Decreasing).

    Il s'agit d'une heuristique, sans garantie d'optimalité (voir dynamic.py).
    Renvoie (morceaux choisis, durée totale, score total).
    """
    if score is None:
        ordre = tri_fusion(candidats, cle="duree", decroissant=True)
    else:
        ordre = tri_fusion(candidats, cle=lambda m: score(m) / m.duree, decroissant=True)

    choix = []
    duree = 0
    for m in ordre:
        if duree + m.duree <= duree_max:
            choix.append(m)
            duree += m.duree
    total = sum(score(m) for m in choix) if score else duree
    return choix, duree, total
