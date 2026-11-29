// Entrées / sorties tout-ou-rien sur GPIO (remplace le PCF8574) — US-D2, US-B2 CA4.
#include <unity.h>

#include <map>

#include "ddf/acquisition/tor.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

struct FaussesBroches : BrochesNumeriques {
  std::map<int, bool> niveau;
  bool lire(int b) override { return niveau.count(b) ? niveau[b] : true; }  // en l'air = tirage haut
  void ecrire(int b, bool v) override { niveau[b] = v; }
};

void test_brochage_par_defaut_du_projet() {
  const BrochageTor b;
  TEST_ASSERT_EQUAL_INT(25, b.buzzer);
  TEST_ASSERT_EQUAL_INT(26, b.voyant);
  TEST_ASSERT_EQUAL_INT(39, b.porte);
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

void test_ils_ferme_porte_fermee_et_opto_bloque_pas_de_degivrage() {
  FaussesBroches f;
  f.niveau[39] = false;  // ILS fermé vers GND
  f.niveau[14] = true;   // opto bloqué : tirage haut
  EsTor es(f);
  const EntreesTor e = es.lireEntrees();
  TEST_ASSERT_FALSE(e.porteOuverte);
  TEST_ASSERT_FALSE(e.degivrage);
}

void test_porte_ouverte_et_degivrage_actif() {
  FaussesBroches f;
  f.niveau[39] = true;   // ILS ouvert
  f.niveau[14] = false;  // opto passant
  EsTor es(f);
  const EntreesTor e = es.lireEntrees();
  TEST_ASSERT_TRUE(e.porteOuverte);
  TEST_ASSERT_TRUE(e.degivrage);
}

// Fil de l'ILS coupé : le tirage remonte la ligne -> lu « porte ouverte » (alerte, jamais silence).
void test_fil_ils_coupe_vu_comme_porte_ouverte() {
  FaussesBroches f;  // aucune broche forcée : tout en l'air, tiré haut
  EsTor es(f);
  TEST_ASSERT_TRUE(es.lireEntrees().porteOuverte);
  TEST_ASSERT_FALSE(es.lireEntrees().degivrage);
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
  RUN_TEST(test_ils_ferme_porte_fermee_et_opto_bloque_pas_de_degivrage);
  RUN_TEST(test_porte_ouverte_et_degivrage_actif);
  RUN_TEST(test_fil_ils_coupe_vu_comme_porte_ouverte);
  RUN_TEST(test_brochage_configurable);
  return UNITY_END();
}
