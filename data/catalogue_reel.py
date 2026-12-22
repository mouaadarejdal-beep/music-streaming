"""Chargement du petit catalogue réel (500 morceaux avec pochette)."""

import csv
from pathlib import Path

from models import Morceau

CHEMIN_CSV = Path(__file__).with_name("morceaux.csv")
DOSSIER_POCHETTES = Path(__file__).with_name("pochettes")
COLONNES = ("id", "titre", "artiste", "album", "duree", "genre", "pochette", "deezer_id")


def fichier_pochette(url):
    """Chemin local d'une pochette, nommé d'après son empreinte dans l'URL. O(1)."""
    return DOSSIER_POCHETTES / f"{url.split('/')[-2]}.jpg"


def source_pochette(morceau):
    """Fichier local de la pochette s'il existe, sinon son URL ("" si aucune). O(1)."""
    if not morceau.pochette:
        return ""
    fichier = fichier_pochette(morceau.pochette)
    return str(fichier) if fichier.exists() else morceau.pochette


def charger_catalogue(chemin=CHEMIN_CSV):
    """Lit le CSV et renvoie la liste des morceaux (id = indice). O(n)."""
    with open(chemin, encoding="utf-8", newline="") as f:
        return [
            Morceau(
                id=int(l["id"]),
                titre=l["titre"],
                artiste=l["artiste"],
                album=l["album"],
                duree=int(l["duree"]),
                genre=l["genre"],
                pochette=l["pochette"],
            )
            for l in csv.DictReader(f)
        ]
