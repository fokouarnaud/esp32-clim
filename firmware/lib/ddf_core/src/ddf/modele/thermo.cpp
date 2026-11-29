#include "ddf/modele/thermo.h"

#include <cmath>
#include <cstring>

#include "ddf/modele/tables_fluides.h"

namespace ddf {

namespace {

constexpr float P_ATM_BAR = 1.01325f;

// Interpolation linéaire de T en fonction de ln(P absolue).
float tsatDepuisTable(const TableFluide& f, const float* table, float pRelBar) {
  if (!std::isfinite(pRelBar) || table == nullptr) return NAN;
  const float pAbs = pRelBar + P_ATM_BAR;
  if (pAbs < table[0] || pAbs > table[f.nbPoints - 1]) return NAN;
  const float lp = std::log(pAbs);
  for (int i = 1; i < f.nbPoints; ++i) {
    if (pAbs <= table[i]) {
      const float l0 = std::log(table[i - 1]);
      const float l1 = std::log(table[i]);
      const float t0 = f.tMinC + f.pasK * static_cast<float>(i - 1);
      return t0 + f.pasK * (lp - l0) / (l1 - l0);
    }
  }
  return NAN;
}

// Inverse exact de tsatDepuisTable : ln(P) linéaire en T entre deux points.
float psatDepuisTable(const TableFluide& f, const float* table, float tC) {
  if (!std::isfinite(tC) || table == nullptr) return NAN;
  const float x = (tC - f.tMinC) / f.pasK;
  if (x < 0.0f || x > static_cast<float>(f.nbPoints - 1)) return NAN;
  int i = static_cast<int>(x);
  if (i >= f.nbPoints - 1) i = f.nbPoints - 2;
  const float r = x - static_cast<float>(i);
  const float lp = std::log(table[i]) + r * (std::log(table[i + 1]) - std::log(table[i]));
  return std::exp(lp) - P_ATM_BAR;
}

Mesure valide(float v) { return std::isfinite(v) ? Mesure{v, Qualite::OK} : mesureInvalide(); }

Mesure difference(const Mesure& a, const Mesure& b) {
  if (!a.estValide() || !b.estValide()) return mesureInvalide();
  return valide(a.valeur - b.valeur);
}

constexpr std::size_t NB_FLUIDES = sizeof(fluides::TABLES) / sizeof(fluides::TABLES[0]);

}  // namespace

std::size_t nombreFluides() { return NB_FLUIDES; }

const TableFluide& fluideParIndice(std::size_t i) { return fluides::TABLES[i < NB_FLUIDES ? i : 0]; }

const TableFluide* tableFluide(const char* nom) {
  if (nom == nullptr) return nullptr;
  for (const TableFluide& f : fluides::TABLES)
    if (std::strcmp(f.nom, nom) == 0) return &f;
  return nullptr;
}

const TableFluide& tableR404A() { return *tableFluide("R404A"); }

float tsatRosee(const TableFluide& f, float pRelBar) { return tsatDepuisTable(f, f.pRoseeAbsBar, pRelBar); }
float tsatBulle(const TableFluide& f, float pRelBar) { return tsatDepuisTable(f, f.pBulleAbsBar, pRelBar); }
float psatRosee(const TableFluide& f, float tC) { return psatDepuisTable(f, f.pRoseeAbsBar, tC); }
float psatBulle(const TableFluide& f, float tC) { return psatDepuisTable(f, f.pBulleAbsBar, tC); }

float hpMaxRecommandee(const TableFluide& f) { return psatBulle(f, T_CONDENSATION_MAX_C); }

float tsatRoseeR404A(float pRelBar) { return tsatRosee(tableR404A(), pRelBar); }
float tsatBulleR404A(float pRelBar) { return tsatBulle(tableR404A(), pRelBar); }
float psatRoseeR404A(float tC) { return psatRosee(tableR404A(), tC); }
float psatBulleR404A(float tC) { return psatBulle(tableR404A(), tC); }

GrandeursDerivees calculerGrandeurs(const Echantillon& e, float courantNominalCmp, const TableFluide& f) {
  GrandeursDerivees g;
  const Mesure& bp = e.m(CodeVoie::P_BP);
  const Mesure& hp = e.m(CodeVoie::P_HP);
  g.tsatEvap = bp.estValide() ? valide(tsatRosee(f, bp.valeur)) : mesureInvalide();
  g.tsatCond = hp.estValide() ? valide(tsatBulle(f, hp.valeur)) : mesureInvalide();
  g.surchauffe = difference(e.m(CodeVoie::T_ASP), g.tsatEvap);
  g.sousRefroid = difference(g.tsatCond, e.m(CodeVoie::T_LIQ));
  g.approcheCond = difference(g.tsatCond, e.m(CodeVoie::T_ACO));
  g.dtRefoulement = difference(e.m(CodeVoie::T_REF), g.tsatCond);
  const Mesure& i = e.m(CodeVoie::I_CMP);
  g.iCmpNorm = (i.estValide() && courantNominalCmp > 0.0f) ? valide(i.valeur / courantNominalCmp)
                                                            : mesureInvalide();
  return g;
}

GrandeursDerivees calculerGrandeurs(const Echantillon& e, float courantNominalCmp) {
  return calculerGrandeurs(e, courantNominalCmp, tableR404A());
}

}  // namespace ddf
