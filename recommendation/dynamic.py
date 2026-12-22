"""Playlist optimale de durée bornée par programmation dynamique (sac à dos 0/1)."""


def playlist_optimale(candidats, duree_max=3600, score=None, pas=1):
    """Choisit le sous-ensemble de morceaux de durée ≤ duree_max qui maximise le score.

    - Sans `score` : maximise la durée remplie (somme de sous-ensemble).
    - `pas` (secondes) discrétise les durées pour accélérer : chaque durée est
      arrondie au pas supérieur, ce qui garantit que le résultat reste ≤ duree_max.

    Temps et mémoire O(n · duree_max / pas). Optimal quand pas = 1.
    Renvoie (morceaux choisis dans l'ordre d'entrée, durée totale, score total).
    """
    capacite = duree_max // pas
    poids = [-(-m.duree // pas) for m in candidats]  # arrondi supérieur
    valeurs = [score(m) if score else m.duree for m in candidats]

    # meilleur[c] : meilleur score avec une capacité c en n'utilisant que les i premiers morceaux.
    meilleur = [0] * (capacite + 1)
    # pris[i][c] = 1 si le morceau i est pris dans la solution optimale de capacité c.
    pris = []
    for i in range(len(candidats)):
        w, v = poids[i], valeurs[i]
        ligne = bytearray(capacite + 1)
        for c in range(capacite, w - 1, -1):
            avec = meilleur[c - w] + v
            if avec > meilleur[c]:
                meilleur[c] = avec
                ligne[c] = 1
        pris.append(ligne)

    # Reconstruction en remontant la table.
    choix = []
    c = capacite
    for i in range(len(candidats) - 1, -1, -1):
        if pris[i][c]:
            choix.append(candidats[i])
            c -= poids[i]
    choix.reverse()

    duree = sum(m.duree for m in choix)
    total = sum(score(m) for m in choix) if score else duree
    return choix, duree, total
