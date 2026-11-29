// Fluides configurables : tables de saturation par fluide, comparées à CoolProp 8.1.0.
#include <unity.h>

#include <cmath>
#include <cstring>

#include "ddf/modele/thermo.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

struct Ref { float t, rosee, bulle; };
struct CasFluide { const char* nom; Ref pts[3]; };

const CasFluide CAS[] = {
    {"R507A", {{-27.70f, 1.3223f, 1.3230f}, {12.60f, 8.1016f, 8.1086f}, {47.10f, 21.0621f, 21.0809f}}},
    {"R22", {{-27.70f, 0.7909f, 0.7909f}, {12.60f, 6.3448f, 6.3448f}, {47.10f, 17.1531f, 17.1531f}}},
    {"R134a", {{-27.70f, -0.0732f, -0.0732f}, {12.60f, 3.5049f, 3.5049f}, {47.10f, 11.2311f, 11.2311f}}},
    {"R290", {{-27.70f, 0.8223f, 0.8223f}, {12.60f, 5.8342f, 5.8342f}, {47.10f, 15.0640f, 15.0640f}}},
    {"R407C", {{-27.70f, 0.5261f, 1.0464f}, {12.60f, 5.9948f, 7.3762f}, {47.10f, 17.4775f, 19.7064f}}},
};

void test_fluides_disponibles() {
  const char* attendus[] = {"R404A", "R507A", "R22", "R134a", "R290", "R407C"};
  TEST_ASSERT_EQUAL_UINT32(6, nombreFluides());
  for (const char* n : attendus) TEST_ASSERT_NOT_NULL_MESSAGE(tableFluide(n), n);
  TEST_ASSERT_EQUAL_STRING("R404A", tableR404A().nom);
}

void test_fluide_non_tabule_refuse() {
  TEST_ASSERT_NULL(tableFluide("R448A"));  // absent de CoolProp : non inventé
  TEST_ASSERT_NULL(tableFluide(""));
  TEST_ASSERT_NULL(tableFluide(nullptr));
}

void test_tsat_a_moins_de_0_5_K_de_coolprop() {
  for (const CasFluide& c : CAS) {
    const TableFluide* f = tableFluide(c.nom);
    TEST_ASSERT_NOT_NULL_MESSAGE(f, c.nom);
    for (const Ref& r : c.pts) {
      TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.5f, r.t, tsatRosee(*f, r.rosee), c.nom);
      TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.5f, r.t, tsatBulle(*f, r.bulle), c.nom);
    }
  }
}

void test_inverses_coherents_pour_tous_les_fluides() {
  for (std::size_t i = 0; i < nombreFluides(); ++i) {
    const TableFluide& f = fluideParIndice(i);
    for (float t = -45.0f; t <= 60.0f; t += 5.0f) {
      TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.01f, t, tsatRosee(f, psatRosee(f, t)), f.nom);
      TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.01f, t, tsatBulle(f, psatBulle(f, t)), f.nom);
    }
  }
}

// R407C : glissement important (~6 K) -> rosée bien plus chaude que bulle à pression égale.
void test_glissement_r407c() {
  const TableFluide* f = tableFluide("R407C");
  TEST_ASSERT_NOT_NULL(f);
  TEST_ASSERT_TRUE(tsatRosee(*f, 3.0f) - tsatBulle(*f, 3.0f) > 4.0f);
}

void test_grandeurs_derivees_selon_le_fluide() {
  Echantillon e{};
  for (Mesure& m : e.mesures) m = mesureInvalide();
  e.m(CodeVoie::P_BP) = {0.8223f, Qualite::OK};  // R290 : -27,7 °C
  e.m(CodeVoie::T_ASP) = {-20.7f, Qualite::OK};
  const TableFluide* r290 = tableFluide("R290");
  TEST_ASSERT_NOT_NULL(r290);
  const GrandeursDerivees g = calculerGrandeurs(e, 3.0f, *r290);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 7.0f, g.surchauffe.valeur);
  // Avec la table R404A, la même pression donnerait une surchauffe fausse.
  TEST_ASSERT_TRUE(std::fabs(calculerGrandeurs(e, 3.0f).surchauffe.valeur - 7.0f) > 2.0f);
}

void test_installation_accepte_les_fluides_tabules() {
  Installation i = installationParDefaut();
  i.fluide = "R134a";
  TEST_ASSERT_TRUE(validerInstallation(i) == ErreurInstallation::AUCUNE);
  i.fluide = "R448A";
  TEST_ASSERT_TRUE(validerInstallation(i) == ErreurInstallation::FLUIDE_NON_SUPPORTE);
}

// Seuil de sûreté HP par fluide (CoolProp, bulle à 57 °C) : 26 bar n'a de sens qu'en R404A.
void test_seuil_hp_recommande_par_fluide() {
  const struct { const char* nom; float hp; } cas[] = {{"R404A", 26.01f}, {"R507A", 26.60f}, {"R22", 21.72f},
                                                     {"R134a", 14.64f}, {"R290", 18.88f}, {"R407C", 24.92f}};
  for (const auto& c : cas) TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.3f, c.hp, hpMaxRecommandee(*tableFluide(c.nom)), c.nom);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_fluides_disponibles);
  RUN_TEST(test_fluide_non_tabule_refuse);
  RUN_TEST(test_tsat_a_moins_de_0_5_K_de_coolprop);
  RUN_TEST(test_inverses_coherents_pour_tous_les_fluides);
  RUN_TEST(test_glissement_r407c);
  RUN_TEST(test_grandeurs_derivees_selon_le_fluide);
  RUN_TEST(test_installation_accepte_les_fluides_tabules);
  RUN_TEST(test_seuil_hp_recommande_par_fluide);
  return UNITY_END();
}
