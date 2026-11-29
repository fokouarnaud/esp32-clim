// US-B4 — paramètres réglables (admin), bornés, appliqués au moteur, à la sûreté, aux alertes.
#include <unity.h>

#include <cmath>
#include <cstring>

#include "ddf/modele/parametres.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

void test_table_complete_et_valeurs_par_defaut_dans_leurs_bornes() {
  const TableParametres t;
  TEST_ASSERT_EQUAL_UINT32(14, t.taille());
  const char* cles[] = {"k_sigma", "seuil_score", "persistance_cycles", "inhibition_demarrage_s",
                        "egouttage_s", "porte_max_s", "hp_max_bar", "i_max_a", "u_min_v",
                        "confirmation_surete_s", "anti_court_cycle_s", "max_coupures_heure",
                        "delai_appel_s", "intervalle_rappel_s"};
  for (const char* c : cles) {
    const Parametre* p = t.trouver(c);
    TEST_ASSERT_NOT_NULL_MESSAGE(p, c);
    TEST_ASSERT_TRUE(p->min <= p->defaut && p->defaut <= p->max);
    TEST_ASSERT_EQUAL_FLOAT(p->defaut, p->valeur);
  }
}

void test_par_defaut_identique_aux_structures() {
  const TableParametres t;
  const ParametresDiagnostic d = t.diagnostic(), dRef;
  TEST_ASSERT_EQUAL_FLOAT(dRef.kSigma, d.kSigma);
  TEST_ASSERT_EQUAL_FLOAT(dRef.seuilScore, d.seuilScore);
  TEST_ASSERT_EQUAL_INT(dRef.persistanceCycles, d.persistanceCycles);
  TEST_ASSERT_EQUAL_INT32(dRef.inhibitionDemarrageS, d.inhibitionDemarrageS);
  TEST_ASSERT_EQUAL_INT32(dRef.egouttageS, d.egouttageS);
  TEST_ASSERT_EQUAL_INT32(dRef.porteMaxS, d.porteMaxS);
  const ParametresSurete s = t.surete(), sRef;
  TEST_ASSERT_EQUAL_FLOAT(sRef.hpMaxBar, s.hpMaxBar);
  TEST_ASSERT_EQUAL_FLOAT(sRef.iMaxA, s.iMaxA);
  TEST_ASSERT_EQUAL_FLOAT(sRef.uMinV, s.uMinV);
  TEST_ASSERT_EQUAL_INT32(sRef.confirmationS, s.confirmationS);
  TEST_ASSERT_EQUAL_INT32(sRef.antiCourtCycleS, s.antiCourtCycleS);
  TEST_ASSERT_EQUAL_INT(sRef.maxCoupuresParHeure, s.maxCoupuresParHeure);
  const ParametresAlertes a = t.alertes(), aRef;
  TEST_ASSERT_EQUAL_INT32(aRef.delaiAppelS, a.delaiAppelS);
  TEST_ASSERT_EQUAL_INT32(aRef.intervalleRappelS, a.intervalleRappelS);
}

void test_modification_appliquee_aux_structures() {
  TableParametres t;
  TEST_ASSERT_TRUE(t.modifier("k_sigma", 4.0f));
  TEST_ASSERT_TRUE(t.modifier("persistance_cycles", 12.0f));
  TEST_ASSERT_TRUE(t.modifier("hp_max_bar", 24.5f));
  TEST_ASSERT_TRUE(t.modifier("delai_appel_s", 300.0f));
  TEST_ASSERT_EQUAL_FLOAT(4.0f, t.diagnostic().kSigma);
  TEST_ASSERT_EQUAL_INT(12, t.diagnostic().persistanceCycles);
  TEST_ASSERT_EQUAL_FLOAT(24.5f, t.surete().hpMaxBar);
  TEST_ASSERT_EQUAL_INT32(300, t.alertes().delaiAppelS);
}

void test_cle_inconnue_refusee() {
  TableParametres t;
  TEST_ASSERT_FALSE(t.modifier("inexistant", 1.0f));
  TEST_ASSERT_NULL(t.trouver("inexistant"));
}

// Les bornes protègent les exigences de sûreté et d'anti-spam : on ne peut pas les contourner.
void test_bornes_de_surete_non_contournables() {
  TableParametres t;
  TEST_ASSERT_FALSE(t.modifier("anti_court_cycle_s", 120.0f));   // CA3 : >= 5 min
  TEST_ASSERT_FALSE(t.modifier("intervalle_rappel_s", 600.0f));  // US-D1 CA3 : >= 60 min
  TEST_ASSERT_FALSE(t.modifier("hp_max_bar", 40.0f));
  TEST_ASSERT_FALSE(t.modifier("k_sigma", NAN));
  TEST_ASSERT_EQUAL_INT32(300, t.surete().antiCourtCycleS);
}

void test_reinitialiser_remet_les_valeurs_par_defaut() {
  TableParametres t;
  t.modifier("k_sigma", 5.0f);
  t.reinitialiser();
  TEST_ASSERT_EQUAL_FLOAT(3.0f, t.diagnostic().kSigma);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_table_complete_et_valeurs_par_defaut_dans_leurs_bornes);
  RUN_TEST(test_par_defaut_identique_aux_structures);
  RUN_TEST(test_modification_appliquee_aux_structures);
  RUN_TEST(test_cle_inconnue_refusee);
  RUN_TEST(test_bornes_de_surete_non_contournables);
  RUN_TEST(test_reinitialiser_remet_les_valeurs_par_defaut);
  return UNITY_END();
}
