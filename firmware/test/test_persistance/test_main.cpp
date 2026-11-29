// US-A3 / US-B4 — étalonnage et paramètres persistés (NVS), survivent au redémarrage.
#include <unity.h>

#include <cmath>
#include <set>
#include <string>

#include "ddf/modele/persistance.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

void voiesParDefaut(Voie v[NB_VOIES]) {
  for (std::size_t i = 0; i < NB_VOIES; ++i) v[i] = voieParDefaut(static_cast<CodeVoie>(i));
}

void test_stockage_memoire_ecrit_et_relit() {
  StockageMemoire s;
  float v = 0.0f;
  TEST_ASSERT_FALSE(s.lireFloat("absent", v));
  TEST_ASSERT_TRUE(s.ecrireFloat("cle", 2.5f));
  TEST_ASSERT_TRUE(s.lireFloat("cle", v));
  TEST_ASSERT_EQUAL_FLOAT(2.5f, v);
}

void test_stockage_refuse_une_cle_trop_longue_pour_la_nvs() {
  StockageMemoire s;
  TEST_ASSERT_FALSE(s.ecrireFloat("cle_beaucoup_trop_longue", 1.0f));
}

void test_cles_nvs_courtes_et_uniques() {
  const TableParametres t;
  std::set<std::string> vues;
  for (std::size_t i = 0; i < t.taille(); ++i) {
    const std::string c = cleNvs(t.parametre(i).cle);
    TEST_ASSERT_TRUE(c.size() <= LONGUEUR_CLE_NVS_MAX);
    TEST_ASSERT_TRUE_MESSAGE(vues.insert(c).second, c.c_str());
  }
  for (std::size_t i = 0; i < NB_VOIES; ++i)
    TEST_ASSERT_TRUE(cleNvs((std::string("g_") + codeVoieTexte(static_cast<CodeVoie>(i))).c_str()).size() <=
                     LONGUEUR_CLE_NVS_MAX);
}

// CA US-A3 : coefficients persistés, survivent au reboot.
void test_etalonnage_survit_au_redemarrage() {
  StockageMemoire nvs;
  {
    Voie v[NB_VOIES];
    voiesParDefaut(v);
    TEST_ASSERT_TRUE(etalonnerDeuxPoints(v[static_cast<int>(CodeVoie::T_ASP)], 0.4f, 0.0f, 49.6f, 50.0f));
    sauvegarderEtalonnage(nvs, v);
  }
  Voie apresReboot[NB_VOIES];
  voiesParDefaut(apresReboot);
  TEST_ASSERT_EQUAL_INT(static_cast<int>(NB_VOIES), chargerEtalonnage(nvs, apresReboot));
  const Voie& asp = apresReboot[static_cast<int>(CodeVoie::T_ASP)];
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.0f, appliquerVoie(asp, 0.4f, false).valeur);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, apresReboot[static_cast<int>(CodeVoie::T_REF)].gain);
}

void test_nvs_vide_garde_les_valeurs_par_defaut() {
  const StockageMemoire nvs;
  Voie v[NB_VOIES];
  voiesParDefaut(v);
  TEST_ASSERT_EQUAL_INT(0, chargerEtalonnage(nvs, v));
  TEST_ASSERT_EQUAL_FLOAT(1.0f, v[0].gain);
}

void test_coefficient_corrompu_ignore() {
  StockageMemoire nvs;
  nvs.ecrireFloat("g_T_REF", NAN);
  nvs.ecrireFloat("o_T_REF", 0.0f);
  nvs.ecrireFloat("g_T_LIQ", -1.0f);
  nvs.ecrireFloat("o_T_LIQ", 0.0f);
  Voie v[NB_VOIES];
  voiesParDefaut(v);
  TEST_ASSERT_EQUAL_INT(0, chargerEtalonnage(nvs, v));
  TEST_ASSERT_EQUAL_FLOAT(1.0f, v[0].gain);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, v[1].gain);
}

void test_parametres_survivent_au_redemarrage() {
  StockageMemoire nvs;
  {
    TableParametres t;
    t.modifier("k_sigma", 4.5f);
    t.modifier("inhibition_demarrage_s", 600.0f);
    sauvegarderParametres(nvs, t);
  }
  TableParametres apresReboot;
  TEST_ASSERT_EQUAL_INT(static_cast<int>(apresReboot.taille()), chargerParametres(nvs, apresReboot));
  TEST_ASSERT_EQUAL_FLOAT(4.5f, apresReboot.diagnostic().kSigma);
  TEST_ASSERT_EQUAL_INT32(600, apresReboot.diagnostic().inhibitionDemarrageS);
}

void test_parametre_stocke_hors_bornes_ignore() {
  StockageMemoire nvs;
  nvs.ecrireFloat(cleNvs("anti_court_cycle_s"), 10.0f);  // < 5 min : refusé
  TableParametres t;
  TEST_ASSERT_EQUAL_INT(0, chargerParametres(nvs, t));
  TEST_ASSERT_EQUAL_INT32(300, t.surete().antiCourtCycleS);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_stockage_memoire_ecrit_et_relit);
  RUN_TEST(test_stockage_refuse_une_cle_trop_longue_pour_la_nvs);
  RUN_TEST(test_cles_nvs_courtes_et_uniques);
  RUN_TEST(test_etalonnage_survit_au_redemarrage);
  RUN_TEST(test_nvs_vide_garde_les_valeurs_par_defaut);
  RUN_TEST(test_coefficient_corrompu_ignore);
  RUN_TEST(test_parametres_survivent_au_redemarrage);
  RUN_TEST(test_parametre_stocke_hors_bornes_ignore);
  return UNITY_END();
}
