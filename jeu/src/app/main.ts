// Page du jeu (US-H3.2 à H3.8) : quatre vues tirées des <template> de index.html.
// Toute la logique (tirage, codage, notation, progression, examen) vient de ../logique, testée
// avec node --test ; ce fichier ne fait que l'affichage et les événements.
import catalogueBrut from "../../donnees/catalogue.json";
import seriesBrutes from "../../donnees/series.json";
import reglesBrutes from "../../donnees/regles_jeu.json";
import fichesBrutes from "../../donnees/fiches.json";
import {
  CODES_CAS, FAMILLES_INDICE, GRANDEURS, NIVEAUX, ORGANES,
  type Catalogue, type CodeCas, type FamilleIndice, type Grandeur, type Niveau, type ReglesJeu,
} from "../logique/modele.ts";
import { decoderSeries } from "../logique/series.ts";
import { coderSymptomes } from "../logique/symptomes.ts";
import { tirerManche, type MancheTiree } from "../logique/manche.ts";
import { ACTION_AUCUNE, noterManche, ouvrirIndice, type EtatEnquete, type Indice, type Note } from "../logique/notation.ts";
import { charger, enregistrerResultat, progressionVide, niveauDebloque, sauvegarder, type Progression, type Stockage } from "../logique/progression.ts";
import { bilanExamen, exporterCsv, ordreExamen, type ManchePassee } from "../logique/examen.ts";
import { etatFigure, type EtatFigure } from "../logique/etat_figure.ts";
import { FLECHE, INFO_GRANDEUR, LIBELLE_TEINTE, LIBELLE_TENDANCE, formater, observation } from "./textes.ts";

// ------------------------------------------------------------------ données
const catalogue = catalogueBrut as unknown as Catalogue;
const regles = reglesBrutes as unknown as ReglesJeu;
const { series, reference_saine } = decoderSeries(seriesBrutes as never);
const fiches = (fichesBrutes as { fiches: Record<string, Fiche> }).fiches;
interface Fiche { physique: string; trancher: { confusable: string; critere: string }; idee_recue: { affirmation: string; correction: string } }

const libelleCas = (c: CodeCas): string =>
  c === "NORMAL" ? "Fonctionnement normal" : `${c} : ${catalogue.defauts.find((d) => d.code === c)?.libelle ?? c}`;
const LIBELLE_FAMILLE: Record<FamilleIndice, string> = { mesure: "Mesures", toucher: "Toucher", visuel: "Regarder", courbe: "Courbes" };
const COURBES: Grandeur[] = ["BP", "HP", "SH", "SC", "T_AMB", "I_CMP"];
const ORGANES_TERRAIN = ORGANES.filter((o) => o.code !== "MANIFOLD");

// ------------------------------------------------------------------ stockage local
const stockage: Stockage = {
  getItem: (cle) => { try { return localStorage.getItem(cle); } catch { return null; } },
  setItem: (cle, valeur) => { try { localStorage.setItem(cle, valeur); } catch { /* navigation privée : progression non gardée */ } },
};
const aujourdhui = (): string => new Date().toISOString().slice(0, 10);
let progression: Progression = charger(stockage, aujourdhui());

// ------------------------------------------------------------------ utilitaires DOM
const principal = document.getElementById("principal") as HTMLElement;
const $ = <T extends Element = HTMLElement>(racine: ParentNode, sel: string): T => racine.querySelector(sel) as T;
const cloner = (id: string): DocumentFragment => (document.getElementById(id) as HTMLTemplateElement).content.cloneNode(true) as DocumentFragment;
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, texte = ""): HTMLElementTagNameMap[K] => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (texte) e.textContent = texte;
  return e;
};
const animationsReduites = (): boolean => matchMedia("(prefers-reduced-motion: reduce)").matches;
let arreterVue: () => void = () => {};
function afficher(fragment: DocumentFragment): void {
  arreterVue();
  arreterVue = () => {};
  principal.replaceChildren(fragment);
  principal.focus({ preventScroll: true });
  scrollTo({ top: 0 });
  majProgres();
}
const etoilesTexte = (n: number, total = 3): string => "★".repeat(n) + "☆".repeat(total - n);
function etoilesHtml(cible: HTMLElement, n: number): void {
  cible.replaceChildren(el("span", {}, "★".repeat(n)), el("span", { class: "vide" }, "☆".repeat(3 - n)));
  cible.setAttribute("aria-label", `${n} étoile${n > 1 ? "s" : ""} sur 3`);
}
function majProgres(): void {
  const total = NIVEAUX.length * 3;
  const gagnees = NIVEAUX.reduce((s, n) => s + (progression.resultats[n.code]?.meilleures_etoiles ?? 0), 0);
  $(document, "[data-progres]").textContent = `${gagnees} / ${total} étoiles`;
}

// ------------------------------------------------------------------ figure
/** Remplace le tracé d'un chemin par sa portion [de, a] (fractions de la longueur du tracé complet). */
function couper(p: SVGPathElement, de: number, a: number): void {
  if (!p.dataset.complet) p.dataset.complet = p.getAttribute("d") ?? "";
  p.setAttribute("d", p.dataset.complet);
  const l = p.getTotalLength();
  if (!l || a <= de) { p.setAttribute("d", ""); return; }
  const pts: string[] = [];
  for (let d = de * l; d < a * l; d += 1.5) { const q = p.getPointAtLength(d); pts.push(`${q.x.toFixed(1)} ${q.y.toFixed(1)}`); }
  const q = p.getPointAtLength(a * l); pts.push(`${q.x.toFixed(1)} ${q.y.toFixed(1)}`);
  p.setAttribute("d", "M" + pts.join("L"));
}
interface Ventilo { el: Element; vue: number }
/** Insère la figure et applique l'état ; `revele` limite l'affichage aux organes déjà inspectés. */
function monterFigure(conteneur: HTMLElement, etat: EtatFigure, revele: { toucher: Set<string>; visuel: Set<string> } | null, surOrgane?: (code: string) => void): { maj: () => void; stop: () => void } {
  conteneur.replaceChildren(cloner("tpl-figure"));
  const svg = $<SVGSVGElement>(conteneur, "svg");
  svg.removeAttribute("role");
  svg.setAttribute("aria-hidden", "true");
  const voit = (code: string): boolean => !revele || revele.visuel.has(code);
  const touche = (code: string): boolean => !revele || revele.toucher.has(code);

  const maj = (): void => {
    svg.querySelectorAll<SVGGElement>("[data-organe]").forEach((g) => {
      const code = g.dataset.organe!;
      if (touche(code)) g.dataset.teinte = etat.teintes[code]; else delete g.dataset.teinte;
    });
    svg.querySelectorAll<SVGElement>("[data-organe-givre]").forEach((g) => {
      const code = g.dataset.organeGivre!;
      g.dataset.niveau = voit(code) ? etat.givre[code] ?? "aucun" : "aucun";
    });
    svg.querySelectorAll<SVGElement>("[data-organe-huile]").forEach((g) => {
      const code = g.dataset.organeHuile!;
      g.toggleAttribute("data-visible", voit(code) && etat.huile.includes(code));
    });
    if (voit("CDS") && etat.encrasse) svg.dataset.encrasse = etat.encrasse; else delete svg.dataset.encrasse;
    if (voit("ASP") && etat.sondes_debranchees.length) svg.dataset.sondeDebranchee = etat.sondes_debranchees[0]; else delete svg.dataset.sondeDebranchee;
    svg.toggleAttribute("data-front-visible", voit("EVA"));
    // front d'évaporation : un seul trait depuis l'entrée, longueur mesurée (pathLength ne suffit pas)
    // le tracé complet est gardé dans data-complet ; on le recoupe à la fraction voulue
    svg.querySelectorAll<SVGPathElement>(".jeu-front, .jeu-serpentin-givre").forEach((p) => {
      p.removeAttribute("pathLength");
      couper(p, 0, etat.front_evaporation);
    });
    // flux dans le serpentin : ébullition jusqu'au front, vapeur surchauffée ensuite ;
    // neutre tant que l'évaporateur n'a pas été regardé (sinon la figure donnerait la réponse)
    const ebullition = svg.querySelector<SVGPathElement>(".jeu-flux-serpentin");
    const surchauffe = svg.querySelector<SVGPathElement>(".jeu-flux-surchauffe");
    if (ebullition && surchauffe) {
      if (voit("EVA")) {
        ebullition.dataset.phase = "evaporation";
        couper(ebullition, 0, etat.front_evaporation);
        if (!surchauffe.dataset.complet) surchauffe.dataset.complet = ebullition.dataset.complet;
        couper(surchauffe, etat.front_evaporation, 1);
      } else {
        ebullition.dataset.phase = "masque";
        couper(ebullition, 0, 1);
        surchauffe.setAttribute("d", "");
      }
    }
    svg.dataset.alimentation = voit("CMP") ? etat.alimentation : "normale";
    const porte = $<SVGGElement>(svg, "[data-porte]");
    if (porte) porte.style.transform = voit("PORTE") && etat.porte_ouverte ? "translate(10px, 6px)" : "";
  };
  maj();

  // hélices : rotation par défilement des vues précalculées, arrêtées si le ventilateur est HS
  const ventilos: Ventilo[] = [...svg.querySelectorAll("[data-ventilateur]")].map((e) => ({ el: e, vue: 0 }));
  let rafId = 0, dernier = 0, visible = true;
  const obs = new IntersectionObserver(([e]) => { visible = e.isIntersecting; });
  obs.observe(svg);
  const tourner = (t: number): void => {
    rafId = requestAnimationFrame(tourner);
    if (!visible || animationsReduites() || t - dernier < 45) return;
    dernier = t;
    for (const v of ventilos) {
      const code = (v.el as SVGGElement).dataset.ventilateur as "VCD" | "VEV";
      if (voit(code) && etat.ventilateurs[code] === "arret") continue;
      const vues = v.el.children;
      vues[v.vue].setAttribute("hidden", "");
      v.vue = (v.vue + 1) % vues.length;
      vues[v.vue].removeAttribute("hidden");
    }
  };
  rafId = requestAnimationFrame(tourner);

  // organes cliquables (US-H3.4 CA3) : les groupes d'un même organe partagent le survol
  if (surOrgane) {
    // au doigt : si le toucher tombe à côté d'une pièce fine (capillaire, filtre), on cherche
    // l'organe le plus proche dans un rayon de 14 px autour du point touché
    const organeA = (x: number, y: number): string | undefined =>
      document.elementsFromPoint(x, y).map((e) => e.closest<SVGGElement>("[data-organe]")?.dataset.organe).find(Boolean);
    svg.addEventListener("click", (ev) => {
      let code = (ev.target as Element).closest<SVGGElement>("[data-organe]")?.dataset.organe;
      for (let k = 0; !code && k < 16; k++) {
        const a = (k % 8) * (Math.PI / 4), r = k < 8 ? 7 : 14;
        code = organeA(ev.clientX + r * Math.cos(a), ev.clientY + r * Math.sin(a));
      }
      if (code) surOrgane(code);
    });
    svg.addEventListener("pointerover", (ev) => {
      const code = (ev.target as Element).closest<SVGGElement>("[data-organe]")?.dataset.organe;
      svg.querySelectorAll<SVGGElement>("[data-organe]").forEach((g) => g.toggleAttribute("data-survol", g.dataset.organe === code));
      const legende = conteneur.parentElement?.querySelector("[data-legende]");
      if (legende && code) legende.textContent = ORGANES.find((o) => o.code === code)?.libelle ?? "";
    });
  }
  // Après insertion dans la page : cibles clavier (une par organe, sur l'enveloppe de ses pièces)
  // et bouton de zoom sur l'évaporateur. getBBox exige une figure affichée, d'où le rAF.
  let vueComplete = svg.getAttribute("viewBox")!;
  let zoomId = 0;
  const preparer = (): void => {
    maj(); // longueurs des tracés mesurables seulement une fois la figure affichée
    // recadrage sur le dessin : la figure gagne ~25 % de taille, surtout utile sur téléphone
    const tout = svg.getBBox();
    if (tout.width && tout.height) {
      vueComplete = [tout.x - 6, tout.y - 6, tout.width + 12, tout.height + 12].map((v) => v.toFixed(1)).join(" ");
      svg.setAttribute("viewBox", vueComplete);
    }
    const ns = "http://www.w3.org/2000/svg";
    const enveloppe = (code: string): DOMRect | null => {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      svg.querySelectorAll<SVGGElement>(`[data-organe="${code}"]`).forEach((g) => {
        const b = g.getBBox();
        if (!b.width && !b.height) return;
        x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height);
      });
      return Number.isFinite(x0) ? new DOMRect(x0, y0, x1 - x0, y1 - y0) : null;
    };
    if (surOrgane) {
      svg.removeAttribute("aria-hidden");
      svg.setAttribute("role", "group");
      svg.setAttribute("aria-label", "Organes de l'armoire : Tab pour passer de l'un à l'autre, Entrée pour l'inspecter");
      const calque = document.createElementNS(ns, "g");
      calque.setAttribute("class", "jeu-cibles");
      for (const o of ORGANES_TERRAIN) {
        const b = enveloppe(o.code);
        if (!b) continue;
        const r = document.createElementNS(ns, "rect");
        r.setAttribute("x", String(b.x - 3)); r.setAttribute("y", String(b.y - 3));
        r.setAttribute("width", String(b.width + 6)); r.setAttribute("height", String(b.height + 6));
        r.setAttribute("rx", "6");
        r.setAttribute("tabindex", "0");
        r.setAttribute("role", "button");
        r.setAttribute("aria-label", o.libelle);
        r.dataset.cible = o.code;
        r.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); surOrgane(o.code); }
        });
        r.addEventListener("focus", () => {
          const legende = conteneur.parentElement?.querySelector("[data-legende]");
          if (legende) legende.textContent = `${o.libelle} : Entrée pour l'inspecter`;
        });
        calque.append(r);
      }
      svg.append(calque);
    }
    const eva = enveloppe("EVA");
    const legende = conteneur.parentElement?.querySelector(".scene-legende");
    if (eva && legende) {
      const bouton = el("button", { class: "bouton bouton-zoom", type: "button", "aria-pressed": "false" }, "Zoom évaporateur");
      const [fx, fy, fw, fh] = vueComplete.split(" ").map(Number);
      const cible = [eva.x - 40, eva.y - 30, eva.width + 80, (eva.width + 80) * (fh / fw)];
      bouton.addEventListener("click", () => {
        const zoome = bouton.getAttribute("aria-pressed") !== "true";
        bouton.setAttribute("aria-pressed", String(zoome));
        bouton.textContent = zoome ? "Vue d'ensemble" : "Zoom évaporateur";
        const de = svg.getAttribute("viewBox")!.split(" ").map(Number);
        const vers = zoome ? cible : [fx, fy, fw, fh];
        cancelAnimationFrame(zoomId);
        const t0 = performance.now(), duree = animationsReduites() ? 0 : 450;
        const pas = (t: number): void => {
          const k = duree ? Math.min(1, (t - t0) / duree) : 1;
          const e = 1 - Math.pow(1 - k, 3);
          svg.setAttribute("viewBox", de.map((v, i) => (v + (vers[i] - v) * e).toFixed(1)).join(" "));
          if (k < 1) zoomId = requestAnimationFrame(pas);
        };
        zoomId = requestAnimationFrame(pas);
      });
      legende.after(bouton);
    }
    if (legende) legende.parentElement!.append(legendeFlux());
  };
  const idPrep = requestAnimationFrame(preparer);
  return { maj, stop: () => { cancelAnimationFrame(rafId); cancelAnimationFrame(idPrep); cancelAnimationFrame(zoomId); obs.disconnect(); } };
}

// ------------------------------------------------------------------ vue 1 : carte
const GROUPES: { titre: string; aide: string; type: Niveau["type"][] }[] = [
  { titre: "Les bases", aide: "Un cycle sain : lire Tsat, la surchauffe et le sous-refroidissement.", type: ["bases"] },
  { titre: "Un défaut par niveau", aide: "Dix pannes, une à la fois. Gagnez 2 étoiles pour ouvrir la suivante.", type: ["defaut"] },
  { titre: "Les paires qui se ressemblent", aide: "Deux pannes aux symptômes voisins : trouvez l'indice qui tranche.", type: ["paire"] },
  { titre: "L'examen", aide: `${regles.nb_manches_examen} manches tirées au hasard, NORMAL compris. Chronométré.`, type: ["examen"] },
];

function vueCarte(): void {
  const f = cloner("tpl-carte");
  const groupes = $(f, "[data-groupes]");
  for (const g of GROUPES) {
    const bloc = cloner("tpl-groupe");
    $(bloc, "[data-titre]").textContent = g.titre;
    $(bloc, "[data-aide]").textContent = g.aide;
    const liste = $(bloc, "[data-tuiles]");
    for (const n of NIVEAUX.filter((x) => g.type.includes(x.type))) {
      const t = cloner("tpl-tuile");
      const b = $<HTMLButtonElement>(t, "[data-niveau]");
      const ouvert = niveauDebloque(progression, n.code, regles.etoiles_deblocage);
      const res = progression.resultats[n.code];
      b.dataset.niveau = n.code;
      $(t, "[data-code]").textContent = n.code;
      $(t, "[data-titre]").textContent = n.type === "defaut" ? libelleCas(n.cas_possibles[0]) : n.titre;
      const etat = $(t, "[data-etat]");
      if (!ouvert) {
        b.disabled = true;
        etat.textContent = `Verrouillé, ${regles.etoiles_deblocage} ★ en ${n.prerequis}`;
      } else if (res) {
        b.toggleAttribute("data-reussi", res.meilleures_etoiles >= regles.etoiles_deblocage);
        const e = el("span", { class: "etoiles-mini", "aria-label": `${res.meilleures_etoiles} étoiles sur 3` });
        e.append(el("span", {}, "★".repeat(res.meilleures_etoiles)), el("span", { class: "vide" }, "☆".repeat(3 - res.meilleures_etoiles)));
        etat.replaceChildren(e);
      } else etat.textContent = "À jouer";
      b.addEventListener("click", () => (n.type === "examen" ? demarrerExamen() : vueEnquete(n, nouvelleGraine())));
      liste.append(t);
    }
    groupes.append(bloc);
  }
  // premier niveau ouvert et pas encore réussi : bouton « Continuer »
  const suivant = NIVEAUX.find((n) => niveauDebloque(progression, n.code, regles.etoiles_deblocage)
    && (progression.resultats[n.code]?.meilleures_etoiles ?? 0) < regles.etoiles_deblocage) ?? NIVEAUX[NIVEAUX.length - 1];
  const bSuivant = $<HTMLButtonElement>(f, "[data-suivant]");
  bSuivant.textContent = `${progression.resultats.N0 ? "Continuer" : "Commencer"} : ${suivant.code}`;
  bSuivant.addEventListener("click", () => (suivant.type === "examen" ? demarrerExamen() : vueEnquete(suivant, nouvelleGraine())));
  const figCarte = monterFigure($(f, "[data-figure]"), etatFigure("NORMAL"), null);
  const tuileSuivante = $(f, `[data-niveau="${suivant.code}"]`);
  if (tuileSuivante) {
    tuileSuivante.parentElement!.classList.add("tuile-suivante");
    tuileSuivante.parentElement!.prepend(el("span", { class: "bulle", "aria-hidden": "true" }, progression.resultats.N0 ? "Continuer ici" : "Commencer ici"));
    tuileSuivante.setAttribute("aria-description", "niveau conseillé");
  }
  const reset = el("button", { class: "bouton", type: "button" }, "Recommencer la progression");
  reset.addEventListener("click", () => {
    if (!confirm("Effacer toutes les étoiles gagnées sur cet appareil ?")) return;
    progression = progressionVide(aujourdhui());
    sauvegarder(stockage, progression);
    vueCarte();
  });
  const pied = el("div", { class: "resultat-actions" });
  pied.append(reset);
  groupes.append(pied);
  afficher(f);
  const stopParallaxe = parallaxe();
  arreterVue = () => { figCarte.stop(); stopParallaxe(); };
}

/** Décor de la carte : chaque plan défile à sa vitesse (data-vitesse) ; rien si animations réduites. */
function parallaxe(): () => void {
  const plans = [...principal.querySelectorAll<SVGSVGElement>(".decor-plan")];
  let id = 0;
  const poser = (): void => {
    id = 0;
    const y = animationsReduites() ? 0 : scrollY;
    // le cadre du décor dépasse sous l'écran de 0,47/1,47 de sa hauteur : on ne remonte pas au-delà
    const marge = (plans[0]?.getBoundingClientRect().height ?? 0) * (0.47 / 1.47);
    for (const p of plans) p.style.transform = `translate3d(0, ${(-Math.min(y * Number(p.dataset.vitesse), marge)).toFixed(1)}px, 0)`;
  };
  const surDefilement = (): void => { if (!id) id = requestAnimationFrame(poser); };
  addEventListener("scroll", surDefilement, { passive: true });
  poser();
  return () => { removeEventListener("scroll", surDefilement); cancelAnimationFrame(id); };
}

/** Légende de la figure : formes du flux par état du fluide, teintes au toucher. */
function legendeFlux(): HTMLDetailsElement {
  const ns = "http://www.w3.org/2000/svg";
  const boite = el("details", { class: "legende-boite" });
  boite.open = matchMedia("(min-width: 960px)").matches;
  boite.append(el("summary", {}, "Légende : flux et toucher"));
  const liste = el("ul", { class: "legende-figure", "aria-label": "Légende de la figure" });
  boite.append(liste);
  const PHASES: [string, string][] = [
    ["vapeur-chaude", "Vapeur chaude (refoulement)"], ["liquide", "Liquide (condenseur, filtre)"],
    ["detente", "Détente (capillaire)"], ["evaporation", "Ébullition (évaporateur)"], ["vapeur-froide", "Vapeur froide (aspiration)"],
  ];
  for (const [phase, texte] of PHASES) {
    const li = el("li");
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 36 8"); svg.setAttribute("class", "legende-trait"); svg.setAttribute("aria-hidden", "true");
    const p = document.createElementNS(ns, "path");
    p.setAttribute("class", "jeu-flux"); p.setAttribute("data-phase", phase); p.setAttribute("d", "M2 4H34");
    svg.append(p);
    li.append(svg, document.createTextNode(texte));
    liste.append(li);
  }
  const TOUCHER = { chaud: "chaud", tiede: "tiède", froid: "froid", glace: "glacé, givré" } as const;
  for (const t of ["chaud", "tiede", "froid", "glace"] as const) {
    const li = el("li");
    li.append(el("span", { class: "pastille", "data-teinte": t, "aria-hidden": "true" }), document.createTextNode(`Au toucher : ${TOUCHER[t]}`));
    liste.append(li);
  }
  return boite;
}

const nouvelleGraine = (): number => (Math.random() * 0xffffffff) >>> 0;

// ------------------------------------------------------------------ vue 2 : enquête
interface Examen { ordre: CodeCas[]; i: number; passees: ManchePassee[]; graine: number; debut: number }

function vueEnquete(niveau: Niveau, graine: number, examen?: Examen): void {
  const manche: MancheTiree = examen
    ? tirerManche({ ...niveau, cas_possibles: [examen.ordre[examen.i]] }, series, regles, graine)
    : tirerManche(niveau, series, regles, graine);
  const tendances = coderSymptomes(manche.grandeurs, reference_saine, catalogue.moteur);
  const etatFig = etatFigure(manche.scenario_code);
  let enquete: EtatEnquete = { diagnostic_attendu: manche.diagnostic_attendu, invalides: manche.invalides, indices: [], points: regles.budget_points };
  const revele = { toucher: new Set<string>(), visuel: new Set<string>() };
  const debut = performance.now();
  let onglet: FamilleIndice = "mesure";

  const f = cloner("tpl-enquete");
  $(f, "[data-titre]").textContent = examen
    ? `Examen : manche ${examen.i + 1} sur ${examen.ordre.length}`
    : `${niveau.code} · ${niveau.type === "defaut" ? libelleCas(niveau.cas_possibles[0]) : niveau.titre}`;
  const jauge = $(f, "[data-jauge]");
  jauge.setAttribute("aria-valuemax", String(regles.budget_points));
  const figure = monterFigure($(f, "[data-figure]"), etatFig, revele, (code) => {
    const fam: FamilleIndice = onglet === "visuel" ? "visuel" : "toucher";
    ouvrir({ famille: fam, cible: code });
  });
  const graineTxt = el("span", { class: "chrono" }, `graine ${graine}`);
  $(f, ".enquete-barre").append(graineTxt);

  const onglets = $(f, "[data-onglets]");
  const contenu = $(f, "[data-contenu]");
  const journal = $(f, "[data-journal]");
  const journalVide = $(f, "[data-journal-vide]");

  function majJauge(): void {
    $(jauge, "[data-points]").textContent = `${enquete.points} / ${regles.budget_points} points`;
    ($(jauge, "[data-remplie]") as HTMLElement).style.transform = `scaleX(${enquete.points / regles.budget_points})`;
    jauge.setAttribute("aria-valuenow", String(enquete.points));
  }
  const ouvert = (i: Indice): boolean => enquete.indices.some((x) => x.famille === i.famille && x.cible === i.cible);

  function ouvrir(i: Indice): void {
    const deja = ouvert(i);
    const r = ouvrirIndice(enquete, i, regles);
    if (!r.ok) { annoncer("Plus assez de points pour cet indice."); return; }
    enquete = r.etat;
    if (i.famille === "toucher") revele.toucher.add(i.cible);
    if (i.famille === "visuel") revele.visuel.add(i.cible);
    figure.maj();
    if (!deja) ajouterJournal(i);
    // sur téléphone le relevé est sous la figure : on répète l'essentiel juste sous le dessin
    annoncer((deja ? "Déjà relevé. " : `−${regles.cout_par_famille[i.famille]} pts. `) + resume(i));
    majJauge();
    dessinerOnglet();
  }
  /** Phrase courte qui résume un indice ouvert (légende sous la figure). */
  function resume(i: Indice): string {
    if (i.famille === "mesure") {
      const g = i.cible as Grandeur, t = tendances[g];
      return `${INFO_GRANDEUR[g].libelle} : ${formater(manche.grandeurs[g], INFO_GRANDEUR[g].decimales)} ${manche.grandeurs[g] === null ? "" : INFO_GRANDEUR[g].unite} (${LIBELLE_TENDANCE[t]})`;
    }
    if (i.famille === "courbe") return `Courbe de ${INFO_GRANDEUR[i.cible as Grandeur].libelle} ajoutée au relevé.`;
    const o = ORGANES.find((x) => x.code === i.cible)!;
    return i.famille === "toucher"
      ? `Toucher ${o.libelle.toLowerCase()} : ${LIBELLE_TEINTE[etatFig.teintes[o.code]]}`
      : `Regarder ${o.libelle.toLowerCase()} : ${observation(o.code, etatFig)}`;
  }
  function annoncer(msg: string): void { $(principal, "[data-legende]").textContent = msg; }

  function ajouterJournal(i: Indice): void {
    journalVide.hidden = true;
    const li = el("li");
    if (i.famille === "mesure") {
      const g = i.cible as Grandeur, info = INFO_GRANDEUR[g], t = tendances[g];
      const quoi = el("span", { class: "journal-quoi" }, info.libelle);
      const val = el("span", { class: "journal-valeur" }, `${formater(manche.grandeurs[g] === null ? null : g === "I_CMP" ? (manche.voies.I_CMP ?? null) : manche.grandeurs[g], info.decimales)} ${manche.grandeurs[g] === null ? "" : info.unite}`);
      const tend = el("span", { class: "tendance", "data-t": t, title: LIBELLE_TENDANCE[t] }, `${FLECHE[t]} ${t === "X" ? "invalide" : t === "N" ? "normal" : t === "H" ? "haut" : "bas"}`);
      quoi.append(tend);
      li.append(quoi, val);
      if (info.voie && g !== "I_CMP") {
        const v = manche.voies[info.voie.code];
        li.append(el("span", { class: "journal-note" }, `${info.voie.libelle} au manifold : ${formater(v ?? null, 2)}${v === null ? "" : " " + info.voie.unite} (${info.voie.code})`));
      }
    } else if (i.famille === "courbe") {
      const g = i.cible as Grandeur;
      li.append(el("span", { class: "journal-quoi" }, `Courbe : ${INFO_GRANDEUR[g].libelle}`), el("span", { class: "journal-valeur" }, "10 min"));
      li.append(courbe(g));
    } else {
      const o = ORGANES.find((x) => x.code === i.cible)!;
      const quoi = el("span", { class: "journal-quoi" }, `${i.famille === "toucher" ? "Toucher" : "Regarder"} : ${o.libelle}`);
      li.append(quoi);
      if (i.famille === "toucher") {
        const teinte = etatFig.teintes[o.code];
        const p = el("span", { class: "journal-note" });
        p.append(el("span", { class: "pastille", "data-teinte": teinte, "aria-hidden": "true" }), document.createTextNode(LIBELLE_TEINTE[teinte]));
        li.append(p);
      } else li.append(el("span", { class: "journal-note" }, observation(o.code, etatFig)));
    }
    li.classList.add("nouveau");
    journal.prepend(li);
  }

  /** Petite courbe des 10 dernières minutes de la série, bande normale = ±max(kσ, plancher). */
  function courbe(g: Grandeur): SVGSVGElement {
    const s = series.find((x) => x.id === manche.serie_id)!;
    const iFin = s.echantillons.findIndex((e) => e.t === manche.instant_t);
    const pts = s.echantillons.slice(Math.max(0, iFin - 59), iFin + 1);
    const vals = pts.map((e) => e.g[g]);
    const ref = reference_saine[g];
    const bande = Math.max(catalogue.moteur.k_sigma * ref.ecart_type, catalogue.moteur.planchers[g]);
    const finies = vals.filter((v): v is number => v !== null);
    const lo = Math.min(ref.moyenne - bande, ...finies), hi = Math.max(ref.moyenne + bande, ...finies);
    const W = 300, H = 56, y = (v: number) => H - 4 - ((v - lo) / (hi - lo || 1)) * (H - 8);
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("class", "courbe");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", finies.length ? `Évolution de ${INFO_GRANDEUR[g].libelle}, bande colorée = plage normale` : "Aucune valeur : voie invalide");
    const r = document.createElementNS(ns, "rect");
    r.setAttribute("class", "bande"); r.setAttribute("x", "0"); r.setAttribute("width", String(W));
    r.setAttribute("y", String(y(ref.moyenne + bande))); r.setAttribute("height", String(y(ref.moyenne - bande) - y(ref.moyenne + bande)));
    const p = document.createElementNS(ns, "path");
    p.setAttribute("class", "trace");
    let d = "", stylo = "M";
    vals.forEach((v, i) => {
      if (v === null) { stylo = "M"; return; }
      d += `${stylo}${((i / Math.max(1, vals.length - 1)) * W).toFixed(1)} ${y(v).toFixed(1)}`; stylo = "L";
    });
    p.setAttribute("d", d);
    svg.append(r, p);
    const dernier = vals[vals.length - 1];
    if (dernier !== null && dernier !== undefined) {
      const c = document.createElementNS(ns, "circle");
      c.setAttribute("class", "instant"); c.setAttribute("cx", String(W - 3)); c.setAttribute("cy", y(dernier).toFixed(1)); c.setAttribute("r", "3");
      svg.append(c);
    }
    return svg;
  }

  function dessinerOnglets(): void {
    onglets.replaceChildren();
    for (const fam of FAMILLES_INDICE) {
      const b = el("button", { class: "onglet", type: "button", role: "tab", "aria-selected": String(fam === onglet), id: `onglet-${fam}` });
      b.append(document.createTextNode(LIBELLE_FAMILLE[fam]), el("span", { class: "onglet-cout" }, `${regles.cout_par_famille[fam]} pts`));
      b.addEventListener("click", () => { onglet = fam; dessinerOnglets(); dessinerOnglet(); });
      onglets.append(b);
    }
    contenu.setAttribute("aria-labelledby", `onglet-${onglet}`);
  }
  function dessinerOnglet(): void {
    contenu.replaceChildren();
    const cibles: { cible: string; libelle: string }[] =
      onglet === "mesure" ? GRANDEURS.map((g) => ({ cible: g, libelle: INFO_GRANDEUR[g].libelle }))
      : onglet === "courbe" ? COURBES.map((g) => ({ cible: g, libelle: INFO_GRANDEUR[g].libelle }))
      : ORGANES_TERRAIN.map((o) => ({ cible: o.code, libelle: o.libelle }));
    for (const c of cibles) {
      const i: Indice = { famille: onglet, cible: c.cible };
      const deja = ouvert(i);
      const b = el("button", { class: "choix", type: "button" });
      b.append(el("span", {}, c.libelle), el("span", { class: "choix-cout" }, deja ? "vu" : `−${regles.cout_par_famille[onglet]}`));
      if (deja) b.setAttribute("data-ouvert", "");
      else if (regles.cout_par_famille[onglet] > enquete.points) b.disabled = true;
      b.addEventListener("click", () => ouvrir(i));
      contenu.append(b);
    }
  }

  // formulaire de conclusion : défaut puis action (US-H3.3 CA3)
  const selDefaut = $<HTMLSelectElement>(f, "[data-defaut]");
  const selAction = $<HTMLSelectElement>(f, "[data-choix-action]");
  selDefaut.append(el("option", { value: "" }, "Choisir…"));
  for (const c of CODES_CAS) selDefaut.append(el("option", { value: c }, libelleCas(c)));
  selAction.append(el("option", { value: "" }, "Choisir…"), el("option", { value: ACTION_AUCUNE }, ACTION_AUCUNE));
  for (const d of catalogue.defauts) {
    const o = el("option", { value: d.actions_depannage[0] }, `${d.actions_depannage.slice(0, 3).join(", ")}…`);
    selAction.append(o);
  }
  $<HTMLFormElement>(f, "[data-conclusion]").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const duree_s = Math.round((performance.now() - debut) / 1000);
    const note = noterManche(enquete, { defaut: selDefaut.value as CodeCas, action: selAction.value, duree_s }, regles, catalogue);
    if (examen) {
      examen.passees.push({ cas_reel: manche.diagnostic_attendu, cas_choisi: selDefaut.value as CodeCas, action_ok: note.action_ok, etoiles: note.etoiles, duree_s });
      examen.i += 1;
      if (examen.i < examen.ordre.length) vueEnquete(niveau, examen.graine + examen.i, examen);
      else terminerExamen(niveau, examen);
      return;
    }
    progression = enregistrerResultat(progression, niveau.code, note.etoiles, aujourdhui());
    sauvegarder(stockage, progression);
    vueResultat(niveau, manche, note, selDefaut.value as CodeCas);
  });

  majJauge();
  dessinerOnglets();
  dessinerOnglet();
  const chrono = $(f, "[data-chrono]");
  const tic = setInterval(() => {
    const s = Math.round((performance.now() - (examen ? examen.debut : debut)) / 1000);
    chrono.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }, 1000);
  chrono.textContent = "0:00";
  afficher(f);
  arreterVue = () => { clearInterval(tic); figure.stop(); };
}

// ------------------------------------------------------------------ vue 3 : résultat + fiche
function vueResultat(niveau: Niveau, manche: MancheTiree, note: Note, choisi: CodeCas): void {
  const f = cloner("tpl-resultat");
  const cas = manche.diagnostic_attendu;
  etoilesHtml($(f, "[data-etoiles]"), note.etoiles);
  $(f, "[data-titre]").textContent = note.defaut_ok ? `Bien vu : ${libelleCas(cas)}` : `C'était ${libelleCas(cas)}`;
  const raisons: string[] = [];
  if (!note.defaut_ok) raisons.push(`Vous avez répondu ${libelleCas(choisi)}.`);
  else {
    raisons.push(note.action_ok ? "Bonne action de dépannage." : "Le défaut est juste mais l'action ne règle pas la panne.");
    if (!note.voie_invalide_vue) raisons.push("Une voie était invalide et vous ne l'avez pas vérifiée : toujours repérer la sonde muette d'abord.");
    raisons.push(`Il vous reste ${note.pourcentage} % des points.`);
  }
  $(f, "[data-detail]").textContent = raisons.join(" ");
  const actions = $(f, "[data-actions]");
  const rejouer = el("button", { class: "bouton bouton-principal", type: "button" }, "Nouvelle manche");
  rejouer.addEventListener("click", () => vueEnquete(niveau, nouvelleGraine()));
  const carte = el("button", { class: "bouton", type: "button" }, "Retour à la carte");
  carte.addEventListener("click", vueCarte);
  actions.append(rejouer, carte);
  const fig = monterFigure($(f, "[data-figure]"), etatFigure(manche.scenario_code), null);
  remplirFiche(f, cas);
  afficher(f);
  arreterVue = fig.stop;
}

function remplirFiche(f: ParentNode, cas: CodeCas): void {
  const fiche = fiches[cas];
  $(f, "[data-fiche-titre]").textContent = `Fiche : ${libelleCas(cas)}`;
  $(f, "[data-physique]").textContent = fiche.physique;
  $(f, "[data-trancher]").textContent = `Face à ${libelleCas(fiche.trancher.confusable as CodeCas)} : ${fiche.trancher.critere}`;
  $(f, "[data-idee]").textContent = `« ${fiche.idee_recue.affirmation} »`;
  $(f, "[data-correction]").textContent = fiche.idee_recue.correction;
  // symptômes lus dans la matrice du firmware (catalogue.json), jamais recopiés
  const defaut = catalogue.defauts.find((d) => d.code === cas);
  const conf = catalogue.defauts.find((d) => d.code === fiche.trancher.confusable);
  const tableau = el("table", { class: "symptomes" });
  const tete = el("tr");
  tete.append(el("th", { scope: "col" }, "Grandeur"), el("th", { scope: "col" }, cas), el("th", { scope: "col" }, fiche.trancher.confusable));
  const thead = el("thead"); thead.append(tete);
  const tbody = el("tbody");
  for (const g of GRANDEURS) {
    const a = defaut ? defaut.symptomes[g] : "N", b = conf ? conf.symptomes[g] : "N";
    const tr = el("tr", { "data-accord": a === b ? "oui" : "non" });
    tr.append(el("td", {}, INFO_GRANDEUR[g].libelle), el("td", {}, symbole(a)), el("td", {}, symbole(b) + (a === b ? "" : " ≠")));
    tbody.append(tr);
  }
  tableau.append(thead, tbody);
  $(f, "[data-symptomes]").replaceChildren(tableau);
  const ol = $(f, "[data-actions-fiche]");
  for (const a of cas === "NORMAL" ? [ACTION_AUCUNE] : defaut?.actions_depannage ?? []) ol.append(el("li", {}, a));
}
const symbole = (t: string): string => (t === "X" ? "· indiff." : `${FLECHE[t]} ${t === "H" ? "haut" : t === "B" ? "bas" : "norm."}`);

// ------------------------------------------------------------------ vue 4 : examen
function demarrerExamen(): void {
  const niveau = NIVEAUX.find((n) => n.type === "examen")!;
  const graine = nouvelleGraine();
  vueEnquete(niveau, graine, { ordre: ordreExamen(graine, regles.nb_manches_examen), i: 0, passees: [], graine, debut: performance.now() });
}

function terminerExamen(niveau: Niveau, examen: Examen): void {
  const bilan = bilanExamen(examen.passees);
  const etoiles = (bilan.score_pct >= regles.bareme_etoiles.seuil_3 ? 3 : bilan.score_pct >= regles.bareme_etoiles.seuil_2 ? 2 : bilan.bonnes > 0 ? 1 : 0) as 0 | 1 | 2 | 3;
  progression = enregistrerResultat(progression, niveau.code, etoiles, aujourdhui());
  sauvegarder(stockage, progression);
  const f = cloner("tpl-bilan");
  $(f, "[data-bonnes]").textContent = `${bilan.bonnes} / ${bilan.total}`;
  $(f, "[data-score]").textContent = `${bilan.score_pct} %`;
  $(f, "[data-duree]").textContent = `${Math.floor(bilan.duree_s / 60)} min ${String(bilan.duree_s % 60).padStart(2, "0")}`;
  const t = $(f, "[data-confusion]");
  const cap = el("caption", { class: "bilan-aide" }, `Examen noté ${etoiles} étoile${etoiles > 1 ? "s" : ""} sur 3 (${etoilesTexte(etoiles)})`);
  const tete = el("tr");
  tete.append(el("th", { scope: "col" }, "Réel \\ Réponse"));
  for (const c of CODES_CAS) tete.append(el("th", { scope: "col" }, c));
  t.append(cap, tete);
  for (const r of CODES_CAS) {
    const tr = el("tr");
    tr.append(el("th", { scope: "row" }, r));
    for (const c of CODES_CAS) {
      const n = bilan.confusion[r][c];
      const td = el("td", {}, n ? String(n) : "·");
      if (n && r === c) td.setAttribute("data-diag", "");
      if (n && r !== c) td.setAttribute("data-erreur", "");
      tr.append(td);
    }
    t.append(tr);
  }
  $(f, "[data-action=export]").addEventListener("click", () => {
    const csv = exporterCsv(examen.passees, aujourdhui(), progression.profil.pseudo || "anonyme");
    const a = el("a", { href: URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" })), download: `examen_${aujourdhui()}.csv` });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  $(f, "[data-action=carte]").addEventListener("click", vueCarte);
  afficher(f);
}

// ------------------------------------------------------------------ démarrage
const aide = document.getElementById("aide") as HTMLDialogElement;
const CLE_AIDE = "cf-ddf-jeu/aide-vue";
document.querySelector("[data-ouvrir-aide]")?.addEventListener("click", () => aide.showModal());
aide.addEventListener("close", () => stockage.setItem(CLE_AIDE, "1"));
document.querySelector(".marque")?.addEventListener("click", vueCarte);
// thème du kit : suit le réglage du téléphone
const theme = matchMedia("(prefers-color-scheme: light)");
const appliquerTheme = (): void => { document.body.dataset.theme = theme.matches ? "light" : "dark"; };
theme.addEventListener("change", appliquerTheme);
appliquerTheme();
vueCarte();
if (!stockage.getItem(CLE_AIDE)) aide.showModal();
