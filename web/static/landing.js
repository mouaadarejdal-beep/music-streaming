"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;
const lienArtiste = (a) => `app.html#/artiste/${encodeURIComponent(a)}`;

/* ---------- barre de navigation ---------- */
const nav = $("#nav");
const majNav = () => nav.classList.toggle("solide", scrollY > innerHeight * 0.75);
addEventListener("scroll", majNav, { passive: true });
majNav();

/* ---------- mot qui tourne dans le titre ---------- */
const MOTS = ["plus loin.", "Daft Punk.", "du jazz.", "en 60 min.", "sans pub.","sans compte."];
if (!calme) {
  let i = 0;
  const el = $("#rotatif");
  setInterval(() => {
    el.classList.remove("entree");
    el.classList.add("sortie");
    setTimeout(() => {
      i = (i + 1) % MOTS.length;
      el.textContent = MOTS[i];
      el.classList.remove("sortie");
      void el.offsetWidth; // relance l'animation
      el.classList.add("entree");
    }, 430);
  }, 2600);
}

/* ---------- apparitions au défilement ---------- */
const observateur = new IntersectionObserver((entrees) => {
  for (const e of entrees) {
    if (!e.isIntersecting) continue;
    e.target.classList.add("vu");
    observateur.unobserve(e.target);
    e.target.dispatchEvent(new CustomEvent("visible"));
  }
}, { threshold: 0.18, rootMargin: "0px 0px -40px 0px" });
const observer = (el) => observateur.observe(el);
// Lance f quand el devient visible (ou tout de suite s'il l'est déjà).
function quandVisible(el, f) {
  if (el.classList.contains("vu")) f();
  else el.addEventListener("visible", f, { once: true });
}
$$("[data-reveal]").forEach(observer);

/* ---------- compteurs ---------- */
function compter(el, cible) {
  const debut = performance.now(), duree = calme ? 1 : 1600;
  const fmt = new Intl.NumberFormat("fr-FR");
  const pas = (t) => {
    const p = Math.min(1, (t - debut) / duree);
    el.textContent = fmt.format(Math.round(cible * (1 - Math.pow(1 - p, 3))));
    if (p < 1) requestAnimationFrame(pas);
  };
  requestAnimationFrame(pas);
}

/* ---------- données ---------- */
async function charger() {
  const r = await fetch("/api/vitrine");
  if (!r.ok) throw new Error("serveur");
  return r.json();
}

function pochetteHTML(m) {
  return `<a class="pochette" href="${lienArtiste(m.artiste)}" tabindex="-1">
    <img src="${h(m.pochette)}" alt="" loading="lazy" decoding="async">
    <span class="info"><b>${h(m.titre)}</b>${h(m.artiste)}</span></a>`;
}

function murs(pochettes) {
  const n = 4, parCol = 9;
  let html = "";
  for (let c = 0; c < n; c++) {
    const lot = pochettes.slice(c * parCol, (c + 1) * parCol);
    const contenu = lot.map(pochetteHTML).join("");
    html += `<div class="colonne ${c % 2 ? "bas" : ""}" style="--duree:${46 + c * 7}s"><div class="piste">${contenu}${contenu}</div></div>`;
  }
  $("#murs").innerHTML = html;
}

function bandeau(artistes) {
  const contenu = artistes.map((a) => `<span>${h(a)}</span><i>✦</i>`).join("");
  $("#bandeau").innerHTML = contenu + contenu;
}

/* démo recherche : frappe au clavier puis résultats */
function demoRecherche(pochettes) {
  const parArtiste = {};
  for (const m of pochettes) (parArtiste[m.artiste] ||= []).push(m);
  const candidats = Object.keys(parArtiste).filter((a) => parArtiste[a].length >= 3).slice(0, 8);
  const zone = $("#demo-recherche"), frappe = $("#frappe"), res = $("#resultats");
  let k = 0;
  async function tour() {
    const artiste = candidats[k++ % candidats.length];
    res.innerHTML = "";
    frappe.textContent = "";
    for (const lettre of artiste) {
      frappe.textContent += lettre;
      await attendre(calme ? 0 : 85 + Math.random() * 60);
    }
    res.innerHTML = parArtiste[artiste].slice(0, 3).map((m, i) =>
      `<a class="resultat" href="${lienArtiste(m.artiste)}" style="--d:${i * 0.12}s"><img src="${h(m.pochette)}" alt=""><div>${h(m.titre)}</div><small>${h(m.artiste)}</small></a>`).join("");
    await attendre(3200);
    tour();
  }
  quandVisible(zone, tour);
}

/* démo file d'attente : la carte du dessus part, les autres avancent */
function demoFile(top) {
  const pile = $("#pile-cartes");
  const cartes = top.map((m) => {
    const d = document.createElement("div");
    d.className = "carte-pile";
    d.innerHTML = `<img src="${h(m.pochette)}" alt=""><div class="legende"><b>${h(m.titre)}</b>${h(m.artiste)}</div>`;
    pile.appendChild(d);
    return d;
  });
  let tete = 0;
  const placer = () => {
    cartes.forEach((c, i) => {
      const rang = (i - tete + cartes.length) % cartes.length;
      c.style.zIndex = cartes.length - rang;
      c.style.opacity = rang > 3 ? 0 : 1;
      c.style.transform = `translate(${rang * 26}px, ${-rang * 18}px) scale(${1 - rang * 0.07}) rotate(${rang * 3}deg)`;
    });
  };
  placer();
  if (calme) return;
  setInterval(() => {
    const partante = cartes[tete];
    partante.style.transform = "translate(-140%, 30px) rotate(-18deg)";
    partante.style.opacity = 0;
    setTimeout(() => { tete = (tete + 1) % cartes.length; placer(); }, 650);
  }, 2600);
}

/* démo 60 min : barres et blocs de durées */
function demoP60(p60) {
  const zone = $("#demo-p60");
  const couleurs = ["#a238ff", "#7b5cff", "#f36bff", "#c79bff", "#5b3fd9"];
  let html = "";
  for (let i = 0; i < 16; i++) {
    const f = 2 + ((i * 7) % 5);
    html += `<i style="--f:${f};--h:${40 + ((i * 37) % 60)}%;--c:${couleurs[i % couleurs.length]};--d:${0.25 + i * 0.07}s"></i>`;
  }
  $("#p60-blocs").innerHTML = html;
  const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  $("#p60-dp").textContent = mmss(p60.duree);
  $("#p60-nb").textContent = `${p60.nb} titres`;
  $("#barre-dp").dataset.remplir = p60.duree / p60.limite;
  quandVisible(zone, () => {
    $$(".p60-barre", zone).forEach((b) => b.style.setProperty("--rempli", b.dataset.remplir));
  });
}

/* démo graphe : artistes reliés, un chemin surligné */
function demoGraphe(pochettes, artistes) {
  const svg = $("#graphe");
  const choisis = artistes.slice(0, 7).map((a) => ({ nom: a, pochette: pochettes.find((m) => m.artiste === a)?.pochette || "" }));
  const pos = [[90, 90], [260, 60], [430, 110], [140, 250], [300, 200], [450, 300], [250, 340]];
  const aretes = [[0, 1], [1, 2], [0, 3], [1, 4], [3, 4], [4, 2], [4, 5], [3, 6], [6, 5], [2, 5]];
  const chemin = new Set(["0-1", "1-4", "4-5"]);
  let s = `<defs>${choisis.map((_, i) => `<clipPath id="c${i}"><circle cx="${pos[i][0]}" cy="${pos[i][1]}" r="34"/></clipPath>`).join("")}</defs>`;
  s += aretes.map(([a, b]) => `<line class="${chemin.has(`${a}-${b}`) ? "chemin" : ""}" x1="${pos[a][0]}" y1="${pos[a][1]}" x2="${pos[b][0]}" y2="${pos[b][1]}"/>`).join("");
  s += choisis.map((x, i) => `<g class="noeud" style="--d:${-i * 0.7}s">
      <image href="${h(x.pochette)}" x="${pos[i][0] - 34}" y="${pos[i][1] - 34}" width="68" height="68" clip-path="url(#c${i})" preserveAspectRatio="xMidYMid slice"/>
      <circle class="anneau-noeud ${[0, 1, 4, 5].includes(i) ? "actif" : ""}" cx="${pos[i][0]}" cy="${pos[i][1]}" r="34"/>
      <text x="${pos[i][0]}" y="${pos[i][1] + 54}">${h(x.nom.length > 16 ? x.nom.slice(0, 15) + "…" : x.nom)}</text>
    </g>`).join("");
  svg.innerHTML = s;
}

/* démo quiz : compte à rebours et bonne réponse */
function demoQuiz(top) {
  const rep = $("#q-rep"), sec = $("#q-sec"), pts = $("#q-pts"), val = $(".quiz .anneau .val");
  const C = 502.65;
  let score = 0, q = 0;
  function manche() {
    const titres = top.slice(0, 4).map((m) => m.titre);
    const bonne = q % titres.length;
    const ordre = [...titres.keys()].sort(() => Math.random() - 0.5);
    rep.innerHTML = ordre.map((i) => `<div data-i="${i}">${h(titres[i])}</div>`).join("");
    let t = 30;
    sec.textContent = t;
    val.style.transition = "none";
    val.style.strokeDashoffset = 0;
    void val.offsetWidth;
    val.style.transition = "";
    const repondA = 30 - (4 + Math.floor(Math.random() * 6));
    const minuteur = setInterval(() => {
      t -= 1;
      sec.textContent = t;
      val.style.strokeDashoffset = C * (1 - t / 30);
      if (t <= repondA) {
        clearInterval(minuteur);
        $(`[data-i="${bonne}"]`, rep)?.classList.add("ok");
        score += Math.round((100 * t) / 30);
        pts.textContent = `${score} pts`;
        q += 1;
        setTimeout(manche, 2200);
      }
    }, calme ? 300 : 1000);
  }
  $("#quiz").addEventListener("visible", manche, { once: true });
  observer($("#quiz"));
}

/* tuiles des genres : mosaïque de pochettes */
const NOMS_GENRES = { Pop: "Pop", Rock: "Rock", Jazz: "Jazz", "Hip-Hop": "Hip-hop", Classical: "Classique", Electronic: "Électro" };
const TEINTES = { Pop: "#f36bff", Rock: "#ff5a5a", Jazz: "#ffb547", "Hip-Hop": "#7b5cff", Classical: "#3fb8ff", Electronic: "#a238ff" };
function grilleGenres(pochettes, nbParGenre) {
  const parGenre = {};
  for (const m of pochettes) (parGenre[m.genre] ||= []).push(m);
  $("#grille-genres").innerHTML = Object.keys(NOMS_GENRES).filter((g) => parGenre[g]).map((g, i) => `
    <a class="tuile-genre" href="app.html#/genre/${encodeURIComponent(g)}" data-reveal style="--d:${(i % 3) * 0.08}s;--teinte:${TEINTES[g]}">
      <div class="mosaique">${parGenre[g].slice(0, 4).map((m) => `<img src="${h(m.pochette)}" alt="" loading="lazy">`).join("")}</div>
      <div class="voile"></div>
      <div class="tuile-texte"><h4>${h(NOMS_GENRES[g])}</h4><span>${nbParGenre[g] ?? parGenre[g].length} morceaux</span></div>
      <span class="tuile-play"><svg viewBox="0 0 24 24"><path d="M8 5l11 7-11 7z" fill="currentColor"/></svg></span>
    </a>`).join("");
  $$(".tuile-genre").forEach(observer);
}

/* pochettes flottantes du dernier écran */
function final(pochettes) {
  const zone = $("#final-pochettes");
  const places = [[4, 12], [16, 62], [30, 8], [74, 10], [86, 56], [64, 70], [8, 78], [90, 22]];
  zone.innerHTML = places.map(([x, y], i) => {
    const m = pochettes[(60 + i * 3) % pochettes.length];
    return `<img src="${h(m.pochette)}" alt="" loading="lazy" style="left:${x}%;top:${y}%;--t:${90 + (i % 3) * 40}px;--duree:${6 + i}s;--dx:${(i % 2 ? 1 : -1) * 18}px;--dy:${(i % 3 ? -1 : 1) * 22}px;--r:${(i % 2 ? 1 : -1) * 6}deg">`;
  }).join("");
}

const attendre = (ms) => new Promise((r) => setTimeout(r, ms));

// Lien direct vers une section (/#quiz) : la page a changé de hauteur pendant
// le chargement, on se replace donc sur la bonne section, sans animation.
function allerAncre() {
  const cible = location.hash.length > 1 && document.getElementById(location.hash.slice(1));
  if (!cible) return;
  document.documentElement.style.scrollBehavior = "auto";
  cible.scrollIntoView();
  document.documentElement.style.scrollBehavior = "";
}

/* ---------- démarrage ---------- */
charger().then((d) => {
  murs(d.pochettes);
  bandeau(d.artistes);
  $$("[data-compteur]").forEach((el) => {
    const cible = el.dataset.compteur.split(".").reduce((o, k) => o[k], d);
    el.addEventListener("visible", () => compter(el, cible), { once: true });
    observer(el);
  });
  demoRecherche(d.pochettes);
  demoFile(d.top);
  demoP60(d.p60);
  demoGraphe(d.pochettes, d.artistes);
  demoQuiz(d.top);
  grilleGenres(d.pochettes, d.par_genre);
  final(d.pochettes);
  allerAncre();
}).catch(() => {
  $("#murs").innerHTML = "";
  $(".hero-sous").insertAdjacentHTML("afterend", '<p class="hero-sous" style="color:#ffb3bb">Le serveur ne répond pas : lance <code>python -m web.server</code>.</p>');
});
