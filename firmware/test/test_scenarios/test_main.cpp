// US-G2 — scénarios rejouables, et DoD « Moteur DDF » n°1 de bout en bout :
// 10/10 défauts bien classés, 0 alarme sur NORMAL, délai <= 15 min.
// Chaîne complète : Echantillon brut -> calculerGrandeurs -> extraireGrandeurs ->
// apprentissage 24 h -> MoteurDiagnostic (paramètres par défaut : N = 30 cycles de 10 s).
#include <unity.h>

#include <cmath>
#include <cstdio>
#include <cstring>

#include "ddf/diagnostic/diagnostic.h"
#include "ddf/acquisition/scenario.h"
#include "ddf/modele/thermo.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const long CYCLE_S = 10;
const long DELAI_MAX_S = 15 * 60;
const long JOUR_S = 24L * 3600L;

VecteurGrandeurs grandeurs(const GenerateurScenario& g, const Echantillon& e) {
  return extraireGrandeurs(e, calculerGrandeurs(e, g.courantNominal()));
}

// --- Générateur -------------------------------------------------------------------

void test_scenarios_ont_une_description() {
  for (int i = 0; i <= 10; ++i)
    TEST_ASSERT_TRUE(std::strlen(descriptionScenario(static_cast<CodeDefaut>(i))) > 0);
}

void test_generateur_deterministe() {
  const GenerateurScenario a(CodeDefaut::F3, 42), b(CodeDefaut::F3, 42), c(CodeDefaut::F3, 43);
  const Echantillon ea = a.echantillon(5000), eb = b.echantillon(5000), ec = c.echantillon(5000);
  bool different = false;
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    TEST_ASSERT_EQUAL_FLOAT(ea.mesures[i].valeur, eb.mesures[i].valeur);
    if (ea.mesures[i].valeur != ec.mesures[i].valeur) different = true;
  }
  TEST_ASSERT_TRUE(different);
}

void test_point_de_fonctionnement_sain_coherent_avec_la_reference_par_defaut() {
  const GenerateurScenario g(CodeDefaut::AUCUN, 1);
  const VecteurGrandeurs x = grandeurs(g, g.echantillon(1234));
  const ReferenceSaine r = referenceParDefaut();
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    TEST_ASSERT_TRUE(x.v[i].estValide());
    TEST_ASSERT_FLOAT_WITHIN(r.g[i].ecartType, r.g[i].moyenne, x.v[i].valeur);
  }
}

void test_avant_apparition_le_defaut_est_identique_au_normal() {
  const GenerateurScenario n(CodeDefaut::AUCUN, 9), f(CodeDefaut::F1, 9);
  for (std::size_t i = 0; i < NB_VOIES; ++i)
    TEST_ASSERT_EQUAL_FLOAT(n.echantillon(3000).mesures[i].valeur,
                            f.echantillon(3000).mesures[i].valeur);
}

void test_f10_debranche_la_sonde_bp_apres_apparition() {
  const GenerateurScenario g(CodeDefaut::F10, 1);
  TEST_ASSERT_TRUE(g.echantillon(3000).m(CodeVoie::P_BP).estValide());
  TEST_ASSERT_FALSE(g.echantillon(4000).m(CodeVoie::P_BP).estValide());
}

// --- Bout en bout -----------------------------------------------------------------------

ReferenceSaine apprendre() {
  static bool fait = false;
  static ReferenceSaine ref;
  if (fait) return ref;
  const GenerateurScenario g(CodeDefaut::AUCUN, 7);
  ApprentissageReference a(JOUR_S);
  for (long t = 0; t <= JOUR_S; t += CYCLE_S) {
    const Echantillon e = g.echantillon(t);
    a.ajouter(t, grandeurs(g, e), t >= 300, false);
  }
  ref = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(ref) == ResultatApprentissage::ACCEPTE);
  fait = true;
  return ref;
}

void test_apprentissage_24h_sur_scenario_normal_accepte() {
  const ReferenceSaine r = apprendre();
  TEST_ASSERT_FALSE(r.estParDefaut);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 8.0f, r[Grandeur::SH].moyenne);
}

void test_normal_24h_aucune_alarme() {
  const GenerateurScenario g(CodeDefaut::AUCUN, 2024);  // graine différente de l'apprentissage
  MoteurDiagnostic m;
  m.definirReference(apprendre());
  int confirmations = 0;
  for (long t = 0; t <= JOUR_S; t += CYCLE_S) {
    const Echantillon e = g.echantillon(t);
    if (m.evaluer(e, grandeurs(g, e), true).etat == EtatDiagnostic::CONFIRME) ++confirmations;
  }
  TEST_ASSERT_EQUAL_INT(0, confirmations);
}

void verifierScenario(CodeDefaut attendu) {
  const ParametresScenario p;
  const GenerateurScenario g(attendu, 2024, p);
  MoteurDiagnostic m;
  m.definirReference(apprendre());
  CodeDefaut premier = CodeDefaut::AUCUN;
  long instant = -1;
  for (long t = 0; t <= p.debutDefautS + DELAI_MAX_S && instant < 0; t += CYCLE_S) {
    const Echantillon e = g.echantillon(t);
    const SortieDiagnostic s = m.evaluer(e, grandeurs(g, e), true);
    if (s.etat == EtatDiagnostic::CONFIRME) {
      premier = s.defaut;
      instant = t;
    }
  }
  char msg[96];
  std::snprintf(msg, sizeof msg, "scenario %s : confirme %s apres %ld s",
                catalogueDefaut(attendu)->codeTexte,
                premier == CodeDefaut::AUCUN ? "-" : catalogueDefaut(premier)->codeTexte,
                instant < 0 ? -1L : instant - p.debutDefautS);
  TEST_MESSAGE(msg);
  TEST_ASSERT_TRUE_MESSAGE(instant >= p.debutDefautS, "confirmation avant l'apparition");
  TEST_ASSERT_EQUAL_INT_MESSAGE(static_cast<int>(attendu), static_cast<int>(premier), msg);
  TEST_ASSERT_TRUE_MESSAGE(instant - p.debutDefautS <= DELAI_MAX_S, msg);
}

void test_scenario_f1() { verifierScenario(CodeDefaut::F1); }
void test_scenario_f2() { verifierScenario(CodeDefaut::F2); }
void test_scenario_f3() { verifierScenario(CodeDefaut::F3); }
void test_scenario_f4() { verifierScenario(CodeDefaut::F4); }
void test_scenario_f5() { verifierScenario(CodeDefaut::F5); }
void test_scenario_f6() { verifierScenario(CodeDefaut::F6); }
void test_scenario_f7() { verifierScenario(CodeDefaut::F7); }
void test_scenario_f8() { verifierScenario(CodeDefaut::F8); }
void test_scenario_f9() { verifierScenario(CodeDefaut::F9); }
void test_scenario_f10() { verifierScenario(CodeDefaut::F10); }

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_scenarios_ont_une_description);
  RUN_TEST(test_generateur_deterministe);
  RUN_TEST(test_point_de_fonctionnement_sain_coherent_avec_la_reference_par_defaut);
  RUN_TEST(test_avant_apparition_le_defaut_est_identique_au_normal);
  RUN_TEST(test_f10_debranche_la_sonde_bp_apres_apparition);
  RUN_TEST(test_apprentissage_24h_sur_scenario_normal_accepte);
  RUN_TEST(test_normal_24h_aucune_alarme);
  RUN_TEST(test_scenario_f1);
  RUN_TEST(test_scenario_f2);
  RUN_TEST(test_scenario_f3);
  RUN_TEST(test_scenario_f4);
  RUN_TEST(test_scenario_f5);
  RUN_TEST(test_scenario_f6);
  RUN_TEST(test_scenario_f7);
  RUN_TEST(test_scenario_f8);
  RUN_TEST(test_scenario_f9);
  RUN_TEST(test_scenario_f10);
  return UNITY_END();
}
