from tri_fusion import fusionner


def fusionner_classements(classements, cle="duree", decroissant=True):
    """Fusionne une liste de classements déjà triés en un seul classement global."""
    if not classements:
        return []

    global_trie = fusionner([], classements[0], cle=cle, decroissant=decroissant)

    for classement_serveur in classements[1:]:
        global_trie = fusionner(
            global_trie,
            classement_serveur,
            cle=cle,
            decroissant=decroissant,
        )

    return global_trie


if __name__ == "__main__":
    from catalogue import generer_catalogue
    from tri_fusion import tri_fusion

    lot = generer_catalogue(30)

    serveur_1 = tri_fusion(lot[0:10], cle="duree", decroissant=True)
    serveur_2 = tri_fusion(lot[10:20], cle="duree", decroissant=True)
    serveur_3 = tri_fusion(lot[20:30], cle="duree", decroissant=True)

    classement_global = fusionner_classements(
        [serveur_1, serveur_2, serveur_3],
        cle="duree",
        decroissant=True,
    )

    print(f"Total morceaux fusionnés : {len(classement_global)}")
    for m in classement_global[:8]:
        print(f"{m['duree']}s — {m['titre']} ({m['artiste']})")