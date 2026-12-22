"""Fusion des classements de plusieurs serveurs."""

from catalog.sorting import fusionner


def fusionner_classements(classements, cle="duree", decroissant=True):
    """Fusionne k classements déjà triés en un classement global.

    Fusions deux à deux en arbre (comme le tri fusion) : O(n log k) au lieu
    de O(n·k) pour une fusion séquentielle.
    """
    if not classements:
        return []

    courants = [list(c) for c in classements]
    while len(courants) > 1:
        suivants = []
        for i in range(0, len(courants) - 1, 2):
            suivants.append(fusionner(courants[i], courants[i + 1], cle=cle, decroissant=decroissant))
        if len(courants) % 2 == 1:
            suivants.append(courants[-1])
        courants = suivants
    return courants[0]
