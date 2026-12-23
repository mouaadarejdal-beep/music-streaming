"""Serveur web de l'application (bibliothèque standard uniquement).

Lancer depuis la racine du projet :  python -m web.server   puis ouvrir http://localhost:8000

Toutes les réponses /api/... sont calculées par nos propres algorithmes :
ABR et recherche naïve (catalog/), lecteur, file, pile, playlists chaînées, tas
(player/), DP, glouton et graphe des goûts (recommendation/).

Le serveur ne garde rien par visiteur : le navigateur conserve l'état du lecteur
(file, historique, playlists) et l'envoie à chaque action ; nos structures sont
reconstruites à partir de lui. L'application marche ainsi aussi sur un hébergeur
sans mémoire entre deux requêtes (Vercel, voir api/index.py).
"""

import argparse
import csv
import json
import os
import random
import threading
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from catalog.bst import construire_abr
from catalog.search import recherche_naive, recherche_titre
from catalog.sorting import tri_fusion
from data.catalogue_reel import CHEMIN_CSV, charger_catalogue
from data.generator import generer_historique, generer_utilisateurs
from models import GENRES
from player.lecteur import Lecteur
from player.stack import Pile
from recommendation.dynamic import playlist_optimale
from recommendation.greedy import playlist_gloutonne
from recommendation.recommend import MoteurRecommandation

DOSSIER_STATIQUE = Path(__file__).with_name("static")


def morceau_json(m, ecoutes=None):
    d = {
        "id": m.id,
        "titre": m.titre,
        "artiste": m.artiste,
        "album": m.album,
        "duree": m.duree,
        "genre": m.genre,
        "pochette": m.pochette,
    }
    if ecoutes is not None:
        d["ecoutes"] = ecoutes
    return d


def chrono_us(f, *args):
    t0 = time.perf_counter()
    r = f(*args)
    return r, round((time.perf_counter() - t0) * 1e6, 1)


class Application:
    """Données communes à tous les visiteurs : catalogue, index et moteur."""

    def __init__(self, seed=42):
        self.verrou = threading.Lock()
        self.rng = random.Random()  # quiz différents à chaque démarrage
        self.catalogue = charger_catalogue()
        self.par_id = {m.id: m for m in self.catalogue}
        with open(CHEMIN_CSV, encoding="utf-8", newline="") as f:
            self.deezer_id = {int(l["id"]): l.get("deezer_id", "") for l in csv.DictReader(f)}
        self.abr = construire_abr(self.catalogue)

        # Pas de vrais utilisateurs : on simule des écoutes sur les vrais morceaux.
        self.utilisateurs = generer_utilisateurs(300, self.catalogue, seed=seed)
        historique = generer_historique(self.utilisateurs, self.catalogue, 40, seed=seed + 1)
        self.moteur = MoteurRecommandation(self.catalogue, historique)
        self.utilisateur = self.utilisateurs[0]

        self.favoris = [m for m in self.catalogue if m.artiste in self.utilisateur.artistes_favoris][:8]
        self._previews = {}  # id -> (url, instant)

    # --- catalogue ----------------------------------------------------
    def accueil(self):
        top = self.moteur.top_morceaux(10)
        recos = self.moteur.recommander_morceaux(self.utilisateur.id, k=12)
        artistes = {}
        for m in self.catalogue:
            artistes.setdefault(m.artiste, m.pochette)
        populaires = [a for a, _ in self._artistes_populaires(12)]
        return {
            "utilisateur": {
                "pseudo": self.utilisateur.pseudo,
                "genres": self.utilisateur.genres_preferes,
                "favoris": self.utilisateur.artistes_favoris,
            },
            "top": [morceau_json(m, n) for m, n in top],
            "recommandations": [morceau_json(m) for m in recos],
            "artistes": [{"nom": a, "pochette": artistes[a]} for a in populaires],
            "genres": [
                {"nom": g, "pochette": next((m.pochette for m in self.catalogue if m.genre == g), "")}
                for g in GENRES
            ],
        }

    def vitrine(self):
        """Données de la page d'accueil publique : chiffres et pochettes uniques."""
        vues, morceaux = set(), []
        for m in self.catalogue:
            if m.pochette and m.pochette not in vues:
                vues.add(m.pochette)
                morceaux.append({"id": m.id, "titre": m.titre, "artiste": m.artiste,
                                 "genre": m.genre, "pochette": m.pochette})
        self.rng.shuffle(morceaux)
        top = self.moteur.top_morceaux(5)
        popularite = lambda m: self.moteur.ecoutes.get(m.id, 0) + 1
        p60 = playlist_optimale(self.catalogue[:120], 3600, popularite)
        return {
            "stats": {
                "morceaux": len(self.catalogue),
                "artistes": self.abr.nb_artistes,
                "genres": len(GENRES),
                "ecoutes": sum(self.moteur.ecoutes.valeurs()),
            },
            "par_genre": {g: sum(1 for m in self.catalogue if m.genre == g) for g in GENRES},
            "pochettes": morceaux,
            "artistes": [a for a, _ in self._artistes_populaires(24)],
            "top": [morceau_json(m, n) for m, n in top],
            "p60": {"duree": p60[1], "nb": len(p60[0]), "limite": 3600},
        }

    def _artistes_populaires(self, k):
        from player.heap import top_k

        compte = {}
        for m in self.catalogue:
            compte[m.artiste] = compte.get(m.artiste, 0) + self.moteur.ecoutes.get(m.id, 0)
        return top_k(compte.items(), k, cle=lambda x: x[1])

    def recherche(self, q):
        q = q.strip()
        if not q:
            return {"artistes": [], "morceaux": [], "mesures": {}}
        exact, t_abr = chrono_us(self.abr.rechercher_artiste, q)
        _, t_naif = chrono_us(recherche_naive, self.catalogue, q)
        titres, t_titre = chrono_us(recherche_titre, self.catalogue, q)
        ql = q.lower()
        artistes = sorted({m.artiste for m in self.catalogue if ql in m.artiste.lower()}, key=str.lower)
        morceaux = list(exact) + [m for m in titres if m not in exact]
        morceaux += [m for m in self.catalogue if ql in m.artiste.lower() and m not in morceaux]
        return {
            "artistes": [{"nom": a, "pochette": self._pochette_artiste(a)} for a in artistes[:8]],
            "morceaux": [morceau_json(m) for m in morceaux[:50]],
            "mesures": {
                "abr_us": t_abr,
                "naive_us": t_naif,
                "titre_us": t_titre,
                "hauteur_abr": self.abr.hauteur(),
                "trouve_par_abr": len(exact),
            },
        }

    def _pochette_artiste(self, artiste):
        morceaux = self.abr.rechercher_artiste(artiste)
        return morceaux[0].pochette if morceaux else ""

    def artiste(self, nom):
        morceaux = self.abr.rechercher_artiste(nom)
        if not morceaux:
            return None
        tries = tri_fusion(morceaux, cle=lambda m: self.moteur.ecoutes.get(m.id, 0), decroissant=True)
        return {
            "nom": morceaux[0].artiste,
            "pochette": tries[0].pochette,
            "genre": max({m.genre for m in morceaux}, key=lambda g: sum(x.genre == g for x in morceaux)),
            "duree_totale": sum(m.duree for m in morceaux),
            "ecoutes": sum(self.moteur.ecoutes.get(m.id, 0) for m in morceaux),
            "morceaux": [morceau_json(m, self.moteur.ecoutes.get(m.id, 0)) for m in tries],
            "similaires": [
                {"nom": a, "poids": p, "pochette": self._pochette_artiste(a)}
                for a, p in self.moteur.artistes_similaires(morceaux[0].artiste, 6)
            ],
        }

    def genre(self, nom):
        morceaux = [m for m in self.catalogue if m.genre.lower() == nom.lower()]
        if not morceaux:
            return None
        tries = tri_fusion(morceaux, cle=lambda m: self.moteur.ecoutes.get(m.id, 0), decroissant=True)
        return {
            "nom": morceaux[0].genre,
            "pochette": tries[0].pochette,
            "duree_totale": sum(m.duree for m in morceaux),
            "ecoutes": sum(self.moteur.ecoutes.get(m.id, 0) for m in morceaux),
            "morceaux": [morceau_json(m, self.moteur.ecoutes.get(m.id, 0)) for m in tries],
        }

    def playlist_60(self, genre=None, minutes=60):
        candidats = [m for m in self.catalogue if not genre or m.genre == genre]
        popularite = lambda m: self.moteur.ecoutes.get(m.id, 0) + 1
        limite = minutes * 60
        t0 = time.perf_counter()
        g_choix, g_duree, g_score = playlist_gloutonne(candidats, limite, popularite)
        t_g = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter()
        d_choix, d_duree, d_score = playlist_optimale(candidats, limite, popularite)
        t_d = (time.perf_counter() - t0) * 1000
        return {
            "limite": limite,
            "candidats": len(candidats),
            "glouton": {"morceaux": [morceau_json(m) for m in g_choix], "duree": g_duree,
                        "score": g_score, "ms": round(t_g, 2)},
            "dp": {"morceaux": [morceau_json(m) for m in d_choix], "duree": d_duree,
                   "score": d_score, "ms": round(t_d, 2)},
        }

    def communautes(self):
        groupes = []
        for comm in self.moteur.communautes()[:8]:
            genres = {}
            for a in comm:
                g = self._genre_artiste(a)
                genres[g] = genres.get(g, 0) + 1
            dominant = max(genres, key=genres.get)
            groupes.append({
                "genre": dominant,
                "purete": round(genres[dominant] / len(comm), 2),
                "artistes": [{"nom": a, "pochette": self._pochette_artiste(a)} for a in comm],
            })
        return groupes

    def _genre_artiste(self, artiste):
        ms = self.abr.rechercher_artiste(artiste)
        return max({m.genre for m in ms}, key=lambda g: sum(x.genre == g for x in ms))

    def chemin(self, depart, arrivee):
        dist, chemin = self.moteur.chemin_entre_artistes(depart, arrivee)
        return {"cout": None if dist == float("inf") else round(dist, 3),
                "chemin": [{"nom": a, "pochette": self._pochette_artiste(a)} for a in chemin]}

    # --- quiz ---------------------------------------------------------
    def quiz(self, artiste=None, genre=None, n=10):
        if artiste:
            pool = list(self.abr.rechercher_artiste(artiste))
            titre = f"100 % {pool[0].artiste}" if pool else artiste
        elif genre:
            pool = [m for m in self.catalogue if m.genre == genre]
            titre = f"Quiz {genre}"
        else:
            pool = list(self.catalogue)
            titre = "Quiz du catalogue"
        if not pool:
            return None
        # Les mauvaises réponses viennent du même artiste, complétées par le même genre.
        extra = [m for m in self.catalogue if m.genre == pool[0].genre and m not in pool]
        bonnes = self.rng.sample(pool, min(n, len(pool)))
        questions = []
        for m in bonnes:
            leurres_pool = [x for x in pool if x.titre != m.titre]
            if len(leurres_pool) < 3:
                leurres_pool += [x for x in extra if x.titre != m.titre]
            titres = []
            for x in self.rng.sample(leurres_pool, len(leurres_pool)):
                if x.titre not in titres and x.titre != m.titre:
                    titres.append(x.titre)
                if len(titres) == 3:
                    break
            choix = titres + [m.titre]
            self.rng.shuffle(choix)
            questions.append({"morceau": morceau_json(m), "choix": choix, "bonne": choix.index(m.titre)})
        return {"titre": titre, "pochette": bonnes[0].pochette, "questions": questions}

    # --- extrait audio --------------------------------------------------
    def extrait(self, morceau_id):
        """URL d'un extrait de 30 s (lien signé à durée limitée, on le met en cache 10 min)."""
        cache = self._previews.get(morceau_id)
        if cache and time.time() - cache[1] < 600:
            return cache[0]
        did = self.deezer_id.get(morceau_id)
        if not did:
            return ""
        try:
            req = urllib.request.Request(f"https://api.deezer.com/track/{did}",
                                         headers={"User-Agent": "music-streaming-etudiant"})
            with urllib.request.urlopen(req, timeout=6) as r:
                url = json.load(r).get("preview", "")
        except Exception:
            url = ""
        self._previews[morceau_id] = (url, time.time())
        return url

    # --- lecteur --------------------------------------------------------
    def ouvrir_lecteur(self, session):
        """Lecteur du visiteur, reconstruit depuis sa session, ou neuf si elle est absente ou illisible."""
        if session:
            try:
                return Lecteur.restaurer(session, self.par_id)
            except (KeyError, TypeError, ValueError):
                pass
        lec = Lecteur()
        lec.creer_playlist("Mes favoris", self.favoris)
        return lec

    def etat_lecteur(self, lec):
        return {
            "en_cours": morceau_json(lec.en_cours) if lec.en_cours else None,
            "a_venir": [morceau_json(m) for m in lec.a_rejouer]
                       + [morceau_json(m) for m in lec.prioritaire.en_ordre()]
                       + [morceau_json(m) for m in lec.file],
            "historique": [morceau_json(m) for m in lec.historique][:30],
            "mon_top": [morceau_json(m, n) for m, n in lec.top(10)],
        }

    def playlists(self, lec):
        return [
            {"nom": nom, "duree": pl.duree_totale(), "nb": len(pl),
             "pochette": pl[0].pochette if len(pl) else "",
             "morceaux": [morceau_json(m) for m in pl]}
            for nom, pl in sorted(lec.playlists.items(), key=lambda x: x[0].lower())
        ]


class Gestionnaire(SimpleHTTPRequestHandler):
    app: Application = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DOSSIER_STATIQUE), **kwargs)

    def log_message(self, fmt, *args):
        pass  # console silencieuse

    def _json(self, donnees, code=200):
        corps = json.dumps(donnees, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def _corps(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if not url.path.startswith("/api/"):
            return super().do_GET()
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        app = self.app
        chemin = url.path[len("/api/"):]
        try:
            with app.verrou:
                if chemin == "vitrine":
                    return self._json(app.vitrine())
                if chemin == "accueil":
                    return self._json(app.accueil())
                if chemin == "recherche":
                    return self._json(app.recherche(q.get("q", "")))
                if chemin == "artiste":
                    r = app.artiste(q.get("nom", ""))
                    return self._json(r) if r else self._json({"erreur": "artiste inconnu"}, 404)
                if chemin == "genre":
                    r = app.genre(q.get("nom", ""))
                    return self._json(r) if r else self._json({"erreur": "genre inconnu"}, 404)
                if chemin == "playlist60":
                    return self._json(app.playlist_60(q.get("genre") or None, int(q.get("minutes", 60))))
                if chemin == "communautes":
                    return self._json(app.communautes())
                if chemin == "chemin":
                    return self._json(app.chemin(q.get("de", ""), q.get("a", "")))
                if chemin == "artistes":
                    return self._json(sorted({m.artiste for m in app.catalogue}, key=str.lower))
                if chemin == "quiz":
                    r = app.quiz(q.get("artiste"), q.get("genre"))
                    return self._json(r) if r else self._json({"erreur": "pas assez de morceaux"}, 400)
            if chemin == "extrait":  # hors verrou : appel réseau
                return self._json({"url": app.extrait(int(q.get("id", -1)))})
        except Exception as e:  # erreur inattendue : on la renvoie au navigateur
            return self._json({"erreur": str(e)}, 500)
        self._json({"erreur": "route inconnue"}, 404)

    def do_POST(self):
        """Actions du lecteur. Corps : paramètres + `session` ; réponse : {donnees, session}."""
        url = urllib.parse.urlparse(self.path)
        chemin = url.path[len("/api/"):]
        app = self.app
        try:
            d = self._corps()
            with app.verrou:
                lec = app.ouvrir_lecteur(d.get("session"))
                repondre = lambda donnees: self._json({"donnees": donnees, "session": lec.exporter()})
                m = app.par_id.get(d.get("id")) if "id" in d else None
                if chemin == "lecteur":
                    pass  # simple lecture de l'état
                elif chemin == "playlists":
                    return repondre(app.playlists(lec))
                elif chemin == "lecteur/jouer":  # joue tout de suite, puis la suite donnée
                    lec.file.vider()
                    lec.a_rejouer = Pile()
                    ids = d.get("suite") or [d["id"]]
                    debut = ids.index(d["id"]) if d["id"] in ids else 0
                    lec.jouer_ensuite(app.par_id[ids[debut]], priorite=10**9)
                    for i in ids[debut + 1:]:
                        lec.ajouter_a_la_file(app.par_id[i])
                    lec.suivant()
                elif chemin == "lecteur/file":
                    lec.ajouter_a_la_file(m)
                elif chemin == "lecteur/ensuite":
                    lec.jouer_ensuite(m, priorite=d.get("priorite", 1))
                elif chemin == "lecteur/suivant":
                    lec.suivant()
                elif chemin == "lecteur/precedent":
                    lec.precedent()
                elif chemin == "playlists/creer":
                    nom = d.get("nom", "").strip() or "Nouvelle playlist"
                    if nom not in lec.playlists:
                        lec.creer_playlist(nom)
                    return repondre(app.playlists(lec))
                elif chemin == "playlists/depuis":  # enregistre une playlist générée (DP)
                    lec.creer_playlist(d["nom"], [app.par_id[i] for i in d["ids"]])
                    return repondre(app.playlists(lec))
                elif chemin.startswith("playlists/"):
                    action = chemin.split("/", 1)[1]
                    pl = lec.playlists.get(d.get("nom"))
                    if pl is None:
                        return self._json({"erreur": "playlist inconnue"}, 404)
                    if action == "ajouter" and not pl.contient(m.id):
                        pl.ajouter(m)
                    elif action == "retirer":
                        pl.supprimer(d["id"])
                    elif action == "deplacer":
                        pl.deplacer(d["id"], max(0, min(len(pl) - 1, d["position"])))
                    elif action == "inverser":
                        pl.inverser()
                    elif action == "supprimer":
                        del lec.playlists[d["nom"]]
                    elif action == "lire":
                        lec.file.vider()
                        lec.a_rejouer = Pile()
                        lec.charger_playlist(pl)
                        lec.suivant()
                        return repondre(app.etat_lecteur(lec))
                    return repondre(app.playlists(lec))
                else:
                    return self._json({"erreur": "route inconnue"}, 404)
                return repondre(app.etat_lecteur(lec))
        except Exception as e:
            return self._json({"erreur": str(e)}, 500)


def main():
    p = argparse.ArgumentParser(description="Serveur de l'application musicale")
    # Un hébergeur (Render…) fournit le port dans la variable PORT et demande
    # d'écouter sur toutes les interfaces : --host 0.0.0.0.
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    p.add_argument("--host", default="127.0.0.1")
    args = p.parse_args()
    Gestionnaire.app = Application()
    serveur = ThreadingHTTPServer((args.host, args.port), Gestionnaire)
    print(f"Application prête : http://localhost:{args.port}  (Ctrl+C pour arrêter)")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
