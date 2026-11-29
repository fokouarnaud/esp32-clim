// US-A2 — Tsat R404A et grandeurs dérivées.
// Valeurs de référence : CoolProp 8.1.0 (R404A), points HORS grille de la table.
#include <unity.h>

#include <cmath>

#include "ddf/modele/thermo.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

struct PointRef {
  float tC;
  float pRoseeRel;
  float pBulleRel;
};

const PointRef kRef[] = {
    {-41.30f, 0.2206f, 0.2622f}, {-27.70f, 1.2087f, 1.2672f},
    {-18.20f, 2.1977f, 2.2695f}, {-3.90f, 4.2776f, 4.3708f},
    {12.60f, 7.7879f, 7.9055f},  {33.40f, 14.4094f, 14.5511f},
    {47.10f, 20.4627f, 20.6104f}, {58.80f, 26.9536f, 27.0935f},
};

// CA1 : écart <= 0,5 K vs CoolProp sur -45…+60 °C.
void test_tsat_rosee_a_moins_de_0_5_K_de_coolprop() {
  for (const PointRef& p : kRef) TEST_ASSERT_FLOAT_WITHIN(0.5f, p.tC, tsatRoseeR404A(p.pRoseeRel));
}

void test_tsat_bulle_a_moins_de_0_5_K_de_coolprop() {
  for (const PointRef& p : kRef) TEST_ASSERT_FLOAT_WITHIN(0.5f, p.tC, tsatBulleR404A(p.pBulleRel));
}

void test_rosee_et_bulle_different_a_meme_pression() {
  // Glissement R404A : à pression égale, la rosée est plus chaude que la bulle.
  TEST_ASSERT_TRUE(tsatRoseeR404A(2.0f) > tsatBulleR404A(2.0f));
}

void test_psat_rosee_a_moins_de_1_pourcent_de_coolprop() {
  for (const PointRef& p : kRef) {
    const float pAbsRef = p.pRoseeRel + 1.01325f;
    TEST_ASSERT_FLOAT_WITHIN(0.01f * pAbsRef, p.pRoseeRel, psatRoseeR404A(p.tC));
  }
}

void test_psat_bulle_a_moins_de_1_pourcent_de_coolprop() {
  for (const PointRef& p : kRef) {
    const float pAbsRef = p.pBulleRel + 1.01325f;
    TEST_ASSERT_FLOAT_WITHIN(0.01f * pAbsRef, p.pBulleRel, psatBulleR404A(p.tC));
  }
}

void test_psat_puis_tsat_retombe_sur_la_temperature() {
  for (float t = -45.0f; t <= 60.0f; t += 2.5f) {
    TEST_ASSERT_FLOAT_WITHIN(0.01f, t, tsatRoseeR404A(psatRoseeR404A(t)));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, t, tsatBulleR404A(psatBulleR404A(t)));
  }
}

void test_psat_hors_domaine_retourne_nan() {
  TEST_ASSERT_TRUE(std::isnan(psatRoseeR404A(-60.0f)));
  TEST_ASSERT_TRUE(std::isnan(psatBulleR404A(80.0f)));
}

void test_tsat_hors_domaine_retourne_nan() {
  TEST_ASSERT_TRUE(std::isnan(tsatRoseeR404A(-0.99f)));  // vide profond
  TEST_ASSERT_TRUE(std::isnan(tsatBulleR404A(60.0f)));   // au-delà du critique
  TEST_ASSERT_TRUE(std::isnan(tsatRoseeR404A(NAN)));
}

// --- Grandeurs dérivées -----------------------------------------------------

Echantillon echantillonSain() {
  Echantillon e{};
  e.ts = 0;
  for (Mesure& m : e.mesures) m = mesureInvalide();
  e.m(CodeVoie::P_BP) = {1.2087f, Qualite::OK};   // rosée -27,7 °C
  e.m(CodeVoie::T_ASP) = {-20.7f, Qualite::OK};   // SH = 7 K
  e.m(CodeVoie::P_HP) = {14.5511f, Qualite::OK};  // bulle 33,4 °C
  e.m(CodeVoie::T_LIQ) = {29.4f, Qualite::OK};    // SC = 4 K
  e.m(CodeVoie::T_ACO) = {25.4f, Qualite::OK};    // approche = 8 K
  e.m(CodeVoie::T_REF) = {78.4f, Qualite::OK};    // dT refoulement = 45 K
  e.m(CodeVoie::I_CMP) = {3.0f, Qualite::OK};
  return e;
}

void test_grandeurs_derivees_cycle_sain() {
  const GrandeursDerivees g = calculerGrandeurs(echantillonSain(), 2.5f);
  TEST_ASSERT_TRUE(g.tsatEvap.estValide());
  TEST_ASSERT_FLOAT_WITHIN(0.5f, -27.7f, g.tsatEvap.valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 33.4f, g.tsatCond.valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 7.0f, g.surchauffe.valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 4.0f, g.sousRefroid.valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 8.0f, g.approcheCond.valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 45.0f, g.dtRefoulement.valeur);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.2f, g.iCmpNorm.valeur);
}

// CA2 : propagation de l'invalidité, sans contaminer les grandeurs indépendantes.
void test_bp_invalide_invalide_tsat_evap_et_surchauffe_seulement() {
  Echantillon e = echantillonSain();
  e.m(CodeVoie::P_BP) = mesureInvalide();
  const GrandeursDerivees g = calculerGrandeurs(e, 2.5f);
  TEST_ASSERT_FALSE(g.tsatEvap.estValide());
  TEST_ASSERT_FALSE(g.surchauffe.estValide());
  TEST_ASSERT_TRUE(std::isnan(g.surchauffe.valeur));
  TEST_ASSERT_TRUE(g.sousRefroid.estValide());
  TEST_ASSERT_TRUE(g.dtRefoulement.estValide());
}

void test_t_aco_invalide_invalide_seulement_l_approche() {
  Echantillon e = echantillonSain();
  e.m(CodeVoie::T_ACO) = {NAN, Qualite::HORS_PLAGE};
  const GrandeursDerivees g = calculerGrandeurs(e, 2.5f);
  TEST_ASSERT_FALSE(g.approcheCond.estValide());
  TEST_ASSERT_TRUE(g.tsatCond.estValide());
}

void test_courant_nominal_nul_invalide_le_courant_normalise() {
  const GrandeursDerivees g = calculerGrandeurs(echantillonSain(), 0.0f);
  TEST_ASSERT_FALSE(g.iCmpNorm.estValide());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_tsat_rosee_a_moins_de_0_5_K_de_coolprop);
  RUN_TEST(test_tsat_bulle_a_moins_de_0_5_K_de_coolprop);
  RUN_TEST(test_rosee_et_bulle_different_a_meme_pression);
  RUN_TEST(test_psat_rosee_a_moins_de_1_pourcent_de_coolprop);
  RUN_TEST(test_psat_bulle_a_moins_de_1_pourcent_de_coolprop);
  RUN_TEST(test_psat_puis_tsat_retombe_sur_la_temperature);
  RUN_TEST(test_psat_hors_domaine_retourne_nan);
  RUN_TEST(test_tsat_hors_domaine_retourne_nan);
  RUN_TEST(test_grandeurs_derivees_cycle_sain);
  RUN_TEST(test_bp_invalide_invalide_tsat_evap_et_surchauffe_seulement);
  RUN_TEST(test_t_aco_invalide_invalide_seulement_l_approche);
  RUN_TEST(test_courant_nominal_nul_invalide_le_courant_normalise);
  return UNITY_END();
}
