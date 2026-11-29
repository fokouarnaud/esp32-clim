// US-D3 — SMS de retour secteur et bilan quotidien (option).
#include <unity.h>

#include <string>

#include "ddf/alertes/alertes.h"
#include "ddf/alertes/vie.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Epochs UTC (Python calendar.timegm) ; 08:00 heure du Cameroun = 07:00 UTC.
const long J_065959 = 1795762799L;
const long J_070000 = 1795762800L;
const long J_225959 = 1795820399L;
const long J_230000 = 1795820400L;  // minuit heure locale
const long JOUR = 86400L;

void test_coupure_longue_signalee_avec_sa_duree() {
  const SuiviSysteme s;
  TEST_ASSERT_EQUAL_INT32(7500, s.dureeCoupureASignaler(10000, 2500));
}

void test_simple_redemarrage_non_signale() {
  const SuiviSysteme s;
  TEST_ASSERT_EQUAL_INT32(0, s.dureeCoupureASignaler(10000, 9950));
}

void test_premiere_mise_en_service_non_signalee() {
  const SuiviSysteme s;
  TEST_ASSERT_EQUAL_INT32(0, s.dureeCoupureASignaler(10000, 0));  // aucune « dernière vie »
  TEST_ASSERT_EQUAL_INT32(0, s.dureeCoupureASignaler(10000, 20000));  // horloge incohérente
}

void test_sms_retour_secteur() {
  const std::string m = formaterSmsRetourSecteur("CF-01", 2 * 3600 + 5 * 60);
  TEST_ASSERT_TRUE(m.find("CF-01") != std::string::npos);
  TEST_ASSERT_TRUE(m.find("RETOUR SECTEUR") != std::string::npos);
  TEST_ASSERT_TRUE(m.find("2h05") != std::string::npos);
  TEST_ASSERT_TRUE(m.size() <= SMS_LONGUEUR_MAX);
}

void test_bilan_desactive_par_defaut() {
  SuiviSysteme s;
  TEST_ASSERT_FALSE(s.bilanDu(J_070000));
}

void test_bilan_une_fois_par_jour_a_8h_heure_locale() {
  ParametresVie p;
  p.bilanQuotidienActif = true;
  SuiviSysteme s(p);
  TEST_ASSERT_FALSE(s.bilanDu(J_065959));
  TEST_ASSERT_TRUE(s.bilanDu(J_070000));
  TEST_ASSERT_FALSE(s.bilanDu(J_070000 + 10));
  TEST_ASSERT_FALSE(s.bilanDu(J_225959));
  TEST_ASSERT_FALSE(s.bilanDu(J_230000));  // nouveau jour local, mais avant 8 h
  TEST_ASSERT_TRUE(s.bilanDu(J_070000 + JOUR));
}

void test_bilan_rattrape_apres_un_demarrage_tardif() {
  ParametresVie p;
  p.bilanQuotidienActif = true;
  SuiviSysteme s(p);
  TEST_ASSERT_TRUE(s.bilanDu(J_070000 + 5 * 3600));  // carte allumée à 13 h locale
}

void test_sms_bilan() {
  const std::string m = formaterSmsBilan("CF-01", {-18.2f, Qualite::OK}, 2, CodeDefaut::AUCUN);
  TEST_ASSERT_TRUE(m.find("BILAN") != std::string::npos);
  TEST_ASSERT_TRUE(m.find("-18.2") != std::string::npos);
  TEST_ASSERT_TRUE(m.find("2 alarme") != std::string::npos);
  TEST_ASSERT_TRUE(m.find("aucun defaut") != std::string::npos);
  const std::string d = formaterSmsBilan("CF-01", mesureInvalide(), 0, CodeDefaut::F5);
  TEST_ASSERT_TRUE(d.find("F5") != std::string::npos);
  TEST_ASSERT_TRUE(d.find("T=?") != std::string::npos);
  TEST_ASSERT_TRUE(d.size() <= SMS_LONGUEUR_MAX);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_coupure_longue_signalee_avec_sa_duree);
  RUN_TEST(test_simple_redemarrage_non_signale);
  RUN_TEST(test_premiere_mise_en_service_non_signalee);
  RUN_TEST(test_sms_retour_secteur);
  RUN_TEST(test_bilan_desactive_par_defaut);
  RUN_TEST(test_bilan_une_fois_par_jour_a_8h_heure_locale);
  RUN_TEST(test_bilan_rattrape_apres_un_demarrage_tardif);
  RUN_TEST(test_sms_bilan);
  return UNITY_END();
}
