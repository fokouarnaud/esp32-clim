// Partie vivante des pages du jeu : figure animée et cliquable, onglets, chrono, aide, parallaxe.
// Le serveur calcule tout (manche, indices, notation) ; ce script ne fait qu'afficher. Sans JavaScript,
// le jeu reste jouable par les formulaires (onglets en liens, indices en POST classiques).
"use strict";
(() => {
  const T = JSON.parse(document.getElementById("textes-js")?.textContent || "{}");
  const fmt = (modele, params) => modele.replace(/%\((\w+)\)s/g, (tout, nom) => (nom in params ? params[nom] : tout));
  const reduit = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ns = "http://www.w3.org/2000/svg";

  // ---------------------------------------------------------------- thème (suit le téléphone)
  const theme = matchMedia("(prefers-color-scheme: light)");
  const appliquerTheme = () => { document.body.dataset.theme = theme.matches ? "light" : "dark"; };
  theme.addEventListener("change", appliquerTheme);
  appliquerTheme();

  // ---------------------------------------------------------------- aide (ouverte à la première visite de la carte)
  // G19 : rien dans le navigateur ; le serveur marque la première visite dans la session (base SQLite).
  const aide = document.getElementById("aide");
  // ouverture sur le titre (et non sur le bouton du bas, qui faisait défiler la fenêtre jusqu'en bas sur téléphone)
  const ouvrirAide = () => { aide.showModal(); aide.scrollTop = 0; aide.querySelector("#titre-aide")?.focus(); };
  document.querySelector("[data-ouvrir-aide]")?.addEventListener("click", ouvrirAide);
  // un clic sur le fond assombri (hors du cadre) ferme l'aide
  aide?.addEventListener("click", (e) => {
    const r = aide.getBoundingClientRect();
    if (e.target === aide && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) aide.close();
  });
  if (aide && document.body.hasAttribute("data-aide-auto")) ouvrirAide();

  // ---------------------------------------------------------------- confirmations
  document.addEventListener("submit", (ev) => {
    const msg = ev.target.dataset?.confirmer;
    if (msg && !confirm(msg)) ev.preventDefault();
  });

  // ---------------------------------------------------------------- chrono
  const chrono = document.querySelector("[data-chrono]");
  if (chrono) {
    const debut = Number(chrono.dataset.debut);
    const tic = () => {
      const s = Math.max(0, Math.round((Date.now() - debut) / 1000));
      chrono.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    };
    tic();
    setInterval(tic, 1000);
  }

  // ---------------------------------------------------------------- onglets (sans rechargement)
  const ongletActif = () => document.querySelector('.onglet[aria-selected="true"]')?.dataset.onglet || "mesure";
  document.addEventListener("click", (ev) => {
    const a = ev.target.closest?.(".onglet[data-onglet]");
    if (!a) return;
    ev.preventDefault();
    const fam = a.dataset.onglet;
    document.querySelectorAll(".onglet[data-onglet]").forEach((o) => o.setAttribute("aria-selected", String(o === a)));
    document.querySelectorAll(".onglet-contenu").forEach((p) => { p.hidden = p.id !== `contenu-${fam}`; });
    history.replaceState(null, "", `?onglet=${fam}`);
  });

  // ---------------------------------------------------------------- parallaxe du décor de la carte
  const plans = [...document.querySelectorAll(".decor-plan")];
  if (plans.length) {
    let id = 0;
    const poser = () => {
      id = 0;
      const y = reduit() ? 0 : scrollY;
      const marge = (plans[0].getBoundingClientRect().height || 0) * (0.47 / 1.47);
      for (const p of plans) p.style.transform = `translate3d(0, ${(-Math.min(y * Number(p.dataset.vitesse), marge)).toFixed(1)}px, 0)`;
    };
    addEventListener("scroll", () => { if (!id) id = requestAnimationFrame(poser); }, { passive: true });
    poser();
  }

  // ---------------------------------------------------------------- formulaires de compte
  // mot de passe : bouton Afficher / Masquer (texte, pas seulement une icône)
  document.querySelectorAll('.formulaire input[type="password"]').forEach((champ) => {
    const boite = document.createElement("div");
    boite.className = "mdp";
    champ.before(boite); boite.append(champ);
    const b = document.createElement("button");
    b.type = "button"; b.className = "mdp-voir";
    b.setAttribute("aria-controls", champ.id); b.setAttribute("aria-pressed", "false");
    b.textContent = T.mdp_afficher;
    b.addEventListener("click", () => {
      const voir = champ.type === "password";
      champ.type = voir ? "text" : "password";
      b.setAttribute("aria-pressed", String(voir));
      b.textContent = voir ? T.mdp_masquer : T.mdp_afficher;
      champ.focus();
    });
    boite.append(b);
  });
  // envoi : un seul clic, état visible
  document.querySelectorAll("form.formulaire").forEach((f) => f.addEventListener("submit", () => {
    const b = f.querySelector("[data-envoi]");
    if (!b) return;
    b.dataset.texte = b.textContent;
    b.setAttribute("aria-busy", "true"); b.disabled = true; b.textContent = T.envoi;
  }));
  // après un envoi refusé : le curseur va au premier champ à corriger
  document.querySelector('.formulaire [aria-invalid="true"]')?.focus();
  // retour arrière (cache du navigateur) : le bouton redevient utilisable
  addEventListener("pageshow", () => document.querySelectorAll("[data-envoi][aria-busy]").forEach((b) => {
    b.removeAttribute("aria-busy"); b.disabled = false; b.textContent = b.dataset.texte || b.textContent;
  }));

  // ---------------------------------------------------------------- hors ligne (US-H3.31) : relire les pages vues
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
  const bandeauReseau = document.querySelector(".bandeau-hors-ligne");
  const majReseau = () => { if (bandeauReseau) bandeauReseau.hidden = navigator.onLine; };
  addEventListener("offline", majReseau);
  addEventListener("online", majReseau);
  majReseau();

  // ---------------------------------------------------------------- figure
  const conteneur = document.querySelector("[data-figure]");
  const donnees = JSON.parse(document.getElementById("etat-figure")?.textContent || "null");
  if (!conteneur || !donnees) return;
  // US-H3.33 : figure masquée (carte au téléphone) = SVG de 285 Ko jamais téléchargé ni rastérisé
  const affichee = conteneur.checkVisibility ? conteneur.checkVisibility() : conteneur.offsetParent !== null;
  if (!affichee) return;
  // US-H3.32 : la figure n'est plus recopiée dans la page ; elle est téléchargée une fois puis gardée en cache
  const chargee = conteneur.querySelector("svg") ? Promise.resolve()
    : fetch(conteneur.dataset.src, { credentials: "same-origin" })
      .then((r) => (r.ok ? r.text() : Promise.reject(r.status)))
      .then((texte) => { conteneur.innerHTML = texte; });
  chargee.then(() => figure(conteneur.querySelector("svg"))).catch(() => conteneur.setAttribute("data-indisponible", ""));

  function figure(svg) {
    const etat = donnees.etat;
    const scene = conteneur.closest("figure");
    const urlIndice = scene?.dataset.urlIndice;
    // page d'intervention (US-H3.11) : un organe mène à ses gestes, le manifold compris
    const enIntervention = scene?.dataset.intervention !== undefined;

    /** Organes déjà touchés ou regardés : lus dans le panneau d'indices (boutons marqués « vu »). */
    const revele = () => {
      if (!donnees.interactif || donnees.tout_visible) return null;  // N0 : l'armoire saine se voit en entier
      const lire = (fam) => new Set([...document.querySelectorAll(`#contenu-${fam} [data-ouvert]`)].map((b) => b.dataset.cible));
      return { toucher: lire("toucher"), visuel: lire("visuel") };
    };
    let vus = revele();
    let enveloppe = null;  // défini une fois la figure affichée (boîtes des organes)
    const voit = (code) => !vus || vus.visuel.has(code);
    const touche = (code) => !vus || vus.toucher.has(code);

    /** Remplace le tracé d'un chemin par sa portion [de, a] (fractions de la longueur du tracé complet). */
    function couper(p, de, a) {
      if (!p.dataset.complet) p.dataset.complet = p.getAttribute("d") || "";
      p.setAttribute("d", p.dataset.complet);
      const l = p.getTotalLength();
      if (!l || a <= de) { p.setAttribute("d", ""); return; }
      const pts = [];
      for (let d = de * l; d < a * l; d += 1.5) { const q = p.getPointAtLength(d); pts.push(`${q.x.toFixed(1)} ${q.y.toFixed(1)}`); }
      const q = p.getPointAtLength(a * l); pts.push(`${q.x.toFixed(1)} ${q.y.toFixed(1)}`);
      p.setAttribute("d", "M" + pts.join("L"));
    }

    /** Liquide dans le serpentin : un segment par pas du profil de titre de vapeur, d'autant plus épais qu'il
     *  reste de liquide (1 − x). NORMAL : 80 % de liquide à l'entrée, plus rien au front d'évaporation. */
    function liquide(montrer) {
      const base = svg.querySelector(".jeu-flux-serpentin");
      if (!base) return;
      let g = svg.querySelector(".jeu-liquide");
      if (!g) { g = document.createElementNS(ns, "g"); g.setAttribute("class", "jeu-liquide"); base.before(g); }
      g.replaceChildren();
      const profil = donnees.titre || [];
      if (!montrer || profil.length < 2) return;
      const trace = document.createElementNS(ns, "path");
      trace.setAttribute("d", base.dataset.complet || base.getAttribute("d"));
      g.append(trace);
      trace.setAttribute("visibility", "hidden");
      const l = trace.getTotalLength();
      const n = profil.length - 1;
      for (let k = 0; k < n; k++) {
        const part = 1 - (profil[k] + profil[k + 1]) / 2;  // fraction de liquide au milieu du segment
        if (part <= 0.005) continue;
        const pts = [];
        for (let d = (k / n) * l; d <= ((k + 1) / n) * l + 0.01; d += 1.5) {
          const q = trace.getPointAtLength(Math.min(d, l)); pts.push(`${q.x.toFixed(1)} ${q.y.toFixed(1)}`);
        }
        const seg = document.createElementNS(ns, "path");
        seg.setAttribute("class", "jeu-liquide-seg");
        seg.setAttribute("d", "M" + pts.join("L"));
        seg.style.strokeWidth = (0.3 + 6.2 * part).toFixed(2);  // 80 % de liquide : 5,3 ; front : 0,3
        g.append(seg);
      }
      trace.remove();
    }

    /** US-H3.28 (version légère, G38) : désigne les organes déjà touchés (rond plein) ou regardés (anneau).
     *  Repères fixes, posés une fois par mise à jour : aucune animation (NJ14). */
    function marquer() {
      if (!enveloppe || !vus) return;
      let g = svg.querySelector(".jeu-reperes");
      if (!g) { g = document.createElementNS(ns, "g"); g.setAttribute("class", "jeu-reperes"); g.setAttribute("aria-hidden", "true"); svg.append(g); }
      g.replaceChildren();
      for (const [famille, codes] of [["toucher", vus.toucher], ["visuel", vus.visuel]]) {
        for (const code of codes) {
          const b = enveloppe(code);
          if (!b) continue;
          const c = document.createElementNS(ns, "circle");
          c.setAttribute("class", "jeu-repere");
          c.dataset.famille = famille;
          c.setAttribute("cx", (b.x + b.width - (famille === "visuel" ? 12 : 0)).toFixed(1));
          c.setAttribute("cy", b.y.toFixed(1));
          c.setAttribute("r", "4");
          g.append(c);
        }
      }
    }

    function maj() {
      flux = null;
      svg.querySelectorAll("[data-organe]").forEach((g) => {
        const code = g.dataset.organe;
        if (touche(code)) g.dataset.teinte = etat.teintes[code]; else delete g.dataset.teinte;
      });
      svg.querySelectorAll("[data-organe-givre]").forEach((g) => {
        const code = g.dataset.organeGivre;
        // givre de l'évaporateur : partie de la zone liquide / vapeur, toujours dessiné (filtre, aspiration : indices)
        g.dataset.niveau = code === "EVA" || voit(code) ? etat.givre[code] || "aucun" : "aucun";
      });
      svg.querySelectorAll("[data-organe-huile]").forEach((g) => {
        g.toggleAttribute("data-visible", voit(g.dataset.organeHuile) && etat.huile.includes(g.dataset.organeHuile));
      });
      if (voit("CDS") && etat.encrasse) svg.dataset.encrasse = etat.encrasse; else delete svg.dataset.encrasse;
      if (voit("ASP") && etat.sondes_debranchees.length) svg.dataset.sondeDebranchee = etat.sondes_debranchees[0]; else delete svg.dataset.sondeDebranchee;
      // zone liquide / vapeur du serpentin : toujours dessinée, à tous les niveaux (trait épais à l'entrée côté
      // capillaire, de plus en plus fin vers l'aspiration, puis vapeur surchauffée après le front d'évaporation).
      // Le givre et les teintes au toucher restent des indices à ouvrir.
      const ebullition = svg.querySelector(".jeu-flux-serpentin");
      const surchauffe = svg.querySelector(".jeu-flux-surchauffe");
      if (!svg.hasAttribute("data-front-visible")) {  // tracés calculés une fois : ils ne dépendent que du cas joué
        svg.toggleAttribute("data-front-visible", true);
        svg.querySelectorAll(".jeu-front, .jeu-serpentin-givre").forEach((p) => { p.removeAttribute("pathLength"); couper(p, 0, etat.front_evaporation); });
      }
      if (ebullition && surchauffe && !ebullition.dataset.dessine) {
        ebullition.dataset.dessine = "";
        ebullition.dataset.phase = "evaporation";
        couper(ebullition, 0, etat.front_evaporation);
        if (!surchauffe.dataset.complet) surchauffe.dataset.complet = ebullition.dataset.complet;
        couper(surchauffe, etat.front_evaporation, 1);
        surchauffe.dataset.phase = "vapeur-surchauffee";  // après le front : vapeur sèche qui se réchauffe
        liquide(true);
      }
      svg.dataset.alimentation = voit("CMP") ? etat.alimentation : "normale";
      const porte = svg.querySelector("[data-porte]");
      if (porte) porte.style.transform = voit("PORTE") && etat.porte_ouverte ? "translate(10px, 6px)" : "";
    }

    // ---------------------------------------------------------------- horloge de la figure
    // Flux pointillés et hélices avancent ensemble, ~12 fois par seconde : la figure (≈ 800 tracés) n'est
    // redessinée qu'une fois par pas. Une animation CSS continue la redessinait 60 fois par seconde et
    // occupait tout le fil principal d'un téléphone d'entrée de gamme : le défilement ne suivait plus le doigt.
    // Pause pendant un geste (toucher, défilement), hors de l'écran, onglet caché ou animations réduites.
    // Gouverneur, comme dans un moteur de jeu : au premier démarrage, la cadence réelle est mesurée pendant
    // SONDE_MS ; sous FPS_MIN, l'appareil ne tient pas le budget (sur un Infinix X6525D, chaque pas fait
    // re-rastériser la figure par le GPU en ~700 ms et le geste du doigt attend) : la figure reste fixe.
    // Le bouton « Animer la figure » permet de forcer l'animation, « Arrêter l'animation » de la couper.
    const IMAGE_MS = 80;
    const SONDE_MS = 1000;
    const CHAUFFE_MS = 2000;
    const ECHECS_MAX = 2;
    const FPS_MIN = 40;
    const PERIODE_FLUX_MS = 1200;  // un motif de pointillés parcouru en 1,2 s (3,6 s en sous-tension)
    const CALME_MS = 250;          // reprise 250 ms après la fin du geste
    const ventilos = [...svg.querySelectorAll("[data-ventilateur]")].map((el) => ({ el, vue: 0 }));
    const pasDe = new WeakMap();
    const pas = (el) => {  // longueur d'un motif (--pas du CSS), relue seulement si la phase change
      const phase = el.dataset.phase || "";
      let c = pasDe.get(el);
      if (!c || c.phase !== phase) { c = { phase, v: parseFloat(getComputedStyle(el).getPropertyValue("--pas")) || 9 }; pasDe.set(el, c); }
      return c.v;
    };
    // flux de la figure et de la légende : liste mise en cache (aucune recherche ni allocation à chaque pas),
    // vidée quand la figure ou la légende change
    let flux = null;
    const listeFlux = () => flux ??= [...document.querySelectorAll(".jeu-flux")].map((el) => ({ el, figure: svg.contains(el) }));
    let visible = false, doigt = false, geste = false, attente = 0, finGeste = 0;
    // US-H3.33 : figure fixe par défaut au téléphone et sur appareil modeste (Chrome figé chez un testeur,
    // 11/12/2026) ; le bouton « Animer la figure » la lance. Seuils dans regles_jeu.json (figure).
    const modeste = innerWidth < Number(conteneur.dataset.largeurAnimation)
      || (navigator.hardwareConcurrency || 8) <= Number(conteneur.dataset.coeursFixe)
      || (navigator.deviceMemory || 8) <= Number(conteneur.dataset.memoireFixe);
    let anime = !modeste, sondee = false, choixManuel = false;
    // Animation laissée tournante : arrêt après DUREE_MAX_MS de temps animé (les pauses ne comptent pas).
    // Horloge propre : elle n'avance que pendant l'animation, la reprise repart de la même phase.
    const DUREE_MAX_MS = (Number(conteneur.dataset.dureeMax) || 60) * 1000;
    let horloge = 0, dernier = 0, animeMs = 0;
    const actif = () => anime && visible && !doigt && !geste && !document.hidden && !reduit();
    let majBouton = () => {};
    /** Sonde : compte les images réellement produites pendant que la figure s'anime.
     *  Mesure après la chauffe du chargement (premier affichage de la page, rastérisation initiale), et
     *  ECHECS_MAX mesures lentes de suite avant de figer : un accroc isolé ne coupe pas l'animation. */
    let echecs = 0;
    const sonder = () => {
      if (sondee) return;  // aussi après « Animer la figure » : un téléphone lent ne doit jamais se figer
      sondee = true;
      setTimeout(() => {
        let n = 0, t0 = 0;
        const compter = (t) => {
          if (!actif()) { sondee = false; return; }  // geste, onglet caché… : mesure à refaire plus tard
          if (!t0) t0 = t;
          n++;
          if (t - t0 < SONDE_MS) { requestAnimationFrame(compter); return; }
          if ((n - 1) * 1000 / (t - t0) >= FPS_MIN) return;  // l'appareil tient le budget
          if (++echecs < ECHECS_MAX) { sondee = false; sonder(); return; }  // nouvelle mesure
          arreter(choixManuel ? T.tropLent : "");
        };
        if (actif()) requestAnimationFrame(compter); else sondee = false;
      }, echecs ? 0 : CHAUFFE_MS);
    };
    /** Arrêt : on rend les styles posés à chaque pas et on vide les listes en cache (rien ne reste en mémoire). */
    function liberer() {
      for (const f of flux || []) f.el.style.removeProperty("stroke-dashoffset");
      flux = null; dernier = 0;
    }
    function arreter(message) {
      anime = false; clearTimeout(attente); attente = 0; liberer(); majBouton();
      if (message) annoncer(message);
    }
    const image = (temps) => {
      attente = 0;
      if (!actif()) { dernier = 0; return; }
      const dt = dernier ? Math.min(temps - dernier, 2 * IMAGE_MS) : 0;  // un saut (onglet repris) ne compte pas
      dernier = temps; horloge += dt; animeMs += dt;
      if (animeMs >= DUREE_MAX_MS) { arreter(T.pause); return; }
      const lent = svg.dataset.alimentation === "sous_tension" ? 3 : 1;
      for (const f of listeFlux()) {
        f.el.style.strokeDashoffset = (-((horloge / (PERIODE_FLUX_MS * (f.figure ? lent : 1))) % 1) * pas(f.el)).toFixed(2);
      }
      for (const v of ventilos) {
        const code = v.el.dataset.ventilateur;
        if (voit(code) && etat.ventilateurs[code] === "arret") continue;
        const vues = v.el.children;
        vues[v.vue].setAttribute("hidden", "");
        v.vue = (v.vue + 1) % vues.length;
        vues[v.vue].removeAttribute("hidden");
      }
      attente = setTimeout(() => requestAnimationFrame(image), IMAGE_MS);
    };
    const relancer = () => { if (!attente && actif()) { attente = setTimeout(() => requestAnimationFrame(image), 0); sonder(); } };
    const pendantGeste = () => {
      geste = true;
      clearTimeout(finGeste);
      finGeste = setTimeout(() => { geste = false; relancer(); }, CALME_MS);
    };
    // doigt posé : pause jusqu'à ce qu'il se lève, même immobile (le glissé peut commencer à tout instant)
    addEventListener("touchstart", () => { doigt = true; }, { passive: true });
    const leve = (ev) => { if (!ev.touches.length) { doigt = false; pendantGeste(); } };
    addEventListener("touchend", leve, { passive: true });
    addEventListener("touchcancel", leve, { passive: true });
    addEventListener("scroll", pendantGeste, { passive: true });
    document.addEventListener("visibilitychange", relancer);
    matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", relancer);
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; relancer(); }).observe(svg);

    const legende = scene?.querySelector(".scene-legende");
    const annoncer = (txt) => { const l = document.getElementById("annonce"); if (l) l.textContent = txt; };

    /** Ouvre l'indice « toucher » (ou « regarder » si cet onglet est actif) d'un organe, via htmx. */
    function inspecter(code) {
      if (enIntervention) {
        const groupe = document.getElementById(`gestes-${code}`);
        if (!groupe) { annoncer(T.aucun_geste || ""); return; }
        groupe.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
        groupe.focus({ preventScroll: true });
        groupe.toggleAttribute("data-surligne", true);
        setTimeout(() => groupe.removeAttribute("data-surligne"), 1500);
        return;
      }
      // US-H3.36 : en tournée, l'organe a sa carte (regarder / toucher) : on y va et on l'ouvre
      const constat = document.getElementById(`constat-${code}`);
      if (constat) {
        constat.closest("fieldset")?.scrollIntoView({ behavior: reduit() ? "auto" : "smooth", block: "center" });
        constat.querySelector(".constat-ouvrir")?.click();
        return;
      }
      if (!urlIndice || !window.htmx) return;
      const famille = ongletActif() === "visuel" ? "visuel" : "toucher";
      const jeton = JSON.parse(document.body.getAttribute("hx-headers") || "{}")["X-CSRFToken"];
      htmx.ajax("POST", urlIndice, { target: "#panneau-indices", swap: "outerHTML", values: { famille, cible: code, onglet: famille },
        headers: { "X-CSRFToken": jeton } });
    }

    if (donnees.interactif) {
      // au doigt : un toucher à côté d'une pièce fine (capillaire, filtre) cherche l'organe le plus proche (14 px)
      const organeA = (x, y) => document.elementsFromPoint(x, y).map((e) => e.closest?.("[data-organe]")?.dataset.organe).find(Boolean);
      svg.addEventListener("click", (ev) => {
        let code = ev.target.closest("[data-organe]")?.dataset.organe;
        for (let k = 0; !code && k < 16; k++) {
          const a = (k % 8) * (Math.PI / 4), r = k < 8 ? 7 : 14;
          code = organeA(ev.clientX + r * Math.cos(a), ev.clientY + r * Math.sin(a));
        }
        if (code && (code !== "MANIFOLD" || enIntervention)) inspecter(code);
      });
      // US-H3.33 : seul l'organe quitté et l'organe survolé changent (avant : tous les groupes, toute la figure restylée)
      let survole = null;
      const marquerSurvol = (code, oui) => { if (code) svg.querySelectorAll(`[data-organe="${code}"]`).forEach((g) => g.toggleAttribute("data-survol", oui)); };
      svg.addEventListener("pointerover", (ev) => {
        const code = ev.target.closest("[data-organe]")?.dataset.organe || null;
        if (code === survole) return;
        marquerSurvol(survole, false);
        marquerSurvol(code, true);
        survole = code;
        if (code && T.organe) annoncer(T.organe[code]);
      });
      // après chaque indice ouvert : la figure révèle ce qui a été touché ou regardé
      document.body.addEventListener("htmx:afterSettle", () => { vus = revele(); maj(); marquer(); });
    }

    // Une fois la figure affichée : recadrage, cibles clavier par organe, zoom évaporateur, légende.
    requestAnimationFrame(() => {
      maj();
      svg.removeAttribute("role");
      svg.setAttribute("aria-hidden", "true");
      let vueComplete = svg.getAttribute("viewBox");
      const tout = svg.getBBox();
      if (tout.width && tout.height) {
        vueComplete = [tout.x - 6, tout.y - 6, tout.width + 12, tout.height + 12].map((v) => v.toFixed(1)).join(" ");
        svg.setAttribute("viewBox", vueComplete);
      }
      enveloppe = (code) => {
        let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
        svg.querySelectorAll(`[data-organe="${code}"]`).forEach((g) => {
          const b = g.getBBox();
          if (!b.width && !b.height) return;
          x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height);
        });
        return Number.isFinite(x0) ? { x: x0, y: y0, width: x1 - x0, height: y1 - y0 } : null;
      };
      if (donnees.interactif) {
        svg.removeAttribute("aria-hidden");
        svg.setAttribute("role", "group");
        svg.setAttribute("aria-label", T.organes || "");
        const calque = document.createElementNS(ns, "g");
        calque.setAttribute("class", "jeu-cibles");
        for (const code of Object.keys(T.organe || {})) {
          if (code === "MANIFOLD" && !enIntervention) continue;
          const b = enveloppe(code);
          if (!b) continue;
          const r = document.createElementNS(ns, "rect");
          for (const [k, v] of Object.entries({ x: b.x - 3, y: b.y - 3, width: b.width + 6, height: b.height + 6, rx: 6, tabindex: 0, role: "button" })) r.setAttribute(k, String(v));
          r.setAttribute("aria-label", T.organe[code]);
          r.dataset.cible = code;
          r.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); inspecter(code); } });
          r.addEventListener("focus", () => annoncer(fmt(T.inspecter, { organe: T.organe[code] })));
          calque.append(r);
        }
        svg.append(calque);
      }
      marquer();
      const eva = enveloppe("EVA");
      if (eva && legende) {
        const bouton = document.createElement("button");
        bouton.className = "bouton bouton-zoom";
        bouton.type = "button";
        bouton.setAttribute("aria-pressed", "false");
        bouton.textContent = T.zoom;
        const [fx, fy, fw, fh] = vueComplete.split(" ").map(Number);
        const cible = [eva.x - 40, eva.y - 30, eva.width + 80, (eva.width + 80) * (fh / fw)];
        let zoomId = 0;
        bouton.addEventListener("click", () => {
          const zoome = bouton.getAttribute("aria-pressed") !== "true";
          bouton.setAttribute("aria-pressed", String(zoome));
          bouton.textContent = zoome ? T.ensemble : T.zoom;
          const de = svg.getAttribute("viewBox").split(" ").map(Number);
          const vers = zoome ? cible : [fx, fy, fw, fh];
          cancelAnimationFrame(zoomId);
          const t0 = performance.now(), duree = reduit() ? 0 : 450;
          const pas = (temps) => {
            const k = duree ? Math.min(1, (temps - t0) / duree) : 1;
            const e = 1 - Math.pow(1 - k, 3);
            svg.setAttribute("viewBox", de.map((v, i) => (v + (vers[i] - v) * e).toFixed(1)).join(" "));
            if (k < 1) zoomId = requestAnimationFrame(pas);
          };
          zoomId = requestAnimationFrame(pas);
        });
        legende.after(bouton);
      }
      if (legende) {
        const bouton = document.createElement("button");
        bouton.className = "bouton bouton-animation";
        bouton.type = "button";
        majBouton = () => { bouton.textContent = anime ? T.arreter : T.animer; bouton.hidden = reduit(); };
        bouton.addEventListener("click", () => {
          choixManuel = true;
          if (anime) { arreter(""); return; }
          anime = true; animeMs = 0; echecs = 0; sondee = false; majBouton(); relancer();
        });
        matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", majBouton);
        majBouton();
        (scene.querySelector(".bouton-zoom") || legende).after(bouton);
      }
      if (scene) scene.append(legendeFlux());
      flux = null;
    });

    /** Légende : forme du flux par état du fluide, teintes au toucher. */
    function legendeFlux() {
      const boite = document.createElement("details");
      boite.className = "legende-boite";
      boite.open = matchMedia("(min-width: 960px)").matches;
      const resume = document.createElement("summary");
      resume.textContent = T.legende_titre;
      const liste = document.createElement("ul");
      liste.className = "legende-figure";
      liste.setAttribute("aria-label", T.legende_aria);
      boite.append(resume, liste);
      for (const [phase, texte] of Object.entries(T.phase || {})) {
        const li = document.createElement("li");
        const s = document.createElementNS(ns, "svg");
        s.setAttribute("viewBox", "0 0 36 8"); s.setAttribute("class", "legende-trait"); s.setAttribute("aria-hidden", "true");
        const p = document.createElementNS(ns, "path");
        p.setAttribute("class", phase === "liquide-evap" ? "jeu-liquide-seg" : "jeu-flux");
        p.setAttribute("data-phase", phase);
        p.setAttribute("d", phase === "liquide-evap" ? "M2 4L34 4" : "M2 4H34");
        s.append(p);
        li.append(s, document.createTextNode(texte));
        liste.append(li);
      }
      for (const [teinte, texte] of Object.entries(T.teinte || {})) {
        const li = document.createElement("li");
        const pastille = document.createElement("span");
        pastille.className = "pastille"; pastille.dataset.teinte = teinte; pastille.setAttribute("aria-hidden", "true");
        li.append(pastille, document.createTextNode(fmt(T.legende_toucher, { teinte: texte })));
        liste.append(li);
      }
      if (vus) for (const famille of ["toucher", "visuel"]) {  // repères des organes déjà inspectés (US-H3.28)
        const li = document.createElement("li");
        const s = document.createElementNS(ns, "svg");
        s.setAttribute("viewBox", "0 0 12 12"); s.setAttribute("class", "legende-repere"); s.setAttribute("aria-hidden", "true");
        const c = document.createElementNS(ns, "circle");
        c.setAttribute("class", "jeu-repere"); c.dataset.famille = famille;
        c.setAttribute("cx", "6"); c.setAttribute("cy", "6"); c.setAttribute("r", "4");
        s.append(c);
        li.append(s, document.createTextNode(T["repere_" + famille] || ""));
        liste.append(li);
      }
      return boite;
    }
  }
})();
