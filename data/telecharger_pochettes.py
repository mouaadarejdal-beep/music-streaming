"""Télécharge les pochettes du catalogue réel dans data/pochettes/ (usage hors ligne).

Usage : python -m data.telecharger_pochettes

Les images déjà présentes sont ignorées : on peut relancer après une coupure.
Le dossier n'est pas versionné, car les pochettes sont protégées par le droit d'auteur.
"""

import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from data.catalogue_reel import DOSSIER_POCHETTES, charger_catalogue, fichier_pochette


def telecharger(url):
    """Enregistre une pochette. Renvoie None si tout va bien, sinon l'erreur."""
    cible = fichier_pochette(url)
    if cible.exists():
        return None
    erreur = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                image = r.read()
            if not (image.startswith(b"\xff\xd8\xff") and image.endswith(b"\xff\xd9")):
                raise ValueError("image JPEG invalide ou incomplète")
            # Écriture puis renommage : jamais d'image à moitié écrite.
            temporaire = cible.with_suffix(".tmp")
            temporaire.write_bytes(image)
            temporaire.replace(cible)
            return None
        except (OSError, ValueError) as e:
            erreur = e
    return f"{url} : {erreur!r}"


def main():
    DOSSIER_POCHETTES.mkdir(exist_ok=True)
    urls = sorted({m.pochette for m in charger_catalogue()})
    with ThreadPoolExecutor(8) as pool:
        erreurs = [e for e in pool.map(telecharger, urls) if e]
    print(f"{len(urls) - len(erreurs)}/{len(urls)} pochettes dans {DOSSIER_POCHETTES}")
    for e in erreurs[:5]:
        print("  échec :", e)
    sys.exit(bool(erreurs))


if __name__ == "__main__":
    main()
