"""Génération de données synthétiques reproductibles."""

import random

from models import GENRES, Ecoute, Morceau, Utilisateur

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


def genre_principal_par_artiste(catalogue):
    """Associe chaque artiste au genre le plus fréquent parmi ses morceaux. O(n)."""
    comptes = {}
    for m in catalogue:
        par_genre = comptes.setdefault(m.artiste, {})
        par_genre[m.genre] = par_genre.get(m.genre, 0) + 1
    return {a: max(g, key=g.get) for a, g in comptes.items()}


def generer_utilisateurs(n, catalogue, seed=None):
    """Crée n utilisateurs avec 1 ou 2 genres préférés et 3 à 8 artistes favoris dans ces genres."""
    rng = _rng(seed)
    artistes_par_genre = {g: [] for g in GENRES}
    for artiste, genre in sorted(genre_principal_par_artiste(catalogue).items()):
        artistes_par_genre[genre].append(artiste)

    utilisateurs = []
    for i in range(n):
        genres = rng.sample(GENRES, rng.choice((1, 1, 2)))
        candidats = [a for g in genres for a in artistes_par_genre[g]]
        nb_favoris = min(len(candidats), rng.randint(3, 8))
        utilisateurs.append(
            Utilisateur(
                id=i,
                pseudo=f"user{i:05d}",
                genres_preferes=genres,
                artistes_favoris=rng.sample(candidats, nb_favoris),
            )
        )
    return utilisateurs


def generer_historique(utilisateurs, catalogue, ecoutes_par_utilisateur=50, seed=None):
    """Génère les écoutes : 70 % vers les artistes favoris, 30 % dans les genres préférés.

    Dans chaque groupe, le tirage favorise les premiers morceaux (popularité
    simulée). Les horodatages sont croissants pour chaque utilisateur. O(n + U·E).
    """
    rng = _rng(seed)
    par_artiste = {}
    par_genre = {g: [] for g in GENRES}
    for m in catalogue:
        par_artiste.setdefault(m.artiste, []).append(m.id)
        par_genre[m.genre].append(m.id)

    def tirer(ids):
        return ids[int(len(ids) * rng.random() ** 2)]

    historique = []
    for u in utilisateurs:
        horloge = rng.randint(0, 86_400)
        for _ in range(ecoutes_par_utilisateur):
            if u.artistes_favoris and rng.random() < 0.7:
                ids = par_artiste[rng.choice(u.artistes_favoris)]
            else:
                ids = par_genre[rng.choice(u.genres_preferes)] or [m.id for m in catalogue]
            horloge += rng.randint(60, 900)
            historique.append(Ecoute(utilisateur_id=u.id, morceau_id=tirer(ids), horodatage=horloge))
    return historique
