// Entrées / sorties tout-ou-rien sur GPIO (remplace le PCF8574) — US-D2, US-B2 CA4, US-A1 CA4.
#include <unity.h>

#include <map>

#include "ddf/acquisition/tor.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Une broche forcée (`niveau`) garde son niveau quel que soit le tirage interne : c'est une entrée
// reliée (tirage 10 kohm côté opto, ou opto passant). Une broche absente de `niveau` est en l'air :
// elle suit le tirage interne imposé.
struct FaussesBroches : BrochesNumeriques {
  std::map<int, bool> niveau;
  bool lire(int b) override { return niveau.count(b) ? niveau[b] : true; }
  bool lireAvecTirage(int b, bool haut) override { return niveau.count(b) ? niveau[b] : haut; }
  void ecrire(int b, bool v) override { niveau[b] = v; }
};

void test_brochage_par_defaut_du_projet() {
  const BrochageTor b;
  TEST_ASSERT_EQUAL_INT(25, b.buzzer);
  TEST_ASSERT_EQUAL_INT(26, b.voyant);
  TEST_ASSERT_EQUAL_INT(14, b.degivrage);
}

void test_sorties_actives_haut() {
  FaussesBroches f;
  EsTor es(f);
  es.appliquerSorties(true, false);
  TEST_ASSERT_TRUE(f.niveau[25]);
  TEST_ASSERT_FALSE(f.niveau[26]);
  es.appliquerSorties(false, true);
  TEST_ASSERT_FALSE(f.niveau[25]);
  TEST_ASSERT_TRUE(f.niveau[26]);
}

void test_opto_bloque_pas_de_degivrage() {
  FaussesBroches f;
  f.niveau[14] = true;  // opto bloqué : tirage 10 kohm côté opto
  EsTor es(f);
  const EntreesTor e = es.lireEntrees();
  TEST_ASSERT_TRUE(e.degivrageBranche);
  TEST_ASSERT_FALSE(e.degivrage);
}

void test_opto_passant_degivrage_actif() {
  FaussesBroches f;
  f.niveau[14] = false;
  EsTor es(f);
  const EntreesTor e = es.lireEntrees();
  TEST_ASSERT_TRUE(e.degivrageBranche);
  TEST_ASSERT_TRUE(e.degivrage);
}

// Opto (et son tirage) absent de la plaque : GPIO14 en l'air suit le tirage interne imposé ;
// lectures différentes en tirage bas puis haut -> entrée non branchée (DEGIV invalide, F10).
void test_opto_absent_detecte_par_les_tirages_internes() {
  FaussesBroches f;
  EsTor es(f);
  TEST_ASSERT_FALSE(es.lireEntrees().degivrageBranche);
}

void test_brochage_configurable() {
  FaussesBroches f;
  BrochageTor b;
  b.buzzer = 5;
  EsTor es(f, b);
  es.appliquerSorties(true, false);
  TEST_ASSERT_TRUE(f.niveau[5]);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_brochage_par_defaut_du_projet);
  RUN_TEST(test_sorties_actives_haut);
  RUN_TEST(test_opto_bloque_pas_de_degivrage);
  RUN_TEST(test_opto_passant_degivrage_actif);
  RUN_TEST(test_opto_absent_detecte_par_les_tirages_internes);
  RUN_TEST(test_brochage_configurable);
  return UNITY_END();
}
