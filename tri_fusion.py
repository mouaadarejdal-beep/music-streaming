def fusionner(gauche, droite, cle="titre", decroissant=False):
    """Fusionne deux listes déjà triées en une seule liste triée."""
    resultat = []
    i = 0
    j = 0

    while i < len(gauche) and j < len(droite):
        val_gauche = gauche[i][cle]
        val_droite = droite[j][cle]

        if isinstance(val_gauche, str):
            val_gauche = val_gauche.lower()
        if isinstance(val_droite, str):
            val_droite = val_droite.lower()

        condition = val_gauche > val_droite if decroissant else val_gauche <= val_droite

        if condition:
            resultat.append(gauche[i])
            i += 1
        else:
            resultat.append(droite[j])
            j += 1

    resultat.extend(gauche[i:])
    resultat.extend(droite[j:])
    return resultat


def tri_fusion(morceaux, cle="titre", decroissant=False):
    """Trie une liste de morceaux avec l'algorithme du tri fusion (O(n log n))."""
    if len(morceaux) <= 1:
        return morceaux[:]

    milieu = len(morceaux) // 2
    gauche_triee = tri_fusion(morceaux[:milieu], cle=cle, decroissant=decroissant)
    droite_triee = tri_fusion(morceaux[milieu:], cle=cle, decroissant=decroissant)

    return fusionner(gauche_triee, droite_triee, cle=cle, decroissant=decroissant)


if __name__ == "__main__":
    from catalogue import generer_catalogue

    catalogue_test = generer_catalogue(20)
    tries_par_titre = tri_fusion(catalogue_test, cle="titre")

    for m in tries_par_titre[:8]:
        print(f"{m['titre']} — {m['artiste']} ({m['duree']}s)")