// US-F1 CA2/CA3 — surveillance de la carte microSD.
#include <unity.h>

#include "ddf/journal/surveillance_sd.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const std::uint64_t LIBRE_OK = 8ULL * 1024ULL * 1024ULL * 1024ULL;  // carte de 8 Go vide (> 4 Go : 64 bits requis)

void test_carte_saine_pas_d_alarme() {
  SurveillanceSd s;
  const EtatJournalSd e = s.evaluer(true, LIBRE_OK, true);
  TEST_ASSERT_FALSE(e.alarmeTechnique);
  TEST_ASSERT_TRUE(e.ecrireAutorise);
}

void test_carte_absente_alarme_et_pas_d_ecriture() {
  SurveillanceSd s;
  const EtatJournalSd e = s.evaluer(false, 0, false);
  TEST_ASSERT_TRUE(e.alarmeTechnique);
  TEST_ASSERT_TRUE(e.cause == CauseAlarmeSd::CARTE_ABSENTE);
  TEST_ASSERT_FALSE(e.ecrireAutorise);
}

void test_carte_pleine_alarme_et_pas_d_ecriture() {
  SurveillanceSd s;
  const EtatJournalSd e = s.evaluer(true, 512ULL * 1024ULL, true);
  TEST_ASSERT_TRUE(e.alarmeTechnique);
  TEST_ASSERT_TRUE(e.cause == CauseAlarmeSd::CARTE_PLEINE);
  TEST_ASSERT_FALSE(e.ecrireAutorise);
}

void test_echecs_d_ecriture_repetes_declenchent_l_alarme() {
  SurveillanceSd s;
  TEST_ASSERT_FALSE(s.evaluer(true, LIBRE_OK, false).alarmeTechnique);
  TEST_ASSERT_FALSE(s.evaluer(true, LIBRE_OK, false).alarmeTechnique);
  const EtatJournalSd e = s.evaluer(true, LIBRE_OK, false);
  TEST_ASSERT_TRUE(e.alarmeTechnique);
  TEST_ASSERT_TRUE(e.cause == CauseAlarmeSd::ECRITURE_KO);
  TEST_ASSERT_TRUE(e.ecrireAutorise);  // on continue d'essayer : la carte peut revenir
}

void test_ecriture_reussie_remet_le_compteur_a_zero() {
  SurveillanceSd s;
  s.evaluer(true, LIBRE_OK, false);
  s.evaluer(true, LIBRE_OK, false);
  s.evaluer(true, LIBRE_OK, true);
  TEST_ASSERT_FALSE(s.evaluer(true, LIBRE_OK, false).alarmeTechnique);
}

void test_carte_reinseree_leve_l_alarme() {
  SurveillanceSd s;
  s.evaluer(false, 0, false);
  TEST_ASSERT_FALSE(s.evaluer(true, LIBRE_OK, true).alarmeTechnique);
}

// CA2 : flush au plus tard toutes les 60 s.
void test_flush_toutes_les_60_secondes() {
  SurveillanceSd s;
  TEST_ASSERT_TRUE(s.flushDu(1000));  // premier cycle
  TEST_ASSERT_FALSE(s.flushDu(1010));
  TEST_ASSERT_FALSE(s.flushDu(1050));
  TEST_ASSERT_TRUE(s.flushDu(1060));
  TEST_ASSERT_FALSE(s.flushDu(1070));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_carte_saine_pas_d_alarme);
  RUN_TEST(test_carte_absente_alarme_et_pas_d_ecriture);
  RUN_TEST(test_carte_pleine_alarme_et_pas_d_ecriture);
  RUN_TEST(test_echecs_d_ecriture_repetes_declenchent_l_alarme);
  RUN_TEST(test_ecriture_reussie_remet_le_compteur_a_zero);
  RUN_TEST(test_carte_reinseree_leve_l_alarme);
  RUN_TEST(test_flush_toutes_les_60_secondes);
  return UNITY_END();
}
