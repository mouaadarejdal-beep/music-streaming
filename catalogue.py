import random
import time

GENRES = ["Pop", "Rock", "Jazz", "Hip-Hop", "Classical", "Electronic"]


def generer_catalogue(n):
    """Crée une liste de n morceaux fictifs."""
    catalogue = []
    for i in range(n):
        morceau = {
            "titre": f"Titre {i}",
            "artiste": f"Artiste {random.randint(1, 500)}",
            "album": f"Album {random.randint(1, 100)}",
            "duree": random.randint(120, 360),
            "genre": random.choice(GENRES),
        }
        catalogue.append(morceau)
    return catalogue


def recherche_naive(catalogue, artiste_recherche):
    """Parcourt tout le catalogue un par un pour trouver les morceaux de l'artiste."""
    resultats = []
    for morceau in catalogue:
        if morceau["artiste"] == artiste_recherche:
            resultats.append(morceau)
    return resultats


if __name__ == "__main__":
    for taille in [1_000, 10_000, 100_000]:
        catalogue = generer_catalogue(taille)

        debut = time.perf_counter()
        trouves = recherche_naive(catalogue, "Artiste 42")
        fin = time.perf_counter()

        temps_ms = (fin - debut) * 1000
        print(f"Taille: {taille:>7} | Trouvés: {len(trouves):>3} | Temps: {temps_ms:.3f} ms")