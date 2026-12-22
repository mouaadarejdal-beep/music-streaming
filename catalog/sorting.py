"""Tri fusion (merge sort) des morceaux."""


def _valeur(morceau, cle):
    """cle est un nom d'attribut ou une fonction ; les chaînes sont comparées sans casse."""
    valeur = cle(morceau) if callable(cle) else getattr(morceau, cle)
    return valeur.lower() if isinstance(valeur, str) else valeur


def fusionner(gauche, droite, cle="titre", decroissant=False):
    """Fusionne deux listes déjà triées en une seule liste triée, stable. O(n + m)."""
    resultat = []
    i = 0
    j = 0

    while i < len(gauche) and j < len(droite):
        val_gauche = _valeur(gauche[i], cle)
        val_droite = _valeur(droite[j], cle)

        # Le <= / >= garantit la stabilité : à égalité, l'élément de gauche passe en premier.
        prendre_gauche = val_gauche >= val_droite if decroissant else val_gauche <= val_droite

        if prendre_gauche:
            resultat.append(gauche[i])
            i += 1
        else:
            resultat.append(droite[j])
            j += 1

    resultat.extend(gauche[i:])
    resultat.extend(droite[j:])
    return resultat


def tri_fusion(morceaux, cle="titre", decroissant=False):
    """Trie une liste de morceaux par tri fusion. O(n log n), stable, ne modifie pas l'entrée."""
    if len(morceaux) <= 1:
        return morceaux[:]

    milieu = len(morceaux) // 2
    gauche_triee = tri_fusion(morceaux[:milieu], cle=cle, decroissant=decroissant)
    droite_triee = tri_fusion(morceaux[milieu:], cle=cle, decroissant=decroissant)

    return fusionner(gauche_triee, droite_triee, cle=cle, decroissant=decroissant)
