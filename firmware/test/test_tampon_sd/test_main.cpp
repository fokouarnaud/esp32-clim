// US-F1 CA1/CA2 — tampon de lignes et reprise après coupure.
#include <unity.h>

#include <string>
#include <vector>

#include "ddf/journal/tampon_sd.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

void test_lignes_rejouees_dans_l_ordre() {
  TamponLignes t;
  t.ajouter("a\n");
  t.ajouter("b\n");
  std::vector<std::string> ecrites;
  TEST_ASSERT_EQUAL_UINT32(2, t.vider([&](const std::string& l) { ecrites.push_back(l); return true; }));
  TEST_ASSERT_EQUAL_STRING("a\n", ecrites[0].c_str());
  TEST_ASSERT_EQUAL_STRING("b\n", ecrites[1].c_str());
  TEST_ASSERT_EQUAL_UINT32(0, t.enAttente());
}

// CA1 : une écriture qui échoue ne perd pas la ligne.
void test_echec_d_ecriture_conserve_les_lignes() {
  TamponLignes t;
  t.ajouter("a\n");
  t.ajouter("b\n");
  t.ajouter("c\n");
  int appels = 0;
  TEST_ASSERT_EQUAL_UINT32(1, t.vider([&](const std::string&) { return ++appels < 2; }));
  TEST_ASSERT_EQUAL_UINT32(2, t.enAttente());
  std::vector<std::string> ecrites;
  t.vider([&](const std::string& l) { ecrites.push_back(l); return true; });
  TEST_ASSERT_EQUAL_STRING("b\n", ecrites[0].c_str());
  TEST_ASSERT_EQUAL_UINT32(0, t.perdues());
}

void test_tampon_plein_perd_la_plus_ancienne_et_la_compte() {
  TamponLignes t(2);
  t.ajouter("a\n");
  t.ajouter("b\n");
  t.ajouter("c\n");
  TEST_ASSERT_EQUAL_UINT32(2, t.enAttente());
  TEST_ASSERT_EQUAL_UINT32(1, t.perdues());
  std::vector<std::string> ecrites;
  t.vider([&](const std::string& l) { ecrites.push_back(l); return true; });
  TEST_ASSERT_EQUAL_STRING("b\n", ecrites[0].c_str());
}

// CA2 : ligne incomplète laissée par une coupure retirée au redémarrage.
void test_reparation_retire_la_ligne_incomplete() {
  const std::string f = "# en-tete\nligne1\nlig";
  TEST_ASSERT_EQUAL_UINT32(std::string("# en-tete\nligne1\n").size(), tailleApresReparation(f));
}

void test_fichier_sain_inchange() {
  const std::string f = "# en-tete\nligne1\n";
  TEST_ASSERT_EQUAL_UINT32(f.size(), tailleApresReparation(f));
  TEST_ASSERT_EQUAL_UINT32(0, tailleApresReparation(""));
  TEST_ASSERT_EQUAL_UINT32(0, tailleApresReparation("sans_fin_de_ligne"));
}

void test_en_tete_si_fichier_absent_ou_vide() {
  TEST_ASSERT_TRUE(besoinEnTete(false, 0));
  TEST_ASSERT_TRUE(besoinEnTete(true, 0));
  TEST_ASSERT_FALSE(besoinEnTete(true, 120));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_lignes_rejouees_dans_l_ordre);
  RUN_TEST(test_echec_d_ecriture_conserve_les_lignes);
  RUN_TEST(test_tampon_plein_perd_la_plus_ancienne_et_la_compte);
  RUN_TEST(test_reparation_retire_la_ligne_incomplete);
  RUN_TEST(test_fichier_sain_inchange);
  RUN_TEST(test_en_tete_si_fichier_absent_ou_vide);
  return UNITY_END();
}
