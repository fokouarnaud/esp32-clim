// Thermodynamique (R404A par défaut, fluides configurables) et grandeurs dérivées — US-A2.
#pragma once

#include <cstddef>

#include "ddf/modele/modele.h"

namespace ddf {

// Températures de saturation (°C) à partir d'une pression relative (bar).
// Côté BP on utilise le point de rosée, côté HP le point de bulle (R404A a un
// léger glissement). Retourne NAN hors domaine de la table (-50…+65 °C).
float tsatRoseeR404A(float pRelBar);
float tsatBulleR404A(float pRelBar);

// Inverses (bar relatif à partir de °C), utilisés par le générateur de scénarios.
float psatRoseeR404A(float tC);
float psatBulleR404A(float tC);

// --- Fluides configurables (tables générées par simulation/gen_tables_fluides.py, CoolProp) ---
struct TableFluide {
  const char* nom;           // "R404A", "R134a"…
  float tMinC;               // première température de la table
  float pasK;
  int nbPoints;
  const float* pRoseeAbsBar;
  const float* pBulleAbsBar;
};

std::size_t nombreFluides();
const TableFluide& fluideParIndice(std::size_t i);
const TableFluide* tableFluide(const char* nom);  // nullptr si le fluide n'est pas tabulé
const TableFluide& tableR404A();

float tsatRosee(const TableFluide& f, float pRelBar);
float tsatBulle(const TableFluide& f, float pRelBar);
float psatRosee(const TableFluide& f, float tC);
float psatBulle(const TableFluide& f, float tC);

// Seuil de sûreté HP recommandé (bar relatif) : saturation bulle à 57 °C de condensation,
// soit ~26 bar en R404A. À garder sous le réglage du pressostat HP de l'installation.
constexpr float T_CONDENSATION_MAX_C = 57.0f;
float hpMaxRecommandee(const TableFluide& f);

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

GrandeursDerivees calculerGrandeurs(const Echantillon& e, float courantNominalCmp);  // R404A
GrandeursDerivees calculerGrandeurs(const Echantillon& e, float courantNominalCmp, const TableFluide& f);

}  // namespace ddf
