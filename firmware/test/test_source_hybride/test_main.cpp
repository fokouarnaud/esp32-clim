// Source hybride : chaque voie vient des capteurs ou du scénario.
#include <unity.h>

#include "ddf/acquisition/source_hybride.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

class SourceConstante : public SourceMesures {
 public:
  explicit SourceConstante(float v) : v_(v) {}
  int lectures = 0;
  Echantillon lire(long t) override {
    ++lectures;
    Echantillon e{};
    e.ts = t;
    for (std::size_t i = 0; i < NB_VOIES; ++i) e.mesures[i] = {v_ + static_cast<float>(i), Qualite::OK};
    return e;
  }

 private:
  float v_;
};

void test_par_defaut_tout_vient_du_repli() {
  SourceConstante capteurs(100.0f), repli(0.0f);
  SourceHybride h(capteurs, repli);
  for (std::size_t i = 0; i < NB_VOIES; ++i) TEST_ASSERT_FALSE(h.viaCapteur(static_cast<CodeVoie>(i)));
  const Echantillon e = h.lire(42);
  TEST_ASSERT_EQUAL_INT32(42, e.ts);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, e.m(CodeVoie::T_REF).valeur);
}

void test_voies_choisies_viennent_des_capteurs() {
  SourceConstante capteurs(100.0f), repli(0.0f);
  SourceHybride h(capteurs, repli);
  h.utiliserCapteur(CodeVoie::P_HP, true);
  h.utiliserCapteur(CodeVoie::PORTE, true);
  const Echantillon e = h.lire(0);
  TEST_ASSERT_EQUAL_FLOAT(107.0f, e.m(CodeVoie::P_HP).valeur);   // capteur (indice 7)
  TEST_ASSERT_EQUAL_FLOAT(112.0f, e.m(CodeVoie::PORTE).valeur);  // capteur (indice 12)
  TEST_ASSERT_EQUAL_FLOAT(8.0f, e.m(CodeVoie::P_BP).valeur);     // repli
  TEST_ASSERT_TRUE(h.viaCapteur(CodeVoie::P_HP));
}

void test_retour_au_repli() {
  SourceConstante capteurs(100.0f), repli(0.0f);
  SourceHybride h(capteurs, repli);
  h.utiliserCapteur(CodeVoie::T_AMB, true);
  h.utiliserCapteur(CodeVoie::T_AMB, false);
  TEST_ASSERT_EQUAL_FLOAT(4.0f, h.lire(0).m(CodeVoie::T_AMB).valeur);
}

void test_chaque_source_lue_une_seule_fois_par_cycle() {
  SourceConstante capteurs(100.0f), repli(0.0f);
  SourceHybride h(capteurs, repli);
  h.utiliserCapteur(CodeVoie::P_HP, true);
  h.lire(0);
  TEST_ASSERT_EQUAL_INT(1, capteurs.lectures);
  TEST_ASSERT_EQUAL_INT(1, repli.lectures);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_par_defaut_tout_vient_du_repli);
  RUN_TEST(test_voies_choisies_viennent_des_capteurs);
  RUN_TEST(test_retour_au_repli);
  RUN_TEST(test_chaque_source_lue_une_seule_fois_par_cycle);
  return UNITY_END();
}
