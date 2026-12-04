// US-C1 CA3 : réarmement manuel après verrouillage, par la console USB (sur place).
#include <unity.h>

#include "ddf/surete/commande_console.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

void test_rearmer_reconnu_quelle_que_soit_la_casse_et_les_espaces() {
  TEST_ASSERT_TRUE(lireCommandeConsole("REARMER") == CommandeConsole::REARMER);
  TEST_ASSERT_TRUE(lireCommandeConsole("  rearmer\r") == CommandeConsole::REARMER);
}

void test_silence_reconnu() {
  TEST_ASSERT_TRUE(lireCommandeConsole("SILENCE\n") == CommandeConsole::SILENCE);
}

void test_autre_texte_ignore() {
  TEST_ASSERT_TRUE(lireCommandeConsole("") == CommandeConsole::AUCUNE);
  TEST_ASSERT_TRUE(lireCommandeConsole("REARMER MAINTENANT") == CommandeConsole::AUCUNE);
  TEST_ASSERT_TRUE(lireCommandeConsole("bypass") == CommandeConsole::AUCUNE);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_rearmer_reconnu_quelle_que_soit_la_casse_et_les_espaces);
  RUN_TEST(test_silence_reconnu);
  RUN_TEST(test_autre_texte_ignore);
  return UNITY_END();
}
