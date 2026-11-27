#include "ddf/thermo.h"

#include <cmath>

#include "ddf/r404a_table.h"

namespace ddf {

namespace {

constexpr float P_ATM_BAR = 1.01325f;

// Interpolation linéaire de T en fonction de ln(P absolue).
float tsatDepuisTable(const float* table, float pRelBar) {
  if (!std::isfinite(pRelBar)) return NAN;
  const float pAbs = pRelBar + P_ATM_BAR;
  if (pAbs < table[0] || pAbs > table[r404a::NB_POINTS - 1]) return NAN;
  const float lp = std::log(pAbs);
  for (int i = 1; i < r404a::NB_POINTS; ++i) {
    if (pAbs <= table[i]) {
      const float l0 = std::log(table[i - 1]);
      const float l1 = std::log(table[i]);
      const float t0 = r404a::T_MIN_C + r404a::PAS_K * static_cast<float>(i - 1);
      return t0 + r404a::PAS_K * (lp - l0) / (l1 - l0);
    }
  }
  return NAN;
}

Mesure valide(float v) { return std::isfinite(v) ? Mesure{v, Qualite::OK} : mesureInvalide(); }

Mesure difference(const Mesure& a, const Mesure& b) {
  if (!a.estValide() || !b.estValide()) return mesureInvalide();
  return valide(a.valeur - b.valeur);
}

Mesure tsat(const Mesure& p, float (*f)(float)) {
  return p.estValide() ? valide(f(p.valeur)) : mesureInvalide();
}

}  // namespace

float tsatRoseeR404A(float pRelBar) { return tsatDepuisTable(r404a::P_ROSEE_ABS_BAR, pRelBar); }

float tsatBulleR404A(float pRelBar) { return tsatDepuisTable(r404a::P_BULLE_ABS_BAR, pRelBar); }

namespace {

// Inverse exact de tsatDepuisTable : ln(P) linéaire en T entre deux points.
float psatDepuisTable(const float* table, float tC) {
  if (!std::isfinite(tC)) return NAN;
  const float x = (tC - r404a::T_MIN_C) / r404a::PAS_K;
  if (x < 0.0f || x > static_cast<float>(r404a::NB_POINTS - 1)) return NAN;
  int i = static_cast<int>(x);
  if (i >= r404a::NB_POINTS - 1) i = r404a::NB_POINTS - 2;
  const float f = x - static_cast<float>(i);
  const float lp = std::log(table[i]) + f * (std::log(table[i + 1]) - std::log(table[i]));
  return std::exp(lp) - P_ATM_BAR;
}

}  // namespace

float psatRoseeR404A(float tC) { return psatDepuisTable(r404a::P_ROSEE_ABS_BAR, tC); }
float psatBulleR404A(float tC) { return psatDepuisTable(r404a::P_BULLE_ABS_BAR, tC); }

GrandeursDerivees calculerGrandeurs(const Echantillon& e, float courantNominalCmp) {
  GrandeursDerivees g;
  g.tsatEvap = tsat(e.m(CodeVoie::P_BP), tsatRoseeR404A);
  g.tsatCond = tsat(e.m(CodeVoie::P_HP), tsatBulleR404A);
  g.surchauffe = difference(e.m(CodeVoie::T_ASP), g.tsatEvap);
  g.sousRefroid = difference(g.tsatCond, e.m(CodeVoie::T_LIQ));
  g.approcheCond = difference(g.tsatCond, e.m(CodeVoie::T_ACO));
  g.dtRefoulement = difference(e.m(CodeVoie::T_REF), g.tsatCond);
  const Mesure& i = e.m(CodeVoie::I_CMP);
  g.iCmpNorm = (i.estValide() && courantNominalCmp > 0.0f) ? valide(i.valeur / courantNominalCmp)
                                                            : mesureInvalide();
  return g;
}

}  // namespace ddf
