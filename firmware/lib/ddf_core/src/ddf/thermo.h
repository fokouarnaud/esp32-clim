// Thermodynamique R404A et grandeurs dérivées — US-A2 (AGENTS.md, PRD-3).
#pragma once

#include "ddf/modele.h"

namespace ddf {

// Températures de saturation (°C) à partir d'une pression relative (bar).
// Côté BP on utilise le point de rosée, côté HP le point de bulle (R404A a un
// léger glissement). Retourne NAN hors domaine de la table (-50…+65 °C).
float tsatRoseeR404A(float pRelBar);
float tsatBulleR404A(float pRelBar);

// Inverses (bar relatif à partir de °C), utilisés par le générateur de scénarios.
float psatRoseeR404A(float tC);
float psatBulleR404A(float tC);

// Entité GrandeursDerivees (PRD-4). Une grandeur dont une entrée est invalide
// est elle-même invalide (US-A2 CA2).
struct GrandeursDerivees {
  Mesure tsatEvap;       // °C, rosée à P_BP
  Mesure tsatCond;       // °C, bulle à P_HP
  Mesure surchauffe;     // K, T_ASP - tsatEvap
  Mesure sousRefroid;    // K, tsatCond - T_LIQ
  Mesure approcheCond;   // K, tsatCond - T_ACO
  Mesure dtRefoulement;  // K, T_REF - tsatCond
  Mesure iCmpNorm;       // -, I_CMP / courant nominal
};

GrandeursDerivees calculerGrandeurs(const Echantillon& e, float courantNominalCmp);

}  // namespace ddf
