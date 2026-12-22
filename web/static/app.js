"use strict";

/* ================= utilitaires ================= */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const dureeLongue = (s) => { const hh = Math.floor(s / 3600), m = Math.round((s % 3600) / 60); return hh ? `${hh} h ${m} min` : `${m} min`; };
const nf = new Intl.NumberFormat("fr-FR");
const lienArtiste = (a) => `#/artiste/${encodeURIComponent(a)}`;
const GENRES = ["Pop", "Rock", "Jazz", "Hip-Hop", "Classical", "Electronic"];

async function api(chemin, corps) {
  const opts = corps ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) } : {};
  const r = await fetch("/api/" + chemin, opts);
  const d = await r.json();
  if (!r.ok) throw new Error(d.erreur || r.statusText);
  return d;
}

let toastTimer;
function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.hidden = true), 2200);
}

const I = {
  play: '<svg viewBox="0 0 24 24"><path d="M8 5l11 7-11 7z" class="fill"/></svg>',
  ensuite: '<svg viewBox="0 0 24 24"><path d="M4 7h11M4 12h7M4 17h7M15 13v7l5-3.5z"/></svg>',
  file: '<svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h9M18 15v6M15 18h6"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  haut: '<svg viewBox="0 0 24 24"><path d="M12 19V5M6 11l6-6 6 6"/></svg>',
  bas: '<svg viewBox="0 0 24 24"><path d="M12 5v14M6 13l6 6 6-6"/></svg>',
  retirer: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  coeur: '<svg viewBox="0 0 24 24"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" class="fill"/></svg>',
  quiz: '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5V14M12 17h.01"/></svg>',
  chercher: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
  inverser: '<svg viewBox="0 0 24 24"><path d="M7 4v16M3 16l4 4 4-4M17 20V4M13 8l4-4 4 4"/></svg>',
};

/* ================= état ================= */
let etat = null;        // état du lecteur renvoyé par le serveur
let playlists = [];

/* ================= composants ================= */
function tableMorceaux(morceaux, { ecoutes = false, playlist = null } = {}) {
  if (!morceaux.length) return '<p class="vide">Aucun morceau.</p>';
  const enCours = etat?.en_cours?.id;
  const lignes = morceaux.map((m, i) => `
    <tr class="ligne${m.id === enCours ? " en-cours" : ""}" data-id="${m.id}" data-filtre="${h((m.titre + " " + m.artiste + " " + m.album).toLowerCase())}">
      <td class="num">${i + 1}</td>
      <td class="t-cov"><img loading="lazy" src="${h(m.pochette)}" alt=""><button data-action="jouer" aria-label="Lire ${h(m.titre)}">${I.play}</button></td>
      <td class="titre" title="${h(m.titre)}">${h(m.titre)}</td>
      <td class="acts">
        <button data-action="ensuite" title="Lire ensuite (file de priorité)">${I.ensuite}</button>
        <button data-action="file" title="Ajouter à la file d'attente (FIFO)">${I.file}</button>
        ${playlist
          ? `<button data-action="pl-haut" title="Monter">${I.haut}</button><button data-action="pl-bas" title="Descendre">${I.bas}</button><button data-action="pl-retirer" title="Retirer de la playlist">${I.retirer}</button>`
          : `<button data-action="menu-playlist" title="Ajouter à une playlist">${I.plus}</button>`}
      </td>
      <td class="ell"><a href="${lienArtiste(m.artiste)}">${h(m.artiste)}</a></td>
      <td class="ell muted">${h(m.album)}</td>
      ${ecoutes ? `<td class="nb">${nf.format(m.ecoutes ?? 0)}</td>` : ""}
      <td class="duree">${mmss(m.duree)}</td>
    </tr>`).join("");
  return `
    <table class="table" data-suite="${morceaux.map((m) => m.id).join(",")}" ${playlist ? `data-playlist="${h(playlist)}"` : ""}>
      <thead><tr><th class="num">#</th><th></th><th>Titre</th><th></th><th>Artiste</th><th>Album</th>${ecoutes ? "<th>Écoutes</th>" : ""}<th>Durée</th></tr></thead>
      <tbody>${lignes}</tbody>
    </table>`;
}

function carteMorceau(m) {
  return `<div class="carte" data-id="${m.id}">
    <div class="cov"><img loading="lazy" src="${h(m.pochette)}" alt=""><button class="mini-play" data-action="jouer" aria-label="Lire">${I.play}</button></div>
    <div class="c-titre" title="${h(m.titre)}">${h(m.titre)}</div>
    <a class="c-sous" href="${lienArtiste(m.artiste)}">${h(m.artiste)}</a>
  </div>`;
}

function carteArtiste(a, sous = "Artiste") {
  return `<a class="carte rond" href="${lienArtiste(a.nom)}">
    <div class="cov"><img loading="lazy" src="${h(a.pochette)}" alt=""></div>
    <div class="c-titre">${h(a.nom)}</div><div class="c-sous">${h(sous)}</div>
  </a>`;
}

function itemQ(m, extra = "") {
  return `<div class="q-item" data-id="${m.id}"><img src="${h(m.pochette)}" alt="">
    <div class="x"><div>${h(m.titre)}</div><div class="a">${h(m.artiste)}</div></div>${extra}</div>`;
}

function filtreLocal() {
  return `<label class="filtre">${I.chercher}<input type="search" placeholder="Rechercher dans les morceaux" data-filtre-input></label>`;
}

/* ================= vues ================= */
const vue = $("#vue");

async function vueAccueil() {
  const d = await api("accueil");
  $("#avatar").textContent = d.utilisateur.pseudo[0].toUpperCase();
  const suiteTop = d.top.map((m) => m.id).join(",");
  vue.innerHTML = `
    <section class="section accueil-hero">
      <div>
        <h1 class="h-display">Bonjour, ${h(d.utilisateur.pseudo)}</h1>
        <p class="sous-titre">Profil simulé à partir de l'historique d'écoute généré.</p>
        <div class="chips">
          ${d.utilisateur.genres.map((g) => `<a class="chip violet" href="#/genre/${encodeURIComponent(g)}">${h(g)}</a>`).join("")}
          ${d.utilisateur.favoris.map((a) => `<a class="chip" href="${lienArtiste(a)}">${h(a)}</a>`).join("")}
        </div>
      </div>
      <button class="pill-btn violet" data-action="quiz-ouvrir">${I.quiz} Lancer un quiz</button>
    </section>

    <section class="section">
      <div class="section-head"><h2>Top 10 des écoutes</h2><p>Tas-min de taille 10 · O(n log k)</p></div>
      <div class="top10" data-suite="${suiteTop}">
        ${d.top.map((m, i) => `
          <div class="item" data-id="${m.id}" data-action="jouer" role="button" tabindex="0">
            <span class="rang">${i + 1}</span><img loading="lazy" src="${h(m.pochette)}" alt="">
            <div class="txt"><div>${h(m.titre)}</div><div class="a">${h(m.artiste)}</div></div>
            <span class="nb">${nf.format(m.ecoutes)} écoutes</span>
          </div>`).join("")}
      </div>
    </section>

    <section class="section">
      <div class="section-head"><h2>Pour vous</h2><p>Graphe des goûts · artistes voisins pas encore écoutés</p></div>
      <div class="grille" data-suite="${d.recommandations.map((m) => m.id).join(",")}">${d.recommandations.map(carteMorceau).join("")}</div>
    </section>

    <section class="section">
      <div class="section-head"><h2>Artistes populaires</h2></div>
      <div class="grille">${d.artistes.map((a) => carteArtiste(a)).join("")}</div>
    </section>

    <section class="section">
      <div class="section-head"><h2>Genres</h2></div>
      <div class="genres">${d.genres.map((g) => `<a class="genre g-${h(g.nom)}" href="#/genre/${encodeURIComponent(g.nom)}">${h(g.nom)}<img src="${h(g.pochette)}" alt=""></a>`).join("")}</div>
    </section>`;
}

function hero({ kicker, titre, pochette, meta, sous }) {
  return `<section class="hero">
    ${pochette ? `<img src="${h(pochette)}" alt="">` : `<div class="hero-cov" style="display:grid;place-items:center;background:#ffd9cf;color:#ff5a3c">${I.coeur.replace("<svg", '<svg style="width:90px;height:90px"')}</div>`}
    <div>
      <div class="kicker">${h(kicker)}</div>
      <h1 class="h-display">${h(titre)}</h1>
      <div class="meta">${meta.map((x) => `<span>${h(x)}</span>`).join("")}</div>
      ${sous ? `<p class="sous-titre">${sous}</p>` : ""}
    </div>
  </section>`;
}

async function vueArtiste(nom) {
  const d = await api("artiste?nom=" + encodeURIComponent(nom));
  vue.innerHTML = `
    ${hero({ kicker: `Artiste · ${d.genre}`, titre: d.nom, pochette: d.pochette,
      meta: [`${d.morceaux.length} morceaux`, dureeLongue(d.duree_totale), `${nf.format(d.ecoutes)} écoutes`],
      sous: "Morceaux trouvés par l'ABR en O(h), triés par écoutes avec le tri fusion." })}
    <div class="actions">
      <button class="big-play" data-action="jouer-tout" aria-label="Tout lire">${I.play}</button>
      <button class="pill-btn violet" data-action="quiz-ouvrir" data-artiste="${h(d.nom)}">${I.quiz} Quiz 100 % ${h(d.nom)}</button>
      ${filtreLocal()}
    </div>
    ${tableMorceaux(d.morceaux, { ecoutes: true })}
    ${d.similaires.length ? `<section class="section">
      <div class="section-head"><h2>Artistes similaires</h2><p>Voisins les plus lourds dans le graphe des co-écoutes</p></div>
      <div class="grille">${d.similaires.map((a) => carteArtiste(a, `${a.poids} auditeur${a.poids > 1 ? "s" : ""} en commun`)).join("")}</div>
    </section>` : ""}`;
}

async function vueGenre(nom) {
  const d = await api("genre?nom=" + encodeURIComponent(nom));
  vue.innerHTML = `
    ${hero({ kicker: "Genre", titre: d.nom, pochette: d.pochette,
      meta: [`${d.morceaux.length} morceaux`, dureeLongue(d.duree_totale), `${nf.format(d.ecoutes)} écoutes`] })}
    <div class="actions">
      <button class="big-play" data-action="jouer-tout" aria-label="Tout lire">${I.play}</button>
      <button class="pill-btn violet" data-action="quiz-ouvrir" data-genre="${h(d.nom)}">${I.quiz} Quiz ${h(d.nom)}</button>
      <a class="pill-btn" href="#/p60/${encodeURIComponent(d.nom)}">Playlist 60 min ${h(d.nom)}</a>
      ${filtreLocal()}
    </div>
    ${tableMorceaux(d.morceaux, { ecoutes: true })}`;
}

async function vuePlaylist(nom) {
  playlists = await api("playlists");
  majSidePlaylists();
  const pl = playlists.find((p) => p.nom === nom);
  if (!pl) { vue.innerHTML = '<p class="vide">Cette playlist n\'existe plus.</p>'; return; }
  vue.innerHTML = `
    ${hero({ kicker: "Playlist", titre: pl.nom, pochette: pl.pochette, meta: [`${pl.nb} morceaux`, dureeLongue(pl.duree)] })}
    <div class="actions" data-playlist="${h(pl.nom)}">
      <button class="big-play" data-action="pl-lire" aria-label="Lire la playlist" ${pl.nb ? "" : "disabled"}>${I.play}</button>
      <button class="pill-btn" data-action="pl-inverser">${I.inverser} Inverser</button>
      <button class="pill-btn" data-action="pl-supprimer">Supprimer</button>
      ${filtreLocal()}
    </div>
    <p class="note-algo"><b>Liste doublement chaînée</b> : ajout en fin en O(1), déplacement et retrait en O(n), inversion en place en O(n).</p>
    ${pl.nb ? tableMorceaux(pl.morceaux, { playlist: pl.nom }) : '<p class="vide">Playlist vide : ajoutez des morceaux avec le bouton + d\'une liste.</p>'}`;
}

async function vueRecherche(q) {
  if (document.activeElement !== $("#recherche")) $("#recherche").value = q;
  const d = await api("recherche?q=" + encodeURIComponent(q));
  const m = d.mesures;
  const badge = $("#badge-algo");
  if (m.abr_us !== undefined) {
    badge.innerHTML = `ABR <b>${m.abr_us} µs</b> · naïve ${m.naive_us} µs · hauteur ${m.hauteur_abr}`;
    badge.hidden = false;
  }
  vue.innerHTML = `
    <h1 class="h-display" style="font-size:44px">Résultats pour « ${h(q)} »</h1>
    <p class="note-algo">Nom d'artiste exact : <b>ABR</b> (${m.abr_us} µs, ${m.trouve_par_abr} morceau(x)) contre <b>recherche naïve</b> O(n) (${m.naive_us} µs). Titres : parcours naïf (${m.titre_us} µs).</p>
    ${d.artistes.length ? `<section class="section"><div class="section-head"><h2>Artistes</h2></div><div class="grille">${d.artistes.map((a) => carteArtiste(a)).join("")}</div></section>` : ""}
    <section class="section"><div class="section-head"><h2>Morceaux</h2></div>${tableMorceaux(d.morceaux)}</section>`;
}

async function vueP60(genre = "") {
  vue.innerHTML = `
    <h1 class="h-display">Playlist de 60 minutes</h1>
    <p class="sous-titre">Choisir des morceaux dont la durée totale tient dans la limite, en maximisant la popularité.</p>
    <div class="p60-ctrl">
      <label>Genre <select id="p60-genre"><option value="">Tous</option>${GENRES.map((g) => `<option ${g === genre ? "selected" : ""}>${g}</option>`).join("")}</select></label>
      <label>Durée <input id="p60-min" type="range" min="15" max="120" step="5" value="60"> <output id="p60-out">60 min</output></label>
      <button class="pill-btn violet" id="p60-go">Calculer</button>
    </div>
    <div id="p60-res"></div>`;
  const range = $("#p60-min");
  range.oninput = () => ($("#p60-out").textContent = range.value + " min");
  $("#p60-go").onclick = calculerP60;
  calculerP60();
}

async function calculerP60() {
  const genre = $("#p60-genre").value, minutes = $("#p60-min").value;
  const res = $("#p60-res");
  res.innerHTML = '<p class="vide">Calcul…</p>';
  const d = await api(`playlist60?minutes=${minutes}${genre ? "&genre=" + encodeURIComponent(genre) : ""}`);
  const col = (cle, nom, desc) => {
    const r = d[cle];
    const gagne = r.score >= d[cle === "dp" ? "glouton" : "dp"].score;
    return `<div class="duo-col${gagne && cle === "dp" ? " gagnant" : ""}">
      <h3>${nom}</h3><p class="sous-titre">${desc}</p>
      <div class="stats">
        <div class="stat"><b>${mmss(r.duree)}</b><span>sur ${mmss(d.limite)}</span></div>
        <div class="stat"><b>${nf.format(r.score)}</b><span>popularité</span></div>
        <div class="stat"><b>${r.morceaux.length}</b><span>morceaux</span></div>
        <div class="stat"><b>${r.ms} ms</b><span>calcul</span></div>
      </div>
      <div class="jauge"><div style="width:${(100 * r.duree / d.limite).toFixed(1)}%"></div></div>
      <div style="display:flex;gap:10px;margin-bottom:12px" data-suite="${r.morceaux.map((m) => m.id).join(",")}">
        <button class="pill-btn violet" data-action="jouer-tout">${I.play} Écouter</button>
        ${cle === "dp" ? `<button class="pill-btn" data-action="p60-enregistrer" data-ids="${r.morceaux.map((m) => m.id).join(",")}">${I.plus} Enregistrer</button>` : ""}
      </div>
      <div class="mini-liste">${r.morceaux.map((m) => `<div class="m"><img loading="lazy" src="${h(m.pochette)}" alt=""><div class="x"><div>${h(m.titre)}</div><div class="a">${h(m.artiste)}</div></div><span class="muted">${mmss(m.duree)}</span></div>`).join("")}</div>
    </div>`;
  };
  res.innerHTML = `
    <p class="note-algo">${d.candidats} candidats. Le <b>glouton</b> trie par popularité/seconde en O(n log n), sans garantie. La <b>programmation dynamique</b> (sac à dos 0/1) est optimale en O(n·W).</p>
    <div class="duo">${col("glouton", "Glouton", "Meilleur ratio d'abord")}${col("dp", "Programmation dynamique", "Optimum exact")}</div>`;
}

async function vueExplorer() {
  const [comms, artistes] = await Promise.all([api("communautes"), api("artistes")]);
  const opt = (sel) => artistes.map((a) => `<option ${a === sel ? "selected" : ""}>${h(a)}</option>`).join("");
  const de = comms[0]?.artistes[0]?.nom, a = comms[comms.length - 1]?.artistes[0]?.nom;
  vue.innerHTML = `
    <h1 class="h-display">Explorer</h1>
    <section class="section">
      <div class="section-head"><h2>Communautés d'artistes</h2><p>Propagation d'étiquettes sur le graphe des co-écoutes</p></div>
      <div class="comms">${comms.map((c) => `
        <div class="comm"><h3>${h(c.genre)}</h3><p class="sous-titre">${c.artistes.length} artistes · ${Math.round(c.purete * 100)} % du genre dominant</p>
          <div class="avatars">${c.artistes.map((x) => `<a href="${lienArtiste(x.nom)}" title="${h(x.nom)}"><img loading="lazy" src="${h(x.pochette)}" alt="${h(x.nom)}"></a>`).join("")}</div>
        </div>`).join("")}</div>
    </section>
    <section class="section">
      <div class="section-head"><h2>Chemin entre deux artistes</h2><p>Dijkstra · coût d'une arête = 1 / auditeurs en commun</p></div>
      <div class="chemin-form">
        <select id="ch-de" class="champ">${opt(de)}</select><span>→</span>
        <select id="ch-a" class="champ">${opt(a)}</select>
        <button class="pill-btn violet" id="ch-go">Trouver le chemin</button>
      </div>
      <div id="ch-res"></div>
    </section>`;
  const go = async () => {
    const r = await api(`chemin?de=${encodeURIComponent($("#ch-de").value)}&a=${encodeURIComponent($("#ch-a").value)}`);
    $("#ch-res").innerHTML = r.chemin.length
      ? `<div class="chemin">${r.chemin.map((x) => `<a href="${lienArtiste(x.nom)}"><img src="${h(x.pochette)}" alt="">${h(x.nom)}</a>`).join('<span class="fleche">→</span>')}</div><p class="sous-titre">${r.chemin.length - 1} étape(s), coût ${r.cout}</p>`
      : '<p class="vide">Aucun chemin : ces artistes ne sont pas reliés.</p>';
  };
  $("#ch-go").onclick = go;
  go();
}

async function vueFile() {
  etat = await api("lecteur");
  vue.innerHTML = `
    <h1 class="h-display">File d'attente</h1>
    <div class="file-cols" style="margin-top:28px">
      <div>${blocFile(etat)}</div>
      <div>${blocHistorique(etat)}</div>
    </div>`;
}

function blocFile(e) {
  return `
    <h3>En cours</h3>${e.en_cours ? itemQ(e.en_cours) : '<p class="vide">Rien en lecture.</p>'}
    <h3>À venir <span class="struct">pile · file de priorité · file FIFO</span></h3>
    ${e.a_venir.length ? e.a_venir.map((m) => itemQ(m)).join("") : '<p class="vide">La file est vide.</p>'}`;
}
function blocHistorique(e) {
  return `
    <h3>Historique <span class="struct">pile LIFO</span></h3>
    ${e.historique.length ? e.historique.map((m) => itemQ(m)).join("") : '<p class="vide">Aucun morceau écouté.</p>'}
    <h3>Mon top 10 <span class="struct">table de hachage + tas</span></h3>
    ${e.mon_top.length ? e.mon_top.map((m) => itemQ(m, `<span class="nb">${m.ecoutes}×</span>`)).join("") : '<p class="vide">Écoutez des morceaux pour le remplir.</p>'}`;
}

/* ================= routeur ================= */
// #/quiz ouvre le choix du quiz ; #/quiz/<artiste> lance directement le quiz de cet artiste.
async function vueQuiz(artiste) {
  if (!vue.innerHTML) await vueAccueil();
  if (artiste) { Quiz.ouvrir({}); await Quiz.lancer({ artiste }); }
  else Quiz.ouvrir({});
}

const routes = { quiz: vueQuiz, "": vueAccueil, artiste: vueArtiste, genre: vueGenre, playlist: vuePlaylist, recherche: vueRecherche, p60: vueP60, explorer: vueExplorer, file: vueFile };

async function routeur() {
  const [nom, ...rest] = location.hash.replace(/^#\/?/, "").split("/");
  const arg = decodeURIComponent(rest.join("/"));
  $$(".nav a").forEach((a) => a.classList.toggle("actif", a.dataset.nav === (nom || "accueil")));
  $$(".side-playlists a").forEach((a) => a.classList.toggle("actif", nom === "playlist" && a.dataset.nom === arg));
  if (nom !== "recherche") { $("#badge-algo").hidden = true; }
  const f = routes[nom] || vueAccueil;
  try {
    await f(arg);
  } catch (err) {
    vue.innerHTML = `<p class="vide">Erreur : ${h(err.message)}</p>`;
  }
  if (nom !== "quiz") vue.scrollTop = 0;
}
window.addEventListener("hashchange", routeur);

let rechercheTimer;
$("#recherche").addEventListener("input", (ev) => {
  clearTimeout(rechercheTimer);
  const q = ev.target.value.trim();
  rechercheTimer = setTimeout(() => { location.hash = q ? "#/recherche/" + encodeURIComponent(q) : "#/"; }, 220);
});

// Filtre local dans les tableaux (« Rechercher dans les morceaux »)
vue.addEventListener("input", (ev) => {
  if (!ev.target.matches("[data-filtre-input]")) return;
  const q = ev.target.value.toLowerCase();
  $$("tr.ligne", vue).forEach((tr) => (tr.hidden = !tr.dataset.filtre.includes(q)));
});

/* ================= lecteur audio ================= */
const audio = $("#audio");
audio.volume = 0.8;
let courantId = null;
let sim = null; // lecture simulée quand aucun extrait n'est disponible

function majLecteur(e) {
  etat = e;
  const m = e.en_cours;
  $("#p-cover").hidden = !m;
  $("#p-ajouter").hidden = !m;
  if (m) {
    $("#p-cover").src = m.pochette;
    $("#p-titre").textContent = m.titre;
    $("#p-artiste").textContent = m.artiste;
    $("#p-artiste").href = lienArtiste(m.artiste);
  }
  $$("tr.ligne").forEach((tr) => tr.classList.toggle("en-cours", m && +tr.dataset.id === m.id));
  if (!$("#tiroir").hidden) majTiroir();
  if (location.hash.startsWith("#/file")) {
    const cols = $$(".file-cols > div", vue);
    if (cols.length === 2) { cols[0].innerHTML = blocFile(e); cols[1].innerHTML = blocHistorique(e); }
  }
  if (m && m.id !== courantId) chargerAudio(m);
}

async function chargerAudio(m) {
  courantId = m.id;
  arreterSim();
  audio.pause();
  let url = "";
  try { url = (await api("extrait?id=" + m.id)).url; } catch { /* hors ligne */ }
  if (courantId !== m.id) return; // un autre morceau a été demandé entre-temps
  if (url) {
    $("#p-info").textContent = "extrait 30 s";
    audio.src = url;
    audio.play().catch(() => majIconePlay(false));
  } else {
    $("#p-info").textContent = "lecture simulée";
    audio.removeAttribute("src");
    demarrerSim();
  }
}

function demarrerSim() {
  sim = { t: 0, d: 30, lecture: true };
  majIconePlay(true);
  sim.timer = setInterval(() => {
    if (!sim.lecture) return;
    sim.t += 0.25;
    majProgression(sim.t, sim.d);
    if (sim.t >= sim.d) { arreterSim(); action("suivant"); }
  }, 250);
}
function arreterSim() { if (sim) clearInterval(sim.timer); sim = null; }

function majIconePlay(lecture) {
  $("#p-play-ico").setAttribute("d", lecture ? "M7 5h4v14H7zM13 5h4v14h-4z" : "M8 5l11 7-11 7z");
  $("#p-play").setAttribute("aria-label", lecture ? "Pause" : "Lecture");
}
function majProgression(t, d) {
  $("#p-t").textContent = mmss(t || 0);
  $("#p-d").textContent = mmss(d || 30);
  $("#p-fill").style.width = d ? `${Math.min(100, (100 * t) / d)}%` : "0";
}
audio.addEventListener("timeupdate", () => majProgression(audio.currentTime, audio.duration));
audio.addEventListener("play", () => majIconePlay(true));
audio.addEventListener("pause", () => majIconePlay(false));
audio.addEventListener("ended", () => action("suivant"));
$("#volume").addEventListener("input", (e) => (audio.volume = +e.target.value));
$("#p-bar").addEventListener("click", (e) => {
  const r = e.currentTarget.getBoundingClientRect();
  const x = (e.clientX - r.left) / r.width;
  if (sim) sim.t = x * sim.d;
  else if (audio.duration) audio.currentTime = x * audio.duration;
});

function majTiroir() {
  $("#tiroir").innerHTML = blocFile(etat || { a_venir: [] }) + blocHistorique(etat || { historique: [], mon_top: [] });
}

function majSidePlaylists() {
  const actif = decodeURIComponent((location.hash.match(/^#\/playlist\/(.*)$/) || [])[1] || "");
  $("#side-playlists").innerHTML = playlists.map((p) => `
    <a href="#/playlist/${encodeURIComponent(p.nom)}" data-nom="${h(p.nom)}" class="${p.nom === actif ? "actif" : ""}">
      ${p.pochette ? `<img class="cov" src="${h(p.pochette)}" alt="">` : `<span class="cov">${I.coeur}</span>`}
      <span>${h(p.nom)}<small>${p.nb} morceaux</small></span>
    </a>`).join("");
}

/* ================= menu contextuel ================= */
function ouvrirMenu(ancre, items) {
  const menu = $("#menu");
  menu.innerHTML = items.map((it, i) => it === "-" ? '<div class="sep"></div>' : it.titre ? `<div class="titre-menu">${h(it.titre)}</div>` : `<button data-i="${i}">${h(it.label)}</button>`).join("");
  menu.hidden = false;
  const r = ancre.getBoundingClientRect();
  const hMenu = menu.offsetHeight;
  menu.style.left = Math.min(r.left, innerWidth - menu.offsetWidth - 12) + "px";
  menu.style.top = (r.bottom + hMenu + 8 > innerHeight ? r.top - hMenu - 6 : r.bottom + 6) + "px";
  menu.onclick = (e) => {
    const b = e.target.closest("button[data-i]");
    if (!b) return;
    menu.hidden = true;
    items[+b.dataset.i].faire();
  };
}
document.addEventListener("mousedown", (e) => { if (!e.target.closest("#menu")) $("#menu").hidden = true; });

/* ================= actions ================= */
async function creerPlaylist() {
  const nom = prompt("Nom de la nouvelle playlist :");
  if (!nom || !nom.trim()) return null;
  playlists = await api("playlists/creer", { nom: nom.trim() });
  majSidePlaylists();
  return nom.trim();
}

async function action(nom, el) {
  const porteur = el?.closest("[data-id]");
  const id = porteur ? +porteur.dataset.id : null;
  const suiteEl = el?.closest("[data-suite]");
  const suite = suiteEl ? suiteEl.dataset.suite.split(",").filter(Boolean).map(Number) : null;
  const plNom = el?.closest("[data-playlist]")?.dataset.playlist;

  switch (nom) {
    case "jouer":
      return majLecteur(await api("lecteur/jouer", { id, suite: suite || [id] }));
    case "jouer-tout": {
      const ids = suite || ($("table[data-suite]", vue)?.dataset.suite || "").split(",").filter(Boolean).map(Number);
      if (ids.length) majLecteur(await api("lecteur/jouer", { id: ids[0], suite: ids }));
      return;
    }
    case "ensuite":
      majLecteur(await api("lecteur/ensuite", { id }));
      return toast("Lu juste après le morceau en cours (file de priorité)");
    case "file":
      majLecteur(await api("lecteur/file", { id }));
      return toast("Ajouté à la fin de la file d'attente (FIFO)");
    case "suivant":
      return majLecteur(await api("lecteur/suivant", {}));
    case "precedent":
      return majLecteur(await api("lecteur/precedent", {}));
    case "play-pause":
      if (sim) { sim.lecture = !sim.lecture; return majIconePlay(sim.lecture); }
      if (!audio.src) return action("suivant");
      return audio.paused ? audio.play() : audio.pause();
    case "tiroir":
      $("#tiroir").hidden = !$("#tiroir").hidden;
      if (!$("#tiroir").hidden) majTiroir();
      return;
    case "menu-playlist": {
      const mid = id ?? etat?.en_cours?.id;
      if (mid == null) return;
      const ajouter = async (n) => { playlists = await api("playlists/ajouter", { nom: n, id: mid }); majSidePlaylists(); toast(`Ajouté à « ${n} »`); };
      return ouvrirMenu(el, [
        { titre: "Ajouter à une playlist" },
        ...playlists.map((p) => ({ label: p.nom, faire: () => ajouter(p.nom) })),
        "-",
        { label: "+ Nouvelle playlist…", faire: async () => { const n = await creerPlaylist(); if (n) ajouter(n); } },
      ]);
    }
    case "playlist-creer": {
      const n = await creerPlaylist();
      if (n) location.hash = "#/playlist/" + encodeURIComponent(n);
      return;
    }
    case "pl-haut":
    case "pl-bas":
    case "pl-retirer": {
      const lignes = $$("tr.ligne", vue);
      const pos = lignes.findIndex((tr) => +tr.dataset.id === id);
      if (nom === "pl-retirer") playlists = await api("playlists/retirer", { nom: plNom, id });
      else playlists = await api("playlists/deplacer", { nom: plNom, id, position: pos + (nom === "pl-haut" ? -1 : 1) });
      return vuePlaylist(plNom);
    }
    case "pl-inverser":
      playlists = await api("playlists/inverser", { nom: plNom });
      return vuePlaylist(plNom);
    case "pl-supprimer":
      if (!confirm(`Supprimer la playlist « ${plNom} » ?`)) return;
      playlists = await api("playlists/supprimer", { nom: plNom });
      majSidePlaylists();
      location.hash = "#/";
      return;
    case "pl-lire":
      return majLecteur(await api("playlists/lire", { nom: plNom }));
    case "p60-enregistrer": {
      const n = prompt("Nom de la playlist :", `60 min ${$("#p60-genre").value || "mix"}`);
      if (!n) return;
      playlists = await api("playlists/depuis", { nom: n, ids: el.dataset.ids.split(",").map(Number) });
      majSidePlaylists();
      return toast(`Playlist « ${n} » enregistrée`);
    }
    case "quiz-ouvrir":
      return Quiz.ouvrir({ artiste: el?.dataset.artiste, genre: el?.dataset.genre });
  }
}

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-action]");
  if (!el || el.closest("#quiz")) return;
  e.preventDefault();
  action(el.dataset.action, el).catch((err) => toast("Erreur : " + err.message));
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.matches(".top10 .item")) e.target.click();
  if (e.key === "Escape") { $("#menu").hidden = true; if (!$("#quiz").hidden) Quiz.fermer(); }
});

/* ================= quiz ================= */
const Quiz = {
  el: $("#quiz"),
  audio: new Audio(),
  DUREE: 30,

  ouvrir(params = {}) {
    audio.pause();
    if (sim) sim.lecture = false;
    this.el.hidden = false;
    this.ecranModes(params);
  },

  fermer() {
    this.stop();
    this.el.hidden = true;
    this.el.innerHTML = "";
    if (location.hash.startsWith("#/quiz")) location.hash = "#/";
  },

  stop() {
    clearInterval(this.timer);
    clearTimeout(this.suiteTimer);
    this.audio.pause();
  },

  barre(titre, prog) {
    return `<div class="q-top">
      <button class="icon-btn" data-q="fermer" aria-label="Fermer">${I.retirer}</button>
      <div class="q-nom">${h(titre)}</div>
      <div class="q-prog">${prog ? `${prog.i}/${prog.n}<div class="b"><div style="width:${(100 * prog.i) / prog.n}%"></div></div>` : ""}</div>
    </div>`;
  },

  async ecranModes({ artiste, genre }) {
    const m = etat?.en_cours;
    artiste = artiste || (!genre && m?.artiste) || null;
    genre = genre || (artiste && m?.artiste === artiste ? m.genre : null);
    const [artistes, accueil] = await Promise.all([api("artistes"), m ? null : api("accueil")]);
    const visuel = m
      ? `<img class="q-cover" src="${h(m.pochette)}" alt="">`
      : `<div class="q-cover q-mosaique">${accueil.top.slice(0, 4).map((x) => `<img src="${h(x.pochette)}" alt="">`).join("")}</div>`;
    const options = [];
    if (artiste) options.push({ big: `100 % ${artiste}`, small: "Devine les titres de cet artiste", p: { artiste } });
    if (genre) options.push({ big: `Quiz ${genre}`, small: "Tous les artistes du genre", p: { genre } });
    options.push({ big: "Tout le catalogue", small: "500 morceaux, tous genres confondus", p: {} });
    this.options = options;
    this.el.innerHTML = `<div class="q-col">
      ${this.barre("Quiz musical")}
      ${visuel}
      <div class="q-panel q-col violet" style="min-height:auto">
        <h2 class="q-display">Choisis ton quiz</h2>
        ${options.map((o, i) => `<button class="q-btn" data-q="mode" data-i="${i}"><span class="big">${h(o.big)}</span><span class="small">${h(o.small)}</span></button>`).join("")}
        <div class="q-btn" style="cursor:default"><span class="big">Un autre artiste</span>
          <select class="champ q-select" data-q-select><option value="">Choisir…</option>${artistes.map((a) => `<option>${h(a)}</option>`).join("")}</select>
        </div>
      </div>
    </div>`;
  },

  async lancer(p) {
    this.params = p;
    const qs = p.artiste ? "artiste=" + encodeURIComponent(p.artiste) : p.genre ? "genre=" + encodeURIComponent(p.genre) : "";
    this.data = await api("quiz?" + qs);
    this.i = 0;
    this.score = 0;
    this.recap = [];
    this.question(true);
  },

  question(intro = false) {
    const q = this.data.questions[this.i];
    const n = this.data.questions.length;
    this.restant = this.DUREE;
    this.repondu = false;
    const C = 2 * Math.PI * 80;
    this.el.innerHTML = `<div class="q-col violet">
      ${this.barre(this.data.titre, { i: this.i + 1, n })}
      <div class="anneau">
        <svg viewBox="0 0 190 190"><circle class="fond" cx="95" cy="95" r="80"/><circle class="val" cx="95" cy="95" r="80" stroke-dasharray="${C}" stroke-dashoffset="0"/></svg>
        <div class="sec">${this.DUREE}</div>
        <div class="pts">${this.score} pts</div>
      </div>
      <div class="q-reponses">
        ${q.choix.map((c, i) => `<button class="q-btn rep${intro ? " grise" : ""}" data-q="rep" data-i="${i}" ${intro ? "disabled" : ""}>${h(c)}</button>`).join("")}
      </div>
      ${intro ? `<div class="modal-fond"><div class="modal">
        <button class="icon-btn" data-q="go" aria-label="Fermer">${I.retirer}</button>
        <h2 class="q-display">Comment ça marche ?</h2>
        <p>Tu as ${this.DUREE} secondes pour trouver le titre du morceau qui joue. Plus tu réponds vite, plus tu gagnes de points.</p>
        <button class="btn-go" data-q="go">C'est parti !</button>
      </div></div>` : ""}
    </div>`;
    if (!intro) this.demarrer();
  },

  async demarrer() {
    const q = this.data.questions[this.i];
    const C = 2 * Math.PI * 80;
    const val = $(".anneau .val", this.el), sec = $(".anneau .sec", this.el);
    this.audio.pause();
    api("extrait?id=" + q.morceau.id).then(({ url }) => {
      if (url && !this.repondu && this.data.questions[this.i] === q) { this.audio.src = url; this.audio.play().catch(() => {}); }
    }).catch(() => {});
    this.timer = setInterval(() => {
      this.restant -= 1;
      sec.textContent = Math.max(0, this.restant);
      val.style.strokeDashoffset = C * (1 - this.restant / this.DUREE);
      if (this.restant <= 0) this.repondre(-1);
    }, 1000);
  },

  repondre(choix) {
    if (this.repondu) return;
    this.repondu = true;
    clearInterval(this.timer);
    const q = this.data.questions[this.i];
    const bon = choix === q.bonne;
    const gain = bon ? Math.max(10, Math.round((100 * this.restant) / this.DUREE)) : 0;
    this.score += gain;
    this.recap.push({ m: q.morceau, gain });
    $$(".q-btn.rep", this.el).forEach((b, i) => {
      b.disabled = true;
      if (i === q.bonne) b.classList.add("ok");
      else if (i === choix) b.classList.add("ko");
    });
    $(".pts", this.el).textContent = `${this.score} pts`;
    if (gain) $(".anneau", this.el).insertAdjacentHTML("beforeend", `<div class="gain">+${gain}</div>`);
    this.suiteTimer = setTimeout(() => {
      this.i += 1;
      if (this.i < this.data.questions.length) this.question();
      else this.fin();
    }, 1800);
  },

  fin() {
    this.stop();
    const n = this.recap.length, bons = this.recap.filter((r) => r.gain).length;
    this.el.innerHTML = `<div class="q-col violet">
      ${this.barre(this.data.titre, { i: n, n })}
      <div class="q-fin">
        <h2 class="q-display" style="margin:20px 0 0">Score final</h2>
        <div class="score">${this.score}</div>
        <div>${bons}/${n} bonnes réponses</div>
        <div class="recap">${this.recap.map((r) => `<div class="r"><img src="${h(r.m.pochette)}" alt=""><div class="x"><div>${h(r.m.titre)}</div><div class="a">${h(r.m.artiste)}</div></div><span class="p${r.gain ? "" : " zero"}">+${r.gain}</span></div>`).join("")}</div>
        <button class="q-btn" data-q="rejouer"><span class="big">Rejouer</span></button>
        <button class="q-btn" data-q="fermer"><span class="big">Fermer</span></button>
      </div>
    </div>`;
  },
};

Quiz.el.addEventListener("click", (e) => {
  const b = e.target.closest("[data-q]");
  if (!b) return;
  const q = b.dataset.q;
  if (q === "fermer") return Quiz.fermer();
  if (q === "mode") return Quiz.lancer(Quiz.options[+b.dataset.i].p).catch((err) => toast(err.message));
  if (q === "go") {
    $(".modal-fond", Quiz.el)?.remove();
    $$(".q-btn.rep", Quiz.el).forEach((x) => { x.disabled = false; x.classList.remove("grise"); });
    return Quiz.demarrer();
  }
  if (q === "rep") return Quiz.repondre(+b.dataset.i);
  if (q === "rejouer") return Quiz.lancer(Quiz.params);
});
Quiz.el.addEventListener("change", (e) => {
  if (e.target.matches("[data-q-select]") && e.target.value) Quiz.lancer({ artiste: e.target.value }).catch((err) => toast(err.message));
});

/* ================= démarrage ================= */
(async function init() {
  try {
    [playlists, etat] = await Promise.all([api("playlists"), api("lecteur")]);
    majSidePlaylists();
    majLecteur(etat);
  } catch (err) {
    toast("Serveur injoignable : lancez python -m web.server");
  }
  routeur();
})();
