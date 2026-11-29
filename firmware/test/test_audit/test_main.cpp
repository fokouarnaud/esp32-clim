// Entité JournalAudit (PRD-4) — toute écriture admin tracée (US-E4, US-B4).
#include <unity.h>

#include <string>

#include "ddf/web/audit.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const Utilisateur ADMIN{"admin", Role::ADMIN, "s", "h"};
const Utilisateur LECTEUR{"visiteur", Role::LECTEUR, "s", "h"};

void test_modification_admin_appliquee_et_tracee() {
  TableParametres t;
  JournalAudit j;
  TEST_ASSERT_EQUAL_INT(200, modifierParametreAudite(t, j, 1000, &ADMIN, true, "k_sigma", 4.0f));
  TEST_ASSERT_EQUAL_FLOAT(4.0f, t.diagnostic().kSigma);
  TEST_ASSERT_EQUAL_UINT32(1, j.entrees().size());
  const EntreeAudit e = j.entrees()[0];
  TEST_ASSERT_EQUAL_INT32(1000, e.ts);
  TEST_ASSERT_EQUAL_STRING("admin", e.login.c_str());
  TEST_ASSERT_EQUAL_STRING("k_sigma", e.cible.c_str());
  TEST_ASSERT_EQUAL_FLOAT(3.0f, e.ancienne);
  TEST_ASSERT_EQUAL_FLOAT(4.0f, e.nouvelle);
  TEST_ASSERT_EQUAL_INT(200, e.resultat);
}

void test_sans_session_refuse_401_non_applique_mais_trace() {
  TableParametres t;
  JournalAudit j;
  TEST_ASSERT_EQUAL_INT(401, modifierParametreAudite(t, j, 1000, nullptr, false, "k_sigma", 4.0f));
  TEST_ASSERT_EQUAL_FLOAT(3.0f, t.diagnostic().kSigma);
  TEST_ASSERT_EQUAL_INT(401, j.entrees()[0].resultat);
  TEST_ASSERT_EQUAL_STRING("-", j.entrees()[0].login.c_str());
}

void test_lecteur_refuse_403() {
  TableParametres t;
  JournalAudit j;
  TEST_ASSERT_EQUAL_INT(403, modifierParametreAudite(t, j, 1000, &LECTEUR, true, "k_sigma", 4.0f));
  TEST_ASSERT_EQUAL_FLOAT(3.0f, t.diagnostic().kSigma);
  TEST_ASSERT_EQUAL_INT(403, j.entrees()[0].resultat);
}

void test_valeur_hors_bornes_refusee_400() {
  TableParametres t;
  JournalAudit j;
  TEST_ASSERT_EQUAL_INT(400, modifierParametreAudite(t, j, 1000, &ADMIN, true, "anti_court_cycle_s", 60.0f));
  TEST_ASSERT_EQUAL_INT(400, modifierParametreAudite(t, j, 1001, &ADMIN, true, "inconnu", 1.0f));
  TEST_ASSERT_EQUAL_UINT32(2, j.entrees().size());
  TEST_ASSERT_EQUAL_INT32(300, t.surete().antiCourtCycleS);
}

void test_journal_circulaire() {
  JournalAudit j(2);
  for (long k = 0; k < 3; ++k) j.enregistrer({k, "admin", ActionWeb::ETIQUETER, "F3", 0, 0, 200});
  TEST_ASSERT_EQUAL_UINT32(2, j.entrees().size());
  TEST_ASSERT_EQUAL_INT32(1, j.entrees()[0].ts);
  TEST_ASSERT_EQUAL_INT32(2, j.entrees()[1].ts);
}

void test_ligne_csv() {
  const EntreeAudit e{1795788309L, "admin", ActionWeb::MODIFIER_PARAMETRE, "k_sigma", 3.0f, 4.5f, 200};
  TEST_ASSERT_EQUAL_STRING("2026-11-27T14:05:09Z;admin;MODIFIER_PARAMETRE;k_sigma;3;4.5;200\n",
                           JournalAudit::ligneCsv(e).c_str());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_modification_admin_appliquee_et_tracee);
  RUN_TEST(test_sans_session_refuse_401_non_applique_mais_trace);
  RUN_TEST(test_lecteur_refuse_403);
  RUN_TEST(test_valeur_hors_bornes_refusee_400);
  RUN_TEST(test_journal_circulaire);
  RUN_TEST(test_ligne_csv);
  return UNITY_END();
}
