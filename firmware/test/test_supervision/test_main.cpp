// US-C1 CA2 (sortie relais fail-safe) et CA4 (watchdog <= 8 s).
#include <unity.h>

#include <initializer_list>

#include "ddf/surete/supervision.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

void test_relais_actif_bas() {
  TEST_ASSERT_TRUE(niveauBrocheRelais(false, LogiqueRelais::ACTIF_BAS));  // HAUT = repos
  TEST_ASSERT_FALSE(niveauBrocheRelais(true, LogiqueRelais::ACTIF_BAS));  // BAS = excité = coupure
}

void test_relais_actif_haut() {
  TEST_ASSERT_FALSE(niveauBrocheRelais(false, LogiqueRelais::ACTIF_HAUT));
  TEST_ASSERT_TRUE(niveauBrocheRelais(true, LogiqueRelais::ACTIF_HAUT));
}

// CA2 : au démarrage (et après tout reset) le relais est au repos -> compresseur autorisé.
void test_demarrage_fail_safe_relais_au_repos() {
  for (LogiqueRelais l : {LogiqueRelais::ACTIF_BAS, LogiqueRelais::ACTIF_HAUT})
    TEST_ASSERT_EQUAL(niveauBrocheRelais(false, l), niveauBrocheAuDemarrage(l));
}

void test_delai_watchdog_au_plus_8_secondes() {
  TEST_ASSERT_TRUE(DELAI_WATCHDOG_MS <= 8000);
  TEST_ASSERT_TRUE(DELAI_WATCHDOG_MS > 0);
}

void test_watchdog_rafraichi_si_toutes_les_taches_vivent() {
  SuperviseurTaches s(4000);
  const int a = s.enregistrer("acquisition");
  const int d = s.enregistrer("diagnostic");
  TEST_ASSERT_TRUE(a >= 0 && d >= 0 && a != d);
  s.signalerVivante(a, 1000);
  s.signalerVivante(d, 1500);
  TEST_ASSERT_TRUE(s.rafraichirWatchdog(4500));
  TEST_ASSERT_NULL(s.tacheEnDefaut(4500));
}

void test_tache_bloquee_laisse_expirer_le_watchdog() {
  SuperviseurTaches s(4000);
  const int a = s.enregistrer("acquisition");
  const int d = s.enregistrer("diagnostic");
  s.signalerVivante(a, 1000);
  s.signalerVivante(d, 1000);
  s.signalerVivante(a, 6000);  // diagnostic muet depuis 5 s
  TEST_ASSERT_FALSE(s.rafraichirWatchdog(6000));
  TEST_ASSERT_EQUAL_STRING("diagnostic", s.tacheEnDefaut(6000));
}

void test_tache_jamais_signalee_bloque_le_rafraichissement() {
  SuperviseurTaches s(4000);
  s.enregistrer("acquisition");
  TEST_ASSERT_FALSE(s.rafraichirWatchdog(100));
}

void test_nombre_de_taches_limite() {
  SuperviseurTaches s;
  for (int i = 0; i < SuperviseurTaches::NB_TACHES_MAX; ++i) TEST_ASSERT_TRUE(s.enregistrer("t") >= 0);
  TEST_ASSERT_EQUAL_INT(-1, s.enregistrer("trop"));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_relais_actif_bas);
  RUN_TEST(test_relais_actif_haut);
  RUN_TEST(test_demarrage_fail_safe_relais_au_repos);
  RUN_TEST(test_delai_watchdog_au_plus_8_secondes);
  RUN_TEST(test_watchdog_rafraichi_si_toutes_les_taches_vivent);
  RUN_TEST(test_tache_bloquee_laisse_expirer_le_watchdog);
  RUN_TEST(test_tache_jamais_signalee_bloque_le_rafraichissement);
  RUN_TEST(test_nombre_de_taches_limite);
  return UNITY_END();
}
