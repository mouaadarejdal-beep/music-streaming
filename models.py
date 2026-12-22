"""Modèles de données partagés par tous les modules."""

from dataclasses import dataclass, field

GENRES = ("Pop", "Rock", "Jazz", "Hip-Hop", "Classical", "Electronic")


@dataclass(slots=True)
class Morceau:
    id: int
    titre: str
    artiste: str
    album: str
    duree: int  # en secondes
    genre: str
    pochette: str = ""  # adresse de l'image (catalogue réel seulement)


@dataclass(slots=True)
class Utilisateur:
    id: int
    pseudo: str
    genres_preferes: list = field(default_factory=list)
    artistes_favoris: list = field(default_factory=list)


@dataclass(slots=True, frozen=True)
class Ecoute:
    utilisateur_id: int
    morceau_id: int
    horodatage: int  # secondes depuis le début de la simulation
