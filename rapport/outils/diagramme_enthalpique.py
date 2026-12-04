"""Diagramme enthalpique (log p, h) du R404A et cycle théorique de l'armoire négative.

Usage : python rapport/outils/diagramme_enthalpique.py
Sorties : rapport/img/diagramme_ph_r404a.png et rapport/figures/cycle_r404a_valeurs.tex
(macros LaTeX des grandeurs du cycle : le texte du rapport n'en recopie aucune à la main).

Hypothèses (cycle type, à remplacer par les mesures du Ch5) : enceinte −18 °C,
évaporation −28 °C, condensation 45 °C, surchauffe 10 °C, sous-refroidissement 5 °C,
rendement isentropique du compresseur 0,65.
"""
from pathlib import Path

import CoolProp.CoolProp as CP
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ICI = Path(__file__).resolve().parent.parent
F = "R404A"
T_EV, T_CD, SH, SC, ETA_IS = -28.0, 45.0, 10.0, 5.0, 0.65
K = 273.15
P_ATM = 1.01325e5


def prop(sortie, n1, v1, n2, v2):
    return CP.PropsSI(sortie, n1, v1, n2, v2, F)


# --- Points du cycle (1 aspiration, 2 refoulement, 3 sortie condenseur, 4 entrée évaporateur)
p_ev = prop("P", "T", T_EV + K, "Q", 1)          # pression de rosée à T_EV
p_cd = prop("P", "T", T_CD + K, "Q", 0)          # pression de bulle à T_CD
t1 = T_EV + SH + K
h1, s1 = prop("H", "T", t1, "P", p_ev), prop("S", "T", t1, "P", p_ev)
h2s = prop("H", "S", s1, "P", p_cd)
h2 = h1 + (h2s - h1) / ETA_IS
t2 = prop("T", "H", h2, "P", p_cd) - K
t3 = T_CD - SC + K
h3 = prop("H", "T", t3, "P", p_cd)
h4 = h3
q_ev, w = h1 - h4, h2 - h1
cop = q_ev / w
glissement = prop("T", "P", p_ev, "Q", 1) - prop("T", "P", p_ev, "Q", 0)

# --- Tracé
fig, ax = plt.subplots(figsize=(8.2, 5.4), dpi=170)
t_crit = CP.PropsSI("Tcrit", F)
ts = np.linspace(-60 + K, t_crit - 0.5, 300)
ax.plot([prop("H", "T", t, "Q", 0) / 1e3 for t in ts], [prop("P", "T", t, "Q", 0) / 1e5 for t in ts],
        color="#1565C0", lw=1.6, label="liquide saturé (bulle)")
ax.plot([prop("H", "T", t, "Q", 1) / 1e3 for t in ts], [prop("P", "T", t, "Q", 1) / 1e5 for t in ts],
        color="#C62828", lw=1.6, label="vapeur saturée (rosée)")
# Isothermes de repère dans la vapeur surchauffée
for tc in (0, 40, 80):
    pp = np.geomspace(1.0e5, 30e5, 60)
    hh = []
    for p in pp:
        try:
            if prop("T", "P", p, "Q", 1) < tc + K:
                hh.append(prop("H", "T", tc + K, "P", p) / 1e3)
            else:
                hh.append(np.nan)
        except ValueError:
            hh.append(np.nan)
    ax.plot(hh, pp / 1e5, color="0.6", lw=0.7, ls=":")
    i = int(np.nanargmin(np.abs(pp - 2.2e5)))
    if not np.isnan(hh[i]):
        ax.text(hh[i] + 3, pp[i] / 1e5, f"{tc} °C", fontsize=7, color="0.45")
# Cycle
H = [h1, h2, prop("H", "P", p_cd, "Q", 1), h3, h4, h1]
P = [p_ev, p_cd, p_cd, p_cd, p_ev, p_ev]
ax.plot([h / 1e3 for h in H], [p / 1e5 for p in P], color="#2E7D32", lw=2.2, marker="o", ms=4,
        label="cycle théorique de l'armoire")
for lab, h, p, dx, dy in (("1", h1, p_ev, 4, -0.25), ("2", h2, p_cd, 4, 0.6), ("3", h3, p_cd, -12, 0.6),
                          ("4", h4, p_ev, -12, -0.25)):
    ax.text(h / 1e3 + dx, p / 1e5 + dy, lab, fontsize=11, fontweight="bold", color="#1B4D1F")
ax.set_yscale("log")
ax.set_xlabel("Enthalpie massique h (kJ/kg)")
ax.set_ylabel("Pression absolue p (bar)")
ax.set_xlim(150, 470)
ax.set_ylim(0.7, 40)
ax.grid(True, which="both", lw=0.3, alpha=0.5)
ax.legend(loc="upper left", fontsize=8, framealpha=0.95)
ax.set_title("Diagramme enthalpique du R404A (CoolProp) et cycle de l'armoire négative", fontsize=10)
fig.tight_layout()
img = ICI / "img" / "diagramme_ph_r404a.png"
fig.savefig(img)


def fr(x, n=1):
    return f"{x:.{n}f}".replace(".", "{,}")


macros = {
    "CyTev": fr(T_EV, 0), "CyTcd": fr(T_CD, 0), "CySH": fr(SH, 0), "CySC": fr(SC, 0),
    "CyEtaIs": fr(ETA_IS, 2),
    "CyPev": fr(p_ev / 1e5, 2), "CyPcd": fr(p_cd / 1e5, 1),
    "CyPevRel": fr((p_ev - P_ATM) / 1e5, 2), "CyPcdRel": fr((p_cd - P_ATM) / 1e5, 1),
    "CyHun": fr(h1 / 1e3, 0), "CyHdeux": fr(h2 / 1e3, 0), "CyHtrois": fr(h3 / 1e3, 0),
    "CyTref": fr(t2, 0), "CyQev": fr(q_ev / 1e3, 0), "CyW": fr(w / 1e3, 0), "CyCOP": fr(cop, 2),
    "CyTaux": fr(p_cd / p_ev, 1), "CyGlissement": fr(glissement, 1),
    # Propriétés du fluide
    "FluTcrit": fr(CP.PropsSI("Tcrit", F) - K, 1),
    "FluPcrit": fr(CP.PropsSI("pcrit", F) / 1e5, 1),
    "FluTeb": fr(prop("T", "P", P_ATM, "Q", 0) - K, 1),
    "FluPeqTrente": fr((prop("P", "T", 30 + K, "Q", 0) - P_ATM) / 1e5, 1),
}
lignes = ["% GÉNÉRÉ par rapport/outils/diagramme_enthalpique.py (CoolProp " + CP.get_global_param_string("version")
          + ") — ne pas éditer."]
lignes += [rf"\newcommand{{\{k}}}{{{v}}}" for k, v in macros.items()]
(ICI / "figures" / "cycle_r404a_valeurs.tex").write_text("\n".join(lignes) + "\n", encoding="utf-8")
print(img)
for k, v in macros.items():
    print(f"{k:14s} {v}")
