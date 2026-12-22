"""Génération de données synthétiques reproductibles."""

import random

from models import GENRES, Morceau

_SYLLABES = (
    "a", "an", "be", "ca", "da", "el", "fa", "go", "hu", "is", "ja", "ka",
    "lo", "mi", "no", "or", "pa", "qui", "ra", "so", "ti", "ul", "va", "wo",
    "xe", "yo", "za", "ri", "ne", "lu",
)
_MOTS_TITRE = (
    "Nuit", "Soleil", "Coeur", "Route", "Ville", "Ocean", "Reve", "Feu",
    "Ombre", "Lumiere", "Pluie", "Etoile", "Silence", "Danse", "Vent", "Echo",
)
_ADJ_TITRE = (
    "Bleue", "Perdue", "Electrique", "Douce", "Sauvage", "Infinie",
    "Lointaine", "Brulante", "Calme", "Secrete", "Neon", "Doree",
)


def _rng(seed):
    return seed if isinstance(seed, random.Random) else random.Random(seed)


def generer_artistes(n, rng):
    """Renvoie n couples (nom unique, genre principal). Noms construits par syllabes."""
    noms = set()
    artistes = []
    while len(artistes) < n:
        nb = rng.randint(2, 4)
        nom = "".join(rng.choice(_SYLLABES) for _ in range(nb)).capitalize()
        if nom in noms:
            continue
        noms.add(nom)
        artistes.append((nom, rng.choice(GENRES)))
    return artistes


def generer_catalogue(n, nb_artistes=None, seed=None):
    """Crée n morceaux fictifs (id = indice). O(n).

    Chaque artiste a un genre principal ; 85 % de ses morceaux y appartiennent.
    """
    rng = _rng(seed)
    if nb_artistes is None:
        nb_artistes = max(10, min(n // 20, 50_000))
    artistes = generer_artistes(nb_artistes, rng)

    catalogue = []
    for i in range(n):
        nom, genre_principal = artistes[rng.randrange(nb_artistes)]
        genre = genre_principal if rng.random() < 0.85 else rng.choice(GENRES)
        titre = f"{rng.choice(_MOTS_TITRE)} {rng.choice(_ADJ_TITRE)}"
        catalogue.append(
            Morceau(
                id=i,
                titre=titre,
                artiste=nom,
                album=f"{nom} Vol. {rng.randint(1, 5)}",
                duree=rng.randint(120, 360),
                genre=genre,
            )
        )
    return catalogue
