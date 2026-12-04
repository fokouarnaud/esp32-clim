// US-D3 — interrogation à distance par SMS « ETAT », sans internet (réponse au seul contact connu).
#include <unity.h>

#include <cmath>
#include <string>
#include <vector>

#include "ddf/alertes/sms_etat.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Numéros factices, jamais de vrais numéros dans le dépôt.
std::vector<Contact> contacts() {
  return {{"Technicien A", "+237600000001", 1, true}, {"Ancien", "+237600000009", 2, false}};
}

bool contient(const std::string& s, const char* motif) { return s.find(motif) != std::string::npos; }

bool asciiImprimable(const std::string& s) {
  for (unsigned char c : s)
    if (c < 0x20 || c > 0x7E) return false;
  return true;
}

Echantillon echantillon() {
  Echantillon e{};
  for (Mesure& m : e.mesures) m = {1.0f, Qualite::OK};
  e.m(CodeVoie::T_AMB) = {-17.64f, Qualite::OK};
  e.m(CodeVoie::P_HP) = {18.24f, Qualite::OK};
  e.m(CodeVoie::P_BP) = {1.02f, Qualite::OK};
  e.m(CodeVoie::U_SEC) = {219.6f, Qualite::OK};
  return e;
}

GrandeursDerivees derivees() {
  GrandeursDerivees g{};
  g.surchauffe = {7.94f, Qualite::OK};
  g.sousRefroid = {4.1f, Qualite::OK};
  g.approcheCond = {12.3f, Qualite::OK};
  return g;
}

const EtatSurete kSurete{false, CauseSurete::AUCUNE, false, false};

// --- reconnaissance de la demande -------------------------------------------------------------

void test_etat_reconnu_quelle_que_soit_la_casse_et_les_espaces() {
  TEST_ASSERT_TRUE(estDemandeEtat("ETAT"));
  TEST_ASSERT_TRUE(estDemandeEtat(" etat \r"));
  TEST_ASSERT_TRUE(estDemandeEtat("Etat"));
  TEST_ASSERT_FALSE(estDemandeEtat("OK"));
  TEST_ASSERT_FALSE(estDemandeEtat("etats"));
  TEST_ASSERT_FALSE(estDemandeEtat(""));
  TEST_ASSERT_FALSE(estDemandeEtat(nullptr));
}

void test_reponse_seulement_a_un_contact_actif() {
  TEST_ASSERT_TRUE(demandeEtatValide({"+237600000001", "ETAT"}, contacts()));
  TEST_ASSERT_FALSE(demandeEtatValide({"+237600000009", "ETAT"}, contacts()));  // inactif
  TEST_ASSERT_FALSE(demandeEtatValide({"+237699999999", "ETAT"}, contacts()));  // inconnu
  TEST_ASSERT_FALSE(demandeEtatValide({"+237600000001", "OK"}, contacts()));
}

// --- contenu de la réponse ---------------------------------------------------------------------

void test_reponse_normale_mesures_utiles_au_technicien() {
  const std::string s = formaterSmsEtat(
      "CF-01", echantillon(), derivees(),
      SortieDiagnostic{EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, 0.0f, CodeVoie::T_REF}, kSurete);
  TEST_ASSERT_TRUE(contient(s, "CF-01 ETAT NORMAL"));
  TEST_ASSERT_TRUE(contient(s, "Tenc=-17.6C"));
  TEST_ASSERT_TRUE(contient(s, "HP=18.2b"));
  TEST_ASSERT_TRUE(contient(s, "BP=1.02b"));
  TEST_ASSERT_TRUE(contient(s, "SH=7.9C"));
  TEST_ASSERT_TRUE(contient(s, "SC=4.1C"));
  TEST_ASSERT_TRUE(contient(s, "APP=12.3C"));
  TEST_ASSERT_TRUE(contient(s, "U=220V"));
  TEST_ASSERT_TRUE(contient(s, "CMP=OK"));
}

void test_reponse_defaut_suspect_ou_confirme_avec_code() {
  const std::string sus = formaterSmsEtat(
      "CF-01", echantillon(), derivees(),
      SortieDiagnostic{EtatDiagnostic::SUSPECT, CodeDefaut::F3, 0.88f, CodeVoie::T_REF}, kSurete);
  TEST_ASSERT_TRUE(contient(sus, "ETAT SUSPECT F3"));
  const std::string conf = formaterSmsEtat(
      "CF-01", echantillon(), derivees(),
      SortieDiagnostic{EtatDiagnostic::CONFIRME, CodeDefaut::F1, 1.0f, CodeVoie::T_REF}, kSurete);
  TEST_ASSERT_TRUE(contient(conf, "ETAT CONFIRME F1"));
}

void test_reponse_signale_la_coupure_de_surete() {
  const std::string s = formaterSmsEtat(
      "CF-01", echantillon(), derivees(),
      SortieDiagnostic{EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, 0.0f, CodeVoie::T_REF},
      EtatSurete{true, CauseSurete::HP_MAX, true, false});
  TEST_ASSERT_TRUE(contient(s, "CMP=COUPE HP_MAX VERROU"));
}

void test_mesure_invalide_jamais_zero() {
  Echantillon e = echantillon();
  e.m(CodeVoie::P_BP) = mesureInvalide();
  GrandeursDerivees g = derivees();
  g.surchauffe = mesureInvalide();
  const std::string s = formaterSmsEtat(
      "CF-01", e, g, SortieDiagnostic{EtatDiagnostic::CONFIRME, CodeDefaut::F10, 1.0f, CodeVoie::P_BP},
      kSurete);
  TEST_ASSERT_TRUE(contient(s, "BP=?"));
  TEST_ASSERT_TRUE(contient(s, "SH=?"));
}

void test_reponse_tient_dans_un_sms_ascii_dans_le_pire_cas() {
  Echantillon e = echantillon();
  e.m(CodeVoie::T_AMB) = {-49.99f, Qualite::OK};
  e.m(CodeVoie::P_HP) = {34.99f, Qualite::OK};
  e.m(CodeVoie::P_BP) = {-0.99f, Qualite::OK};
  e.m(CodeVoie::U_SEC) = {299.9f, Qualite::OK};
  GrandeursDerivees g{};
  g.surchauffe = {-99.9f, Qualite::OK};
  g.sousRefroid = {-99.9f, Qualite::OK};
  g.approcheCond = {-99.9f, Qualite::OK};
  const std::string s = formaterSmsEtat(
      "CF-01-ARMOIRE", e, g, SortieDiagnostic{EtatDiagnostic::CONFIRME, CodeDefaut::F10, 1.0f, CodeVoie::T_REF},
      EtatSurete{true, CauseSurete::I_MAX, true, true});
  TEST_ASSERT_TRUE(s.size() <= SMS_LONGUEUR_MAX);
  TEST_ASSERT_TRUE(asciiImprimable(s));
  TEST_ASSERT_TRUE(contient(s, "BYPASS"));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_etat_reconnu_quelle_que_soit_la_casse_et_les_espaces);
  RUN_TEST(test_reponse_seulement_a_un_contact_actif);
  RUN_TEST(test_reponse_normale_mesures_utiles_au_technicien);
  RUN_TEST(test_reponse_defaut_suspect_ou_confirme_avec_code);
  RUN_TEST(test_reponse_signale_la_coupure_de_surete);
  RUN_TEST(test_mesure_invalide_jamais_zero);
  RUN_TEST(test_reponse_tient_dans_un_sms_ascii_dans_le_pire_cas);
  return UNITY_END();
}
