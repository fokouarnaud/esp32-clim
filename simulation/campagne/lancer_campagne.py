"""Compile et lance la campagne de simulation CF-DDF, puis produit résultats, figures et tableaux.

Usage : python simulation/campagne/lancer_campagne.py [nb_graines=20]

1. Compile campagne.cpp avec le cœur ddf_core du firmware (g++ de PlatformIO, mêmes options
   strictes que l'env native : -std=gnu++14 -Wall -Wextra -Werror).
2. Lance les 11 scénarios (NORMAL + F1..F10) x nb_graines, 7 jours sains x nb_graines,
   la sensibilité à la rampe d'apparition, et exporte les séries temporelles (journal CSV PRD-4).
3. Écrit :
   - simulation/resultats/*.csv            (résultats bruts, versionnés)
   - rapport/img/sim_*.png                 (figures du chapitre 5)
   - rapport/figures/resultats_simulation.tex (tableaux + macros LaTeX ; aucun chiffre recopié)
"""
from __future__ import annotations

import csv
import os
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
CAMPAGNE = RACINE / "simulation" / "campagne"
BUILD = CAMPAGNE / "_build"
RES = RACINE / "simulation" / "resultats"
IMG = RACINE / "rapport" / "img"
TEX = RACINE / "rapport" / "figures" / "resultats_simulation.tex"
CORE = RACINE / "firmware" / "lib" / "ddf_core" / "src"
GXX = Path.home() / ".platformio" / "packages" / "toolchain-gccmingw32" / "bin" / "g++.exe"

CLASSES = ["AUCUN"] + [f"F{i}" for i in range(1, 11)]
SCENARIOS = ["NORMAL"] + [f"F{i}" for i in range(1, 11)]
LIBELLES = {
    "NORMAL": "Fonctionnement sain", "F1": "Manque de fluide", "F2": "Surcharge",
    "F3": "Mauvaise condensation", "F4": "Évaporateur givré", "F5": "Ventilateur évap. arrêté",
    "F6": "Capillaire obstrué", "F7": "Compresseur inefficace", "F8": "Porte / isolation",
    "F9": "Sous-tension", "F10": "Défaut de capteur",
}
DELAI_MAX_S = 900
VERT, ORANGE, BLEU, ROUGE, GRIS = "#2E7D32", "#E65100", "#1565C0", "#C62828", "#5B6770"


# ------------------------------------------------------------------ 1-2. compilation et exécution
def compiler_et_lancer(nb_graines: int) -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    (RES / "series").mkdir(parents=True, exist_ok=True)
    gxx = str(GXX) if GXX.exists() else shutil.which("g++")
    if not gxx:
        sys.exit("g++ introuvable (installer l'env native de PlatformIO)")
    env = dict(os.environ, PATH=str(Path(gxx).parent) + os.pathsep + os.environ.get("PATH", ""))
    exe = BUILD / "campagne.exe"
    sources = sorted(str(p) for p in (CORE / "ddf").rglob("*.cpp"))
    cmd = [gxx, "-std=gnu++14", "-O2", "-Wall", "-Wextra", "-Werror", f"-I{CORE}",
           str(CAMPAGNE / "campagne.cpp"), *sources, "-o", str(exe)]
    subprocess.run(cmd, check=True, env=env)
    subprocess.run([str(exe), str(RES), str(nb_graines)], check=True, env=env)


def lire(nom: str) -> list[dict]:
    with open(RES / nom, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def flottant(v: str) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def serie(n: int) -> list[dict]:
    with open(RES / "series" / f"scenario_{n}.csv", encoding="utf-8") as f:
        lignes = [l for l in f if not l.startswith("#")]
    return list(csv.DictReader(lignes, delimiter=";"))


def fr(x: float, n: int = 0) -> str:
    return f"{x:.{n}f}".replace(".", "{,}")


# ------------------------------------------------------------------ 3. analyse
def analyser() -> dict:
    res = lire("resultats.csv")
    fa = lire("normal_7j.csv")
    rp = lire("resultats_rampe.csv")

    # Matrice de confusion : lignes = scénario joué, colonnes = classe confirmée
    conf = {s: {c: 0 for c in CLASSES} for s in SCENARIOS}
    for r in res:
        conf[r["scenario"]][r["classe_confirmee"]] += 1
    nb = len([r for r in res if r["scenario"] == "NORMAL"])

    defauts = [r for r in res if r["scenario"] != "NORMAL"]
    bons = [r for r in defauts if r["classe_confirmee"] == r["scenario"]]
    dans_delai = [r for r in bons if 0 <= int(r["delai_confirmation_s"]) <= DELAI_MAX_S]
    delais = {s: [int(r["delai_confirmation_s"]) for r in res
                  if r["scenario"] == s and r["classe_confirmee"] == s] for s in SCENARIOS[1:]}
    suspects = {s: [int(r["delai_suspect_s"]) for r in res
                    if r["scenario"] == s and int(r["delai_suspect_s"]) >= 0] for s in SCENARIOS[1:]}
    coupures = {s: sum(int(r["relais_coupe"]) for r in res if r["scenario"] == s) for s in SCENARIOS}
    causes = sorted({r["cause_surete"] for r in res if r["relais_coupe"] == "1"})

    fa_conf = sum(int(r["confirmations"]) for r in fa)
    fa_coup = sum(int(r["coupures"]) for r in fa)
    fa_jours = sum(int(r["duree_s"]) for r in fa) / 86400

    rampe = {}
    for r in rp:
        cle = (r["scenario"], int(r["rampe_s"]))
        rampe.setdefault(cle, []).append(
            int(r["delai_confirmation_s"]) if r["classe_confirmee"] == r["scenario"] else None)
    return dict(res=res, conf=conf, nb=nb, defauts=defauts, bons=bons, dans_delai=dans_delai,
                delais=delais, suspects=suspects, coupures=coupures, causes=causes,
                fa=fa, fa_conf=fa_conf, fa_coup=fa_coup, fa_jours=fa_jours, rampe=rampe)


# ------------------------------------------------------------------ 4. figures
def figure_confusion(a: dict) -> None:
    fig, ax = plt.subplots(figsize=(7.6, 6.2), dpi=170)
    m = [[a["conf"][s][c] for c in CLASSES] for s in SCENARIOS]
    ax.imshow(m, cmap="Greens", vmin=0, vmax=a["nb"])
    for i, ligne in enumerate(m):
        for j, v in enumerate(ligne):
            if v:
                ax.text(j, i, str(v), ha="center", va="center", fontsize=9,
                        color="white" if v > a["nb"] / 2 else "black")
    ax.set_xticks(range(len(CLASSES)), CLASSES, fontsize=8)
    ax.set_yticks(range(len(SCENARIOS)), SCENARIOS, fontsize=8)
    ax.set_xlabel("Classe confirmée par CF-DDF")
    ax.set_ylabel("Scénario simulé")
    ax.set_title(f"Matrice de confusion ({a['nb']} graines par scénario)", fontsize=10)
    fig.tight_layout()
    fig.savefig(IMG / "sim_matrice_confusion.png")
    plt.close(fig)


def figure_delais(a: dict) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=170)
    noms = SCENARIOS[1:]
    ax.boxplot([a["delais"][s] for s in noms], positions=range(len(noms)), widths=0.5,
               patch_artist=True, boxprops=dict(facecolor="#DCEFD9", color=VERT),
               medianprops=dict(color=VERT, linewidth=2), whiskerprops=dict(color=VERT),
               capprops=dict(color=VERT), flierprops=dict(markeredgecolor=VERT))
    ax.scatter(range(len(noms)), [statistics.median(a["suspects"][s]) if a["suspects"][s] else 0
                                  for s in noms], marker="v", color=ORANGE, zorder=3,
               label="premier SUSPECT (médiane)")
    ax.axhline(DELAI_MAX_S, color=ROUGE, ls="--", lw=1.2, label="critère : 15 min (900 s)")
    ax.set_xticks(range(len(noms)), noms)
    ax.set_ylabel("Délai après apparition du défaut (s)")
    ax.set_ylim(0, 1000)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(axis="y", lw=0.3, alpha=0.6)
    ax.set_title("Délai de confirmation du bon diagnostic", fontsize=10)
    fig.tight_layout()
    fig.savefig(IMG / "sim_delais.png")
    plt.close(fig)


def figure_series(a: dict) -> None:
    choix = [(1, "F1 manque de fluide"), (3, "F3 mauvaise condensation"),
             (5, "F5 ventilateur évaporateur arrêté"), (6, "F6 capillaire obstrué")]
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6.4), dpi=170, sharex=True)
    for ax, (n, titre) in zip(axes.flat, choix):
        s = serie(n)
        t = [int(r["t_s"]) / 60 for r in s]
        for col, lab, c in (("SH", "surchauffe SH (°C)", BLEU), ("SC", "sous-refroid. SC (°C)", ORANGE),
                            ("APP_CD", "approche cond. (°C)", ROUGE), ("T_AMB", "T enceinte (°C)", GRIS)):
            ax.plot(t, [flottant(r[col]) for r in s], lw=1.1, color=c, label=lab)
        conf = next((int(r["t_s"]) for r in s if r["defaut_actif"] not in ("", "-", "AUCUN")), None)
        ax.axvline(60, color="black", ls=":", lw=1)
        if conf is not None:
            ax.axvline(conf / 60, color=VERT, ls="--", lw=1.2)
        ax.set_title(titre, fontsize=9)
        ax.set_xlim(40, 90)
        ax.grid(lw=0.3, alpha=0.5)
    fig.supxlabel("Temps (min) — apparition du défaut à 60 min (pointillés noirs), "
                  "confirmation par CF-DDF (tirets verts)", fontsize=9)
    axes[0][0].legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(IMG / "sim_series.png")
    plt.close(fig)


def figure_rampe(a: dict) -> None:
    fig, ax = plt.subplots(figsize=(8.2, 3.8), dpi=170)
    noms = SCENARIOS[1:]
    rampes = sorted({k[1] for k in a["rampe"]})
    larg = 0.26
    for i, rp in enumerate(rampes):
        vals = []
        for s in noms:
            d = [x for x in a["rampe"][(s, rp)] if x is not None]
            vals.append(statistics.mean(d) if d else 0)
        ax.bar([x + (i - 1) * larg for x in range(len(noms))], vals, larg,
               label=f"rampe {rp} s", color=[BLEU, VERT, ORANGE][i])
    ax.axhline(DELAI_MAX_S, color=ROUGE, ls="--", lw=1.2, label="15 min")
    ax.set_xticks(range(len(noms)), noms)
    ax.set_ylabel("Délai moyen de confirmation (s)")
    ax.legend(fontsize=8, ncol=4, loc="upper left")
    ax.set_ylim(0, 1300)
    ax.grid(axis="y", lw=0.3, alpha=0.6)
    fig.tight_layout()
    fig.savefig(IMG / "sim_rampe.png")
    plt.close(fig)


# ------------------------------------------------------------------ 5. LaTeX
def ecrire_tex(a: dict) -> None:
    nd = len(a["defauts"])
    tous_delais = [d for s in a["delais"] for d in a["delais"][s]]
    rampe_ok = all(x is not None and x <= DELAI_MAX_S for v in a["rampe"].values() for x in v)
    rampe_max = max(x for v in a["rampe"].values() for x in v if x is not None)
    rampe_nb = sum(len(v) for v in a["rampe"].values())
    rampe_bons = sum(1 for v in a["rampe"].values() for x in v if x is not None)
    m = {
        "SimGraines": str(a["nb"]),
        "SimEssais": str(nd + a["nb"]),
        "SimEssaisDefaut": str(nd),
        "SimBonsDefaut": str(len(a["bons"])),
        "SimTauxBons": fr(100 * len(a["bons"]) / nd, 0),
        "SimDansDelai": str(len(a["dans_delai"])),
        "SimDelaiMin": str(min(tous_delais)),
        "SimDelaiMax": str(max(tous_delais)),
        "SimDelaiMoy": fr(statistics.mean(tous_delais), 0),
        "SimAlarmesNormal": str(sum(a["conf"]["NORMAL"][c] for c in CLASSES if c != "AUCUN")),
        "SimFaJours": fr(a["fa_jours"], 0),
        "SimFaConfirmations": str(a["fa_conf"]),
        "SimFaCoupures": str(a["fa_coup"]),
        "SimCoupuresFneuf": str(a["coupures"]["F9"]),
        "SimCoupuresAutres": str(sum(v for k, v in a["coupures"].items() if k != "F9")),
        "SimCausesCoupure": ", ".join(a["causes"]).replace("_", r"\_") or "aucune",
        "SimRampeEssais": str(rampe_nb),
        "SimRampeBons": str(rampe_bons),
        "SimRampeMax": str(rampe_max),
        "SimRampeOk": "oui" if rampe_ok else "non",
        "SimCoupureFneufMin": str(min(int(r["delai_coupure_s"]) for r in a["res"]
                                      if r["scenario"] == "F9" and r["relais_coupe"] == "1")),
        "SimCoupureFneufMax": str(max(int(r["delai_coupure_s"]) for r in a["res"]
                                      if r["scenario"] == "F9" and r["relais_coupe"] == "1")),
        "SimRampeMoyLente": fr(statistics.mean(x for (s, rp), v in a["rampe"].items() if rp == 900
                                               for x in v if x is not None), 0),
        "SimRampeMoyRapide": fr(statistics.mean(x for (s, rp), v in a["rampe"].items() if rp == 60
                                                for x in v if x is not None), 0),
    }
    l = ["% GÉNÉRÉ par simulation/campagne/lancer_campagne.py — ne pas éditer."]
    l += [rf"\newcommand{{\{k}}}{{{v}}}" for k, v in m.items()]
    # Tableau des délais par défaut
    l += [r"\newcommand{\TableauDelaisSimulation}{%",
          r"\begin{table}[H]\centering\footnotesize",
          r"\caption{Résultats de la campagne de simulation par défaut ("
          + str(a["nb"]) + r" graines de bruit par scénario)}\label{tab:sim-delais}",
          r"\begin{tabular}{l l c c c c c}", r"\toprule",
          r"\entete Code & Défaut & Bien classés & \multicolumn{3}{c}{Délai de confirmation (s)} & Coupures \\",
          r"\entete & & & min & moyen & max & \\",
          r"\midrule"]
    for s in SCENARIOS[1:]:
        d = a["delais"][s]
        l.append(f"{s} & {LIBELLES[s]} & {len(d)}/{a['nb']} & {min(d) if d else '--'} & "
                 f"{fr(statistics.mean(d), 0) if d else '--'} & {max(d) if d else '--'} & "
                 f"{a['coupures'][s]} \\\\")
    l.append(f"NORMAL & {LIBELLES['NORMAL']} & "
             f"{a['conf']['NORMAL']['AUCUN']}/{a['nb']} sans alarme & -- & -- & -- & "
             f"{a['coupures']['NORMAL']} \\\\")
    l += [r"\bottomrule", r"\end{tabular}", r"\end{table}}"]
    TEX.write_text("\n".join(l) + "\n", encoding="utf-8")
    for k, v in m.items():
        print(f"{k:22s} {v}")


def main() -> None:
    nb = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    compiler_et_lancer(nb)
    a = analyser()
    figure_confusion(a)
    figure_delais(a)
    figure_series(a)
    figure_rampe(a)
    ecrire_tex(a)


if __name__ == "__main__":
    main()
