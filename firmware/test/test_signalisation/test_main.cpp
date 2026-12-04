// US-D2 — buzzer (silence 30 min), voyant, texte OLED.
#include <unity.h>

#include <cmath>
#include <string>

#include "ddf/alertes/signalisation.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

SortieDiagnostic diag(EtatDiagnostic etat, CodeDefaut d) {
  return SortieDiagnostic{etat, d, 1.0f, CodeVoie::T_REF};
}
const EtatSurete SURETE_OK{false, CauseSurete::AUCUNE, false, false};
const EtatSurete SURETE_COUPE{true, CauseSurete::HP_MAX, false, false};

void test_aucun_defaut_tout_eteint() {
  SignalisationLocale s;
  const EtatSignalisation e = s.evaluer(0, diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN), SURETE_OK);
  TEST_ASSERT_FALSE(e.buzzer);
  TEST_ASSERT_TRUE(e.voyant == Voyant::ETEINT);
}

void test_suspect_voyant_clignotant_sans_buzzer() {
  SignalisationLocale s;
  const EtatSignalisation e = s.evaluer(0, diag(EtatDiagnostic::SUSPECT, CodeDefaut::F3), SURETE_OK);
  TEST_ASSERT_FALSE(e.buzzer);
  TEST_ASSERT_TRUE(e.voyant == Voyant::CLIGNOTANT);
}

void test_confirme_voyant_fixe_et_buzzer() {
  SignalisationLocale s;
  const EtatSignalisation e = s.evaluer(0, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3), SURETE_OK);
  TEST_ASSERT_TRUE(e.buzzer);
  TEST_ASSERT_TRUE(e.voyant == Voyant::FIXE);
}

void test_coupure_de_surete_voyant_fixe_et_buzzer() {
  SignalisationLocale s;
  const EtatSignalisation e = s.evaluer(0, diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN), SURETE_COUPE);
  TEST_ASSERT_TRUE(e.buzzer);
  TEST_ASSERT_TRUE(e.voyant == Voyant::FIXE);
}

void test_silence_pendant_une_coupure_de_surete_coupe_le_buzzer_pas_le_voyant() {
  // Relais coupé (HP_MAX), diagnostic normal : l'acquittement fait taire le buzzer, le voyant reste fixe.
  SignalisationLocale s;
  const SortieDiagnostic d = diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN);
  s.evaluer(0, d, SURETE_COUPE);
  s.couperBuzzer(10);
  const EtatSignalisation e = s.evaluer(20, d, SURETE_COUPE);
  TEST_ASSERT_FALSE(e.buzzer);
  TEST_ASSERT_TRUE(e.voyant == Voyant::FIXE);
}

void test_nouvelle_coupure_de_surete_rearme_le_buzzer_pendant_le_silence() {
  SignalisationLocale s;
  const SortieDiagnostic d = diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN);
  s.evaluer(0, d, SURETE_COUPE);
  s.couperBuzzer(10);
  s.evaluer(20, d, SURETE_OK);                                   // condition disparue, relais réarmé
  TEST_ASSERT_TRUE(s.evaluer(30, d, SURETE_COUPE).buzzer);       // nouvelle coupure : on resonne
}

void test_silence_coupe_le_buzzer_30_minutes_mais_pas_le_voyant() {
  SignalisationLocale s;
  const SortieDiagnostic d = diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3);
  s.evaluer(0, d, SURETE_OK);
  s.couperBuzzer(100);
  EtatSignalisation e = s.evaluer(100 + DUREE_SILENCE_BUZZER_S - 1, d, SURETE_OK);
  TEST_ASSERT_FALSE(e.buzzer);
  TEST_ASSERT_TRUE(e.voyant == Voyant::FIXE);
  e = s.evaluer(100 + DUREE_SILENCE_BUZZER_S, d, SURETE_OK);
  TEST_ASSERT_TRUE(e.buzzer);
}

void test_nouveau_defaut_reactive_le_buzzer_pendant_le_silence() {
  SignalisationLocale s;
  s.evaluer(0, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3), SURETE_OK);
  s.couperBuzzer(10);
  TEST_ASSERT_TRUE(s.evaluer(20, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F9), SURETE_OK).buzzer);
}

// --- OLED -----------------------------------------------------------------------

void test_oled_quatre_lignes_de_21_caracteres_au_plus() {
  const TexteOled o = formaterOled({-18.4f, Qualite::OK}, {17.2f, Qualite::OK}, {1.01f, Qualite::OK},
                                   diag(EtatDiagnostic::CONFIRME, CodeDefaut::F10), SURETE_COUPE);
  for (const std::string& l : o.lignes) {
    TEST_ASSERT_TRUE(l.size() > 0);
    TEST_ASSERT_TRUE(l.size() <= OLED_COLONNES);
  }
}

void test_oled_contenu() {
  const TexteOled o = formaterOled({-18.4f, Qualite::OK}, {17.2f, Qualite::OK}, {1.01f, Qualite::OK},
                                   diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3), SURETE_OK);
  TEST_ASSERT_TRUE(o.lignes[0].find("-18.4") != std::string::npos);
  TEST_ASSERT_TRUE(o.lignes[1].find("17.2") != std::string::npos);
  TEST_ASSERT_TRUE(o.lignes[1].find("1.0") != std::string::npos);
  TEST_ASSERT_TRUE(o.lignes[2].find("CONFIRME") != std::string::npos);
  TEST_ASSERT_TRUE(o.lignes[3].find("F3") != std::string::npos);
}

void test_oled_mesure_invalide_et_coupure_affichees() {
  const TexteOled o = formaterOled(mesureInvalide(), {17.2f, Qualite::OK}, mesureInvalide(),
                                   diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN), SURETE_COUPE);
  TEST_ASSERT_TRUE(o.lignes[0].find("--") != std::string::npos);
  TEST_ASSERT_TRUE(o.lignes[0].find("nan") == std::string::npos);
  TEST_ASSERT_TRUE(o.lignes[2].find("COUPURE") != std::string::npos);
}

// Coupure sans défaut confirmé : l'écran dit ce qui a coupé et quoi faire (fiche de sûreté),
// jamais « Aucun defaut » qui laisserait croire que tout va bien.
void test_oled_coupure_parlante_avec_conseil() {
  const TexteOled o = formaterOled({-18.0f, Qualite::OK}, {27.0f, Qualite::OK}, {1.0f, Qualite::OK},
                                   diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN), SURETE_COUPE);
  TEST_ASSERT_EQUAL_STRING("COUPURE HP HAUTE", o.lignes[2].c_str());
  TEST_ASSERT_EQUAL_STRING("Nettoyer condenseur", o.lignes[3].c_str());
}

void test_oled_coupure_verrouillee_indique_le_rearmement() {
  const EtatSurete verrou{true, CauseSurete::I_MAX, true, false};
  const TexteOled o = formaterOled({-18.0f, Qualite::OK}, {18.0f, Qualite::OK}, {1.0f, Qualite::OK},
                                   diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN), verrou);
  TEST_ASSERT_EQUAL_STRING("COUPURE SURINTENSITE", o.lignes[2].c_str());
  TEST_ASSERT_EQUAL_STRING("VERROU: taper REARMER", o.lignes[3].c_str());
}

// Défaut confirmé pendant la coupure : le code du défaut reste affiché (diagnostic de la cause).
void test_oled_coupure_avec_defaut_confirme_garde_le_defaut() {
  const TexteOled o = formaterOled({-18.0f, Qualite::OK}, {27.0f, Qualite::OK}, {1.0f, Qualite::OK},
                                   diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3), SURETE_COUPE);
  TEST_ASSERT_EQUAL_STRING("COUPURE HP HAUTE", o.lignes[2].c_str());
  TEST_ASSERT_TRUE(o.lignes[3].find("F3") == 0);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_oled_coupure_parlante_avec_conseil);
  RUN_TEST(test_oled_coupure_verrouillee_indique_le_rearmement);
  RUN_TEST(test_oled_coupure_avec_defaut_confirme_garde_le_defaut);
  RUN_TEST(test_aucun_defaut_tout_eteint);
  RUN_TEST(test_suspect_voyant_clignotant_sans_buzzer);
  RUN_TEST(test_confirme_voyant_fixe_et_buzzer);
  RUN_TEST(test_coupure_de_surete_voyant_fixe_et_buzzer);
  RUN_TEST(test_silence_coupe_le_buzzer_30_minutes_mais_pas_le_voyant);
  RUN_TEST(test_silence_pendant_une_coupure_de_surete_coupe_le_buzzer_pas_le_voyant);
  RUN_TEST(test_nouvelle_coupure_de_surete_rearme_le_buzzer_pendant_le_silence);
  RUN_TEST(test_nouveau_defaut_reactive_le_buzzer_pendant_le_silence);
  RUN_TEST(test_oled_quatre_lignes_de_21_caracteres_au_plus);
  RUN_TEST(test_oled_contenu);
  RUN_TEST(test_oled_mesure_invalide_et_coupure_affichees);
  return UNITY_END();
}
