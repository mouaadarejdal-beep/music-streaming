"""Recherche naïve dans le catalogue."""


def recherche_naive(catalogue, artiste_recherche):
    """Parcourt tout le catalogue pour trouver les morceaux de l'artiste. O(n)."""
    cible = artiste_recherche.lower()
    resultats = []
    for morceau in catalogue:
        if morceau.artiste.lower() == cible:
            resultats.append(morceau)
    return resultats


def recherche_titre(catalogue, fragment):
    """Morceaux dont le titre contient le fragment (insensible à la casse). O(n)."""
    fragment = fragment.lower()
    return [m for m in catalogue if fragment in m.titre.lower()]
