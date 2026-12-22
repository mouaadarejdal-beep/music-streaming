"""Construit data/morceaux.csv : de vrais morceaux avec leur pochette, via l'API publique de Deezer.

Usage : python -m data.importer_deezer [--total 500]

Le CSV est déjà fourni ; ce script ne sert qu'à le régénérer (Internet requis).
Seules les métadonnées et l'adresse des pochettes sont enregistrées, ni image ni son.
Le genre est celui de l'artiste dans la table ci-dessous.
"""

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from data.catalogue_reel import CHEMIN_CSV, COLONNES
from models import GENRES

API = "https://api.deezer.com"
MORCEAUX_PAR_ARTISTE = 6

ARTISTES = {
    "Pop": (
        "Taylor Swift", "Dua Lipa", "Ariana Grande", "Rihanna", "Justin Bieber",
        "Ed Sheeran", "Billie Eilish", "Adele", "Bruno Mars", "Katy Perry",
        "Lady Gaga", "Michael Jackson", "Shakira", "Coldplay", "Stromae", "Angèle",
    ),
    "Rock": (
        "Queen", "The Beatles", "Nirvana", "AC/DC", "Led Zeppelin", "Pink Floyd",
        "The Rolling Stones", "Arctic Monkeys", "Linkin Park", "Red Hot Chili Peppers",
        "Radiohead", "U2", "Muse", "Guns N' Roses", "The Doors", "Oasis",
    ),
    "Jazz": (
        "Miles Davis", "John Coltrane", "Louis Armstrong", "Ella Fitzgerald",
        "Billie Holiday", "Duke Ellington", "Chet Baker", "Nina Simone",
        "Bill Evans", "Dave Brubeck", "Thelonious Monk", "Charles Mingus",
        "Herbie Hancock", "Norah Jones", "Diana Krall", "Stan Getz",
    ),
    "Hip-Hop": (
        "ElGrandeToto", "Drake", "Kendrick Lamar", "Eminem", "Travis Scott",
        "Kanye West", "JAY Z", "2Pac", "Snoop Dogg", "50 Cent", "Booba", "PNL",
        "Ninho", "Nekfeu", "J. Cole", "Stormy",
    ),
    "Classical": (
        "Ludwig van Beethoven", "Wolfgang Amadeus Mozart", "Johann Sebastian Bach",
        "Frédéric Chopin", "Claude Debussy", "Antonio Vivaldi", "Erik Satie",
        "Franz Schubert", "Franz Liszt", "Johannes Brahms", "Maurice Ravel",
        "Pyotr Ilyich Tchaikovsky", "Ludovico Einaudi", "Lang Lang", "Yo-Yo Ma",
        "Hans Zimmer", "Yiruma", "Khatia Buniatishvili", "Hilary Hahn",
        "Andrea Bocelli", "Luciano Pavarotti", "Max Richter",
    ),
    "Electronic": (
        "Daft Punk", "David Guetta", "Calvin Harris", "Avicii", "Justice",
        "The Chemical Brothers", "Deadmau5", "Skrillex", "Kygo", "Martin Garrix",
        "Fred again..", "Disclosure", "Moby", "Kavinsky", "Aphex Twin", "Jean-Michel Jarre",
    ),
}


def appeler(chemin, **params):
    """GET sur l'API, avec reprise si le quota (50 requêtes / 5 s) est dépassé."""
    url = f"{API}/{chemin}?{urllib.parse.urlencode(params)}"
    for essai in range(5):
        time.sleep(0.5 if essai == 0 else 5)  # 6 genres en parallèle : < 10 req/s
        with urllib.request.urlopen(url, timeout=20) as r:
            rep = json.load(r)
        if "error" not in rep:
            return rep["data"]
        if rep["error"].get("code") != 4:
            break
    raise RuntimeError(f"{url} : {rep['error']}")


def trouver_artiste(nom):
    """Renvoie l'artiste portant exactement ce nom et ayant le plus de fans, ou None."""
    exacts = [a for a in appeler("search/artist", q=nom, limit=25)
              if a["name"].casefold() == nom.casefold()]
    return max(exacts, key=lambda a: a["nb_fan"], default=None)


def morceaux_du_genre(genre, quota):
    """Collecte jusqu'à quota lignes CSV (sans id) pour ce genre."""
    lignes, vus = [], set()
    for nom in ARTISTES[genre]:
        artiste = trouver_artiste(nom)
        if artiste is None:
            print(f"  introuvable : {nom}")
            continue
        pris = 0
        for t in appeler(f"artist/{artiste['id']}/top", limit=25):
            cle = (artiste["name"], t["title_short"].casefold())
            pochette = t["album"].get("cover_big")
            # L'artiste doit être l'interprète principal, et la pochette exister.
            if (t["artist"]["id"] != artiste["id"] or cle in vus or not t["duration"]
                    or not pochette or not t["album"].get("md5_image")):
                continue
            vus.add(cle)
            lignes.append({
                "titre": t["title"], "artiste": artiste["name"],
                "album": t["album"]["title"], "duree": t["duration"], "genre": genre,
                "pochette": pochette, "deezer_id": t["id"],
            })
            pris += 1
            if len(lignes) == quota:
                return lignes
            if pris == MORCEAUX_PAR_ARTISTE:
                break
        if pris < MORCEAUX_PAR_ARTISTE:
            print(f"  {nom} : {pris} morceaux seulement")
    return lignes


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--total", type=int, default=500)
    total = p.parse_args().total

    quotas = [total // len(GENRES) + (i < total % len(GENRES)) for i in range(len(GENRES))]
    with ThreadPoolExecutor(len(GENRES)) as pool:
        resultats = list(pool.map(morceaux_du_genre, GENRES, quotas))

    lignes = []
    for genre, quota, obtenus in zip(GENRES, quotas, resultats):
        print(f"{genre} : {len(obtenus)}/{quota}")
        lignes.extend(obtenus)

    with open(CHEMIN_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLONNES, lineterminator="\n")
        w.writeheader()
        for i, ligne in enumerate(lignes):
            w.writerow({"id": i, **ligne})
    print(f"{len(lignes)} morceaux écrits dans {CHEMIN_CSV}")


if __name__ == "__main__":
    main()
