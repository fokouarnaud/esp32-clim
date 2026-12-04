// US-E2 — message JSON du tableau de bord temps réel.
#include <unity.h>

#include <cmath>
#include <string>

#include "ddf/web/etat_json.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

Echantillon echantillon() {
  Echantillon e{};
  e.ts = 1795788309L;
  for (Mesure& m : e.mesures) m = {1.5f, Qualite::OK};
  e.m(CodeVoie::T_AMB) = {-18.25f, Qualite::OK};
  e.m(CodeVoie::P_BP) = mesureInvalide();
  return e;
}

GrandeursDerivees derivees() {
  GrandeursDerivees g{};
  g.tsatEvap = mesureInvalide();
  g.tsatCond = {42.0f, Qualite::OK};
  g.surchauffe = mesureInvalide();
  g.sousRefroid = {4.0f, Qualite::OK};
  g.approcheCond = {12.0f, Qualite::OK};
  g.dtRefoulement = {45.0f, Qualite::OK};
  g.iCmpNorm = {1.0f, Qualite::OK};
  return g;
}

std::string json(EtatDiagnostic etat = EtatDiagnostic::CONFIRME, CodeDefaut d = CodeDefaut::F3,
                 bool parDefaut = false) {
  return etatJson(echantillon(), derivees(), SortieDiagnostic{etat, d, 1.0f, CodeVoie::T_REF},
                  EtatSurete{true, CauseSurete::HP_MAX, false, false}, parDefaut);
}

bool contient(const std::string& s, const char* motif) { return s.find(motif) != std::string::npos; }

void test_structure_json_equilibree() {
  const std::string j = json();
  int accolades = 0, guillemets = 0;
  for (char c : j) {
    if (c == '{') ++accolades;
    if (c == '}') --accolades;
    if (c == '"') ++guillemets;
    TEST_ASSERT_TRUE(accolades >= 0);
  }
  TEST_ASSERT_EQUAL_INT(0, accolades);
  TEST_ASSERT_EQUAL_INT(0, guillemets % 2);
  TEST_ASSERT_EQUAL_CHAR('{', j.front());
  TEST_ASSERT_EQUAL_CHAR('}', j.back());
}

void test_horodatage_et_voies() {
  const std::string j = json();
  TEST_ASSERT_TRUE(contient(j, "\"ts\":\"2026-11-27T14:05:09Z\""));
  TEST_ASSERT_TRUE(contient(j, "\"T_AMB\":-18.25"));
  TEST_ASSERT_TRUE(contient(j, "\"DEGIV\":1.5"));
}

void test_mesure_invalide_vaut_null_jamais_nan() {
  const std::string j = json();
  TEST_ASSERT_TRUE(contient(j, "\"P_BP\":null"));
  TEST_ASSERT_TRUE(contient(j, "\"SH\":null"));
  TEST_ASSERT_FALSE(contient(j, "nan"));
  TEST_ASSERT_FALSE(contient(j, "inf"));
}

void test_derivees_presentes() {
  const std::string j = json();
  TEST_ASSERT_TRUE(contient(j, "\"TSAT_CD\":42"));
  TEST_ASSERT_TRUE(contient(j, "\"SC\":4"));
  TEST_ASSERT_TRUE(contient(j, "\"I_CMP_N\":1"));
}

void test_diagnostic_et_surete() {
  const std::string j = json();
  TEST_ASSERT_TRUE(contient(j, "\"etat\":\"CONFIRME\""));
  TEST_ASSERT_TRUE(contient(j, "\"defaut\":\"F3\""));
  TEST_ASSERT_TRUE(contient(j, "\"libelle\":\"Mauvaise condensation\""));
  TEST_ASSERT_TRUE(contient(j, "\"coupe\":true"));
  TEST_ASSERT_TRUE(contient(j, "\"cause\":\"HP_MAX\""));
  // Fiche de sûreté : libellé et action affichés par la page web.
  TEST_ASSERT_TRUE(contient(j, "\"causeLibelle\":\"Haute pression excessive\""));
  TEST_ASSERT_TRUE(contient(j, "\"action\":\"Nettoyer le condenseur"));
  TEST_ASSERT_TRUE(contient(j, "\"bypass\":false"));
}

void test_aucun_defaut_vaut_null() {
  const std::string j = json(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN);
  TEST_ASSERT_TRUE(contient(j, "\"etat\":\"AUCUN\""));
  TEST_ASSERT_TRUE(contient(j, "\"defaut\":null"));
}

// US-B1 CA3 : le mode « par défaut » doit être visible à l'écran.
void test_reference_par_defaut_signalee() {
  TEST_ASSERT_TRUE(contient(json(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, true),
                            "\"reference\":\"par_defaut\""));
  TEST_ASSERT_TRUE(contient(json(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, false),
                            "\"reference\":\"apprise\""));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_structure_json_equilibree);
  RUN_TEST(test_horodatage_et_voies);
  RUN_TEST(test_mesure_invalide_vaut_null_jamais_nan);
  RUN_TEST(test_derivees_presentes);
  RUN_TEST(test_diagnostic_et_surete);
  RUN_TEST(test_aucun_defaut_vaut_null);
  RUN_TEST(test_reference_par_defaut_signalee);
  return UNITY_END();
}
