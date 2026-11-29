// US-B2 CA1/CA2 — codage des symptômes et matrice symptômes -> défauts.
#include <unity.h>

#include <cmath>

#include "ddf/diagnostic/matrice.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Vecteur d'observation écrit indépendamment de la matrice, dans l'ordre :
// BP HP SH SC APP DT I_CMP I_VEV T_AMB U   ('-' baisse, '=' normal, '+' hausse, '?' invalide)
VecteurSymptomes obs(const char* s) {
  VecteurSymptomes v;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    switch (s[i]) {
      case '-': v.t[i] = Tendance::BAISSE; break;
      case '+': v.t[i] = Tendance::HAUSSE; break;
      case '?': v.t[i] = Tendance::INDIFFERENT; break;
      default: v.t[i] = Tendance::NORMAL; break;
    }
  }
  return v;
}

const float SEUIL = 0.85f;

// --- CA1 : codage -----------------------------------------------------------

void test_ecart_superieur_a_k_sigma_code_hausse() {
  const StatGrandeur ref{10.0f, 2.0f, 100};
  TEST_ASSERT_TRUE(coderSymptome({16.5f, Qualite::OK}, ref, 3.0f, 1.0f) == Tendance::HAUSSE);
  TEST_ASSERT_TRUE(coderSymptome({3.5f, Qualite::OK}, ref, 3.0f, 1.0f) == Tendance::BAISSE);
  TEST_ASSERT_TRUE(coderSymptome({15.0f, Qualite::OK}, ref, 3.0f, 1.0f) == Tendance::NORMAL);
}

void test_plancher_evite_les_alarmes_quand_sigma_est_quasi_nul() {
  const StatGrandeur ref{10.0f, 0.01f, 100};
  TEST_ASSERT_TRUE(coderSymptome({10.6f, Qualite::OK}, ref, 3.0f, 1.0f) == Tendance::NORMAL);
  TEST_ASSERT_TRUE(coderSymptome({11.2f, Qualite::OK}, ref, 3.0f, 1.0f) == Tendance::HAUSSE);
}

void test_mesure_invalide_code_indifferent() {
  const StatGrandeur ref{10.0f, 2.0f, 100};
  TEST_ASSERT_TRUE(coderSymptome(mesureInvalide(), ref, 3.0f, 1.0f) == Tendance::INDIFFERENT);
}

void test_planchers_positifs_pour_toutes_les_grandeurs() {
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i)
    TEST_ASSERT_TRUE(plancherGrandeur(static_cast<Grandeur>(i)) > 0.0f);
}

void test_coder_symptomes_utilise_la_reference() {
  ReferenceSaine ref = referenceParDefaut();
  VecteurGrandeurs x;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) x.v[i] = {ref.g[i].moyenne, Qualite::OK};
  x[Grandeur::T_AMB] = {ref[Grandeur::T_AMB].moyenne + 10.0f, Qualite::OK};
  const VecteurSymptomes s = coderSymptomes(x, ref, 3.0f);
  TEST_ASSERT_TRUE(s[Grandeur::T_AMB] == Tendance::HAUSSE);
  TEST_ASSERT_TRUE(s[Grandeur::BP] == Tendance::NORMAL);
}

// --- CA2 : matrice ----------------------------------------------------------

void test_tout_normal_donne_aucun_defaut() {
  TEST_ASSERT_TRUE(evaluerMatrice(obs("=========="), SEUIL).defaut == CodeDefaut::AUCUN);
}

void verifierSignature(const char* vecteur, CodeDefaut attendu) {
  const ResultatMatrice r = evaluerMatrice(obs(vecteur), SEUIL);
  TEST_ASSERT_EQUAL_INT(static_cast<int>(attendu), static_cast<int>(r.defaut));
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 1.0f, r.score);
}

//                                   BP HP SH SC AP DT I  IV TA U
void test_signature_f1_manque_de_fluide() { verifierSignature("--+--+-=+=", CodeDefaut::F1); }
void test_signature_f2_surcharge() { verifierSignature("++-++-+===", CodeDefaut::F2); }
void test_signature_f3_mauvaise_condensation() { verifierSignature("++==+++=+=", CodeDefaut::F3); }
void test_signature_f4_evaporateur_givre() { verifierSignature("---==--=+=", CodeDefaut::F4); }
void test_signature_f5_ventilateur_evap_hs() { verifierSignature("---==---+=", CodeDefaut::F5); }
void test_signature_f6_capillaire_obstrue() { verifierSignature("-=++=+-=+=", CodeDefaut::F6); }
void test_signature_f7_compresseur_inefficace() { verifierSignature("+-=--+-=+=", CodeDefaut::F7); }
void test_signature_f8_porte_isolation() { verifierSignature("+=+=====+=", CodeDefaut::F8); }
void test_signature_f9_sous_tension() { verifierSignature("======+==-", CodeDefaut::F9); }

void test_f10_absent_de_la_matrice() {
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i)
    TEST_ASSERT_TRUE(tendanceAttendue(CodeDefaut::F10, static_cast<Grandeur>(i)) ==
                     Tendance::INDIFFERENT);
}

void test_symptome_invalide_compte_comme_non_observe() {
  // F1 avec la surchauffe invalide : 9 symptômes observés sur 10 attendus.
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 9.0f / 10.0f, scoreDefaut(CodeDefaut::F1, obs("--?--+-=+=")));
}

void test_signature_partielle_sous_le_seuil_donne_aucun() {
  // Seule la température enceinte monte : rien d'assez caractérisé.
  TEST_ASSERT_TRUE(evaluerMatrice(obs("========+="), SEUIL).defaut == CodeDefaut::AUCUN);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_ecart_superieur_a_k_sigma_code_hausse);
  RUN_TEST(test_plancher_evite_les_alarmes_quand_sigma_est_quasi_nul);
  RUN_TEST(test_mesure_invalide_code_indifferent);
  RUN_TEST(test_planchers_positifs_pour_toutes_les_grandeurs);
  RUN_TEST(test_coder_symptomes_utilise_la_reference);
  RUN_TEST(test_tout_normal_donne_aucun_defaut);
  RUN_TEST(test_signature_f1_manque_de_fluide);
  RUN_TEST(test_signature_f2_surcharge);
  RUN_TEST(test_signature_f3_mauvaise_condensation);
  RUN_TEST(test_signature_f4_evaporateur_givre);
  RUN_TEST(test_signature_f5_ventilateur_evap_hs);
  RUN_TEST(test_signature_f6_capillaire_obstrue);
  RUN_TEST(test_signature_f7_compresseur_inefficace);
  RUN_TEST(test_signature_f8_porte_isolation);
  RUN_TEST(test_signature_f9_sous_tension);
  RUN_TEST(test_f10_absent_de_la_matrice);
  RUN_TEST(test_symptome_invalide_compte_comme_non_observe);
  RUN_TEST(test_signature_partielle_sous_le_seuil_donne_aucun);
  return UNITY_END();
}
