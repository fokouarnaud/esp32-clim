// US-C2 / entité ActionSurete — journal des coupures, bypass et verrouillages.
#include <unity.h>

#include <vector>

#include "ddf/surete/journal_surete.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

EtatSurete etat(bool coupe, CauseSurete c = CauseSurete::AUCUNE, bool verrou = false, bool bypass = false) {
  return EtatSurete{coupe, c, verrou, bypass};
}

void assertUneAction(const std::vector<ActionSurete>& v, TypeActionSurete type, long ts) {
  TEST_ASSERT_EQUAL_UINT32(1, v.size());
  TEST_ASSERT_EQUAL_INT(static_cast<int>(type), static_cast<int>(v[0].type));
  TEST_ASSERT_EQUAL_INT32(ts, v[0].ts);
}

void test_fonctionnement_nominal_ne_journalise_rien() {
  JournalSurete j;
  for (long t = 0; t < 100; ++t) TEST_ASSERT_EQUAL_UINT32(0, j.traiter(t, etat(false)).size());
}

void test_coupure_puis_reautorisation_journalisees_une_fois() {
  JournalSurete j;
  j.traiter(0, etat(false));
  const std::vector<ActionSurete> c = j.traiter(10, etat(true, CauseSurete::HP_MAX));
  assertUneAction(c, TypeActionSurete::COUPURE, 10);
  TEST_ASSERT_TRUE(c[0].cause == CauseSurete::HP_MAX);
  TEST_ASSERT_EQUAL_UINT32(0, j.traiter(11, etat(true, CauseSurete::HP_MAX)).size());
  assertUneAction(j.traiter(320, etat(false)), TypeActionSurete::REAUTORISATION, 320);
}

void test_bypass_active_et_desactive_journalises() {
  JournalSurete j;
  j.traiter(0, etat(false));
  assertUneAction(j.traiter(5, etat(false, CauseSurete::AUCUNE, false, true)),
                  TypeActionSurete::BYPASS_ACTIVE, 5);
  assertUneAction(j.traiter(50, etat(false)), TypeActionSurete::BYPASS_DESACTIVE, 50);
}

void test_bypass_deja_actif_au_demarrage_est_journalise() {
  JournalSurete j;
  assertUneAction(j.traiter(0, etat(false, CauseSurete::AUCUNE, false, true)),
                  TypeActionSurete::BYPASS_ACTIVE, 0);
}

void test_verrouillage_et_deverrouillage_journalises() {
  JournalSurete j;
  j.traiter(0, etat(true, CauseSurete::I_MAX));
  assertUneAction(j.traiter(10, etat(true, CauseSurete::I_MAX, true)), TypeActionSurete::VERROUILLAGE, 10);
  const std::vector<ActionSurete> v = j.traiter(20, etat(false));
  TEST_ASSERT_EQUAL_UINT32(2, v.size());  // déverrouillage + réautorisation
}

void test_ligne_csv() {
  const ActionSurete a{1795788309L, TypeActionSurete::COUPURE, CauseSurete::HP_MAX};
  TEST_ASSERT_EQUAL_STRING("2026-11-27T14:05:09Z;COUPURE;HP_MAX\n", JournalSurete::ligneCsv(a).c_str());
  TEST_ASSERT_EQUAL_STRING("BYPASS_ACTIVE", texteActionSurete(TypeActionSurete::BYPASS_ACTIVE));
  TEST_ASSERT_EQUAL_STRING("U_MIN", texteCauseSurete(CauseSurete::U_MIN));
}

// Intégration avec la vraie GestionSurete.
void test_integration_avec_gestion_surete() {
  GestionSurete g;
  JournalSurete j;
  std::vector<ActionSurete> toutes;
  for (long t = 0; t < 400; ++t) {
    const float hp = t < 30 ? 27.0f : 17.0f;
    const EtatSurete e = g.evaluer(t, {hp, Qualite::OK}, {3.0f, Qualite::OK}, {220.0f, Qualite::OK}, false);
    for (const ActionSurete& a : j.traiter(t, e)) toutes.push_back(a);
  }
  TEST_ASSERT_EQUAL_UINT32(2, toutes.size());
  TEST_ASSERT_TRUE(toutes[0].type == TypeActionSurete::COUPURE);
  TEST_ASSERT_TRUE(toutes[1].type == TypeActionSurete::REAUTORISATION);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_fonctionnement_nominal_ne_journalise_rien);
  RUN_TEST(test_coupure_puis_reautorisation_journalisees_une_fois);
  RUN_TEST(test_bypass_active_et_desactive_journalises);
  RUN_TEST(test_bypass_deja_actif_au_demarrage_est_journalise);
  RUN_TEST(test_verrouillage_et_deverrouillage_journalises);
  RUN_TEST(test_ligne_csv);
  RUN_TEST(test_integration_avec_gestion_surete);
  return UNITY_END();
}
