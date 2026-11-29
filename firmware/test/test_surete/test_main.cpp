// US-C1 / US-C2 — sûreté et coupure du compresseur.
#include <unity.h>

#include "ddf/surete/surete.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Valeurs nominales d'un MR22T en marche.
const float HP_OK = 17.0f, I_OK = 3.2f, U_OK = 220.0f;

struct Banc {
  GestionSurete g;
  long t = 0;
  EtatSurete dernier{false, CauseSurete::AUCUNE, false, false};

  // Avance de `duree` secondes, une évaluation par seconde.
  EtatSurete avancer(long duree, float hp = HP_OK, float i = I_OK, float u = U_OK,
                     bool bypass = false) {
    for (long k = 0; k < duree; ++k) {
      dernier = g.evaluer(t, {hp, Qualite::OK}, {i, Qualite::OK}, {u, Qualite::OK}, bypass);
      ++t;
    }
    return dernier;
  }
};

// CA1 : rien d'autre ne coupe. 24 h nominales -> jamais de coupure.
void test_fonctionnement_nominal_ne_coupe_jamais() {
  Banc b;
  for (long k = 0; k < 24L * 3600L; ++k) {
    TEST_ASSERT_FALSE(b.avancer(1).couperCompresseur);
  }
}

void test_hp_excessive_coupe_apres_confirmation() {
  Banc b;
  TEST_ASSERT_FALSE(b.avancer(9, 27.0f).couperCompresseur);
  const EtatSurete e = b.avancer(2, 27.0f);
  TEST_ASSERT_TRUE(e.couperCompresseur);
  TEST_ASSERT_TRUE(e.cause == CauseSurete::HP_MAX);
}

void test_pic_de_hp_bref_ne_coupe_pas() {
  Banc b;
  b.avancer(5, 27.0f);
  TEST_ASSERT_FALSE(b.avancer(60).couperCompresseur);
}

void test_surintensite_coupe() {
  Banc b;
  const EtatSurete e = b.avancer(11, HP_OK, 9.5f);
  TEST_ASSERT_TRUE(e.couperCompresseur);
  TEST_ASSERT_TRUE(e.cause == CauseSurete::I_MAX);
}

void test_sous_tension_severe_coupe() {
  Banc b;
  const EtatSurete e = b.avancer(11, HP_OK, I_OK, 170.0f);
  TEST_ASSERT_TRUE(e.couperCompresseur);
  TEST_ASSERT_TRUE(e.cause == CauseSurete::U_MIN);
}

void test_mesure_invalide_ne_coupe_jamais() {
  GestionSurete g;
  EtatSurete e{};
  for (long t = 0; t < 600; ++t)
    e = g.evaluer(t, mesureInvalide(), mesureInvalide(), mesureInvalide(), false);
  TEST_ASSERT_FALSE(e.couperCompresseur);
}

// CA3 : anti-court-cycle >= 5 min depuis la coupure.
void test_reautorisation_apres_anti_court_cycle() {
  Banc b;
  b.avancer(11, 27.0f);  // coupure à t = 10
  TEST_ASSERT_TRUE(b.avancer(290).couperCompresseur);  // t = 300 : 290 s depuis la coupure
  TEST_ASSERT_FALSE(b.avancer(20).couperCompresseur);  // > 300 s : réautorisé
}

void test_reste_coupe_tant_que_la_condition_persiste() {
  Banc b;
  TEST_ASSERT_TRUE(b.avancer(1000, 27.0f).couperCompresseur);
}

// CA3 : 3 coupures en 1 h -> verrouillage, réarmement manuel.
void test_trois_coupures_en_une_heure_verrouillent() {
  Banc b;
  for (int n = 0; n < 2; ++n) {
    b.avancer(11, 27.0f);
    TEST_ASSERT_FALSE(b.avancer(320).couperCompresseur);
  }
  EtatSurete e = b.avancer(11, 27.0f);
  TEST_ASSERT_TRUE(e.verrouille);
  e = b.avancer(1000);
  TEST_ASSERT_TRUE(e.couperCompresseur);
  TEST_ASSERT_TRUE(e.verrouille);
  b.g.reamorcerManuel();
  e = b.avancer(1);
  TEST_ASSERT_FALSE(e.couperCompresseur);
  TEST_ASSERT_FALSE(e.verrouille);
}

void test_coupures_espacees_de_plus_d_une_heure_ne_verrouillent_pas() {
  Banc b;
  for (int n = 0; n < 3; ++n) {
    b.avancer(11, 27.0f);
    b.avancer(40 * 60);
  }
  TEST_ASSERT_FALSE(b.dernier.verrouille);
  TEST_ASSERT_FALSE(b.dernier.couperCompresseur);
}

// US-C2 : bypass physique ou web -> jamais de coupure, et signalé.
void test_bypass_physique_empeche_la_coupure() {
  Banc b;
  const EtatSurete e = b.avancer(60, 27.0f, I_OK, U_OK, true);
  TEST_ASSERT_FALSE(e.couperCompresseur);
  TEST_ASSERT_TRUE(e.bypass);
}

void test_bypass_web_empeche_la_coupure_et_libere_une_coupure_en_cours() {
  Banc b;
  TEST_ASSERT_TRUE(b.avancer(20, 27.0f).couperCompresseur);
  b.g.definirBypassWeb(true);
  const EtatSurete e = b.avancer(1, 27.0f);
  TEST_ASSERT_FALSE(e.couperCompresseur);
  TEST_ASSERT_TRUE(e.bypass);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_fonctionnement_nominal_ne_coupe_jamais);
  RUN_TEST(test_hp_excessive_coupe_apres_confirmation);
  RUN_TEST(test_pic_de_hp_bref_ne_coupe_pas);
  RUN_TEST(test_surintensite_coupe);
  RUN_TEST(test_sous_tension_severe_coupe);
  RUN_TEST(test_mesure_invalide_ne_coupe_jamais);
  RUN_TEST(test_reautorisation_apres_anti_court_cycle);
  RUN_TEST(test_reste_coupe_tant_que_la_condition_persiste);
  RUN_TEST(test_trois_coupures_en_une_heure_verrouillent);
  RUN_TEST(test_coupures_espacees_de_plus_d_une_heure_ne_verrouillent_pas);
  RUN_TEST(test_bypass_physique_empeche_la_coupure);
  RUN_TEST(test_bypass_web_empeche_la_coupure_et_libere_une_coupure_en_cours);
  return UNITY_END();
}
