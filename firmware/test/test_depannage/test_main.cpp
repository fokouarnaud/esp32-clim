// US-E5 / US-B2 CA5 — fiche de dépannage issue du catalogue et de la matrice.
#include <unity.h>

#include <cstring>
#include <string>

#include "ddf/diagnostic/depannage.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

bool contient(const char* texte, const char* motif) { return std::strstr(texte, motif) != nullptr; }

void test_libelles_et_outils_definis_pour_toutes_les_grandeurs() {
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    const Grandeur g = static_cast<Grandeur>(i);
    TEST_ASSERT_TRUE(std::strlen(libelleGrandeur(g)) > 0);
    TEST_ASSERT_TRUE(std::strlen(outilGrandeur(g)) > 0);
  }
  TEST_ASSERT_TRUE(contient(outilGrandeur(Grandeur::BP), "manifold"));
  TEST_ASSERT_TRUE(contient(outilGrandeur(Grandeur::I_CMP), "pince"));
  TEST_ASSERT_TRUE(contient(outilGrandeur(Grandeur::U_SEC), "voltm"));
}

// Les mesures à contrôler sont exactement les symptômes attendus de la matrice.
void test_mesures_a_controler_suivent_la_matrice() {
  for (int i = 1; i <= 9; ++i) {
    const CodeDefaut d = static_cast<CodeDefaut>(i);
    int attendus = 0;
    for (std::size_t g = 0; g < NB_GRANDEURS; ++g)
      if (tendanceAttendue(d, static_cast<Grandeur>(g)) != Tendance::INDIFFERENT) ++attendus;
    const std::vector<MesureAControler> m = mesuresAControler(d);
    TEST_ASSERT_EQUAL_INT(attendus, static_cast<int>(m.size()));
    for (const MesureAControler& x : m)
      TEST_ASSERT_TRUE(x.attendue == tendanceAttendue(d, x.grandeur));
  }
}

void test_f9_controle_tension_et_courant() {
  const std::vector<MesureAControler> m = mesuresAControler(CodeDefaut::F9);
  TEST_ASSERT_EQUAL_UINT32(2, m.size());
  TEST_ASSERT_TRUE(m[0].grandeur == Grandeur::I_CMP && m[0].attendue == Tendance::HAUSSE);
  TEST_ASSERT_TRUE(m[1].grandeur == Grandeur::U_SEC && m[1].attendue == Tendance::BAISSE);
}

void test_fiche_f3_complete() {
  const FicheDepannage f = ficheDepannage(CodeDefaut::F3);
  TEST_ASSERT_EQUAL_STRING("F3 - Mauvaise condensation", f.titre.c_str());
  TEST_ASSERT_TRUE(f.causes.find("encrasse") != std::string::npos);
  TEST_ASSERT_TRUE(f.consequences.size() > 0);
  TEST_ASSERT_TRUE(f.etapes.size() >= 3);
  TEST_ASSERT_TRUE(f.etapes[0].find("Nettoyer") == 0);
  for (const std::string& e : f.etapes) {
    TEST_ASSERT_TRUE(e.size() > 3);
    TEST_ASSERT_TRUE(e[0] != ' ');
  }
  TEST_ASSERT_FALSE(f.mesures.empty());
}

void test_fiche_f10_sans_mesures_mais_avec_etapes() {
  const FicheDepannage f = ficheDepannage(CodeDefaut::F10);
  TEST_ASSERT_TRUE(f.mesures.empty());
  TEST_ASSERT_FALSE(f.etapes.empty());
}

void test_fiche_aucun_defaut_vide() {
  const FicheDepannage f = ficheDepannage(CodeDefaut::AUCUN);
  TEST_ASSERT_TRUE(f.titre.empty());
  TEST_ASSERT_TRUE(f.etapes.empty());
  TEST_ASSERT_TRUE(f.mesures.empty());
}

void test_toutes_les_fiches_ont_des_etapes() {
  for (int i = 1; i <= 10; ++i) TEST_ASSERT_FALSE(ficheDepannage(static_cast<CodeDefaut>(i)).etapes.empty());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_libelles_et_outils_definis_pour_toutes_les_grandeurs);
  RUN_TEST(test_mesures_a_controler_suivent_la_matrice);
  RUN_TEST(test_f9_controle_tension_et_courant);
  RUN_TEST(test_fiche_f3_complete);
  RUN_TEST(test_fiche_f10_sans_mesures_mais_avec_etapes);
  RUN_TEST(test_fiche_aucun_defaut_vide);
  RUN_TEST(test_toutes_les_fiches_ont_des_etapes);
  return UNITY_END();
}
