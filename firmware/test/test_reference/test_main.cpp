// US-B1 — apprentissage de la référence saine.
#include <unity.h>

#include <cmath>

#include "ddf/diagnostic/reference.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const long H = 3600L;

VecteurGrandeurs vecteurConstant(float x) {
  VecteurGrandeurs v;
  for (Mesure& m : v.v) m = {x, Qualite::OK};
  return v;
}

void test_extraire_grandeurs_mappe_derivees_et_mesures() {
  Echantillon e{};
  for (Mesure& m : e.mesures) m = mesureInvalide();
  e.m(CodeVoie::I_VEV) = {0.31f, Qualite::OK};
  e.m(CodeVoie::T_AMB) = {-18.5f, Qualite::OK};
  e.m(CodeVoie::U_SEC) = {221.0f, Qualite::OK};
  GrandeursDerivees d{};
  d.tsatEvap = {-29.0f, Qualite::OK};
  d.tsatCond = {38.0f, Qualite::OK};
  d.surchauffe = {7.5f, Qualite::OK};
  d.sousRefroid = {4.2f, Qualite::OK};
  d.approcheCond = {11.0f, Qualite::OK};
  d.dtRefoulement = {44.0f, Qualite::OK};
  d.iCmpNorm = mesureInvalide();
  const VecteurGrandeurs v = extraireGrandeurs(e, d);
  TEST_ASSERT_EQUAL_FLOAT(-29.0f, v[Grandeur::BP].valeur);
  TEST_ASSERT_EQUAL_FLOAT(38.0f, v[Grandeur::HP].valeur);
  TEST_ASSERT_EQUAL_FLOAT(7.5f, v[Grandeur::SH].valeur);
  TEST_ASSERT_EQUAL_FLOAT(4.2f, v[Grandeur::SC].valeur);
  TEST_ASSERT_EQUAL_FLOAT(11.0f, v[Grandeur::APP_CD].valeur);
  TEST_ASSERT_EQUAL_FLOAT(44.0f, v[Grandeur::DT_REF].valeur);
  TEST_ASSERT_FALSE(v[Grandeur::I_CMP].estValide());
  TEST_ASSERT_EQUAL_FLOAT(0.31f, v[Grandeur::I_VEV].valeur);
  TEST_ASSERT_EQUAL_FLOAT(-18.5f, v[Grandeur::T_AMB].valeur);
  TEST_ASSERT_EQUAL_FLOAT(221.0f, v[Grandeur::U_SEC].valeur);
}

// CA3 : seuils de littérature tant qu'aucun apprentissage n'est accepté.
void test_reference_par_defaut_est_marquee_et_plausible() {
  const ReferenceSaine r = referenceParDefaut();
  TEST_ASSERT_TRUE(r.estParDefaut);
  TEST_ASSERT_TRUE(r[Grandeur::T_AMB].moyenne < -10.0f);  // enceinte négative
  TEST_ASSERT_TRUE(r[Grandeur::BP].moyenne < r[Grandeur::T_AMB].moyenne);
  for (const StatGrandeur& s : r.g) TEST_ASSERT_TRUE(s.ecartType > 0.0f);
}

// CA1 : moyenne et écart-type (échantillon, n-1) par grandeur, régime stable seulement.
void test_apprentissage_calcule_moyenne_et_ecart_type() {
  ApprentissageReference a(24 * H);
  const float valeurs[] = {1.0f, 2.0f, 3.0f, 4.0f};
  long t = 0;
  for (float x : valeurs) {
    a.ajouter(t, vecteurConstant(x), true, false);
    t += 8 * H;
  }
  a.ajouter(t, vecteurConstant(1000.0f), false, false);  // instable : ignoré
  ReferenceSaine r = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(r) == ResultatApprentissage::ACCEPTE);
  TEST_ASSERT_FALSE(r.estParDefaut);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 2.5f, r[Grandeur::SH].moyenne);
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.2910f, r[Grandeur::SH].ecartType);
  TEST_ASSERT_EQUAL_UINT32(4, r[Grandeur::SH].n);
  TEST_ASSERT_EQUAL_INT32(0, r.debut);
  TEST_ASSERT_EQUAL_INT32(32 * H, r.fin);
}

// CA2 : refus si un défaut a été actif pendant l'apprentissage.
void test_apprentissage_refuse_si_defaut_actif() {
  ApprentissageReference a(24 * H);
  a.ajouter(0, vecteurConstant(1.0f), true, false);
  a.ajouter(12 * H, vecteurConstant(1.0f), true, true);
  a.ajouter(30 * H, vecteurConstant(1.0f), true, false);
  ReferenceSaine r = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(r) == ResultatApprentissage::REFUSE_DEFAUT_ACTIF);
  TEST_ASSERT_TRUE(r.estParDefaut);  // inchangée
}

// CA2 : refus si < 80 % d'échantillons valides sur une grandeur.
void test_apprentissage_refuse_si_moins_de_80_pourcent_valides() {
  ApprentissageReference a(24 * H);
  for (int i = 0; i < 10; ++i) {
    VecteurGrandeurs v = vecteurConstant(5.0f);
    if (i < 3) v[Grandeur::SC] = mesureInvalide();  // 70 % valides sur SC
    a.ajouter(static_cast<long>(i) * 3 * H, v, true, false);
  }
  ReferenceSaine r = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(r) == ResultatApprentissage::REFUSE_DONNEES_INVALIDES);
}

void test_apprentissage_accepte_a_80_pourcent_valides() {
  ApprentissageReference a(24 * H);
  for (int i = 0; i < 10; ++i) {
    VecteurGrandeurs v = vecteurConstant(5.0f);
    if (i < 2) v[Grandeur::SC] = mesureInvalide();  // 80 % valides
    a.ajouter(static_cast<long>(i) * 3 * H, v, true, false);
  }
  ReferenceSaine r = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(r) == ResultatApprentissage::ACCEPTE);
  TEST_ASSERT_EQUAL_UINT32(8, r[Grandeur::SC].n);
}

void test_apprentissage_refuse_si_duree_inferieure_a_24h() {
  ApprentissageReference a(24 * H);
  a.ajouter(0, vecteurConstant(1.0f), true, false);
  a.ajouter(23 * H, vecteurConstant(1.0f), true, false);
  ReferenceSaine r = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(r) == ResultatApprentissage::REFUSE_DUREE_INSUFFISANTE);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_extraire_grandeurs_mappe_derivees_et_mesures);
  RUN_TEST(test_reference_par_defaut_est_marquee_et_plausible);
  RUN_TEST(test_apprentissage_calcule_moyenne_et_ecart_type);
  RUN_TEST(test_apprentissage_refuse_si_defaut_actif);
  RUN_TEST(test_apprentissage_refuse_si_moins_de_80_pourcent_valides);
  RUN_TEST(test_apprentissage_accepte_a_80_pourcent_valides);
  RUN_TEST(test_apprentissage_refuse_si_duree_inferieure_a_24h);
  return UNITY_END();
}
