// US-G1 (même coeur, source substituable) et US-C1 CA1 (test exhaustif F1-F10 :
// aucun défaut de diagnostic ne commande le relais ; seule la sûreté le peut).
#include <unity.h>

#include <cmath>
#include <cstring>
#include <string>
#include <vector>

#include "ddf/controleur.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const long CYCLE_S = 10;
const long JOUR_S = 24L * 3600L;
const ParametresScenario PS;

ReferenceSaine apprendre() {
  static bool fait = false;
  static ReferenceSaine ref;
  if (fait) return ref;
  const GenerateurScenario g(CodeDefaut::AUCUN, 7);
  ApprentissageReference a(JOUR_S);
  for (long t = 0; t <= JOUR_S; t += CYCLE_S) {
    const Echantillon e = g.echantillon(t);
    a.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, g.courantNominal())), t >= 300, false);
  }
  ref = referenceParDefaut();
  TEST_ASSERT_TRUE(a.terminer(ref) == ResultatApprentissage::ACCEPTE);
  fait = true;
  return ref;
}

// Source « matériel » factice : prouve que le contrôleur ne dépend que de l'interface.
class SourceFixe : public SourceMesures {
 public:
  Echantillon lire(long t) override {
    Echantillon e{};
    e.ts = t;
    for (Mesure& m : e.mesures) m = mesureInvalide();
    e.m(CodeVoie::I_CMP) = {0.0f, Qualite::OK};
    ++lectures;
    return e;
  }
  int lectures = 0;
};

// Source à HP réglable (le reste sain) : pour provoquer des coupures HP_MAX répétées.
class SourceHpReglable : public SourceMesures {
 public:
  Echantillon lire(long t) override {
    Echantillon e{};
    e.ts = t;
    for (Mesure& m : e.mesures) m = mesureInvalide();
    e.m(CodeVoie::P_HP) = {hp, Qualite::OK};
    e.m(CodeVoie::I_CMP) = {3.0f, Qualite::OK};
    e.m(CodeVoie::U_SEC) = {220.0f, Qualite::OK};
    return e;
  }
  float hp = 18.0f;
};

// Trois coupures HP en moins d'une heure -> verrouillage (US-C1 CA3).
long verrouiller(ControleurDdf& c, SourceHpReglable& s) {
  long t = 0;
  for (int k = 0; k < 3; ++k) {
    s.hp = 30.0f;
    for (int i = 0; i < 3; ++i, t += CYCLE_S) c.cycle(t);
    s.hp = 18.0f;
    for (int i = 0; i < 31; ++i, t += CYCLE_S) c.cycle(t);
  }
  return t;
}

void test_verrouillage_maintenu_sans_rearmement_manuel() {
  SourceHpReglable s;
  ControleurDdf c(s, TableParametres(), 3.0f);
  long t = verrouiller(c, s);
  ResultatCycle r{};
  for (int i = 0; i < 60; ++i, t += CYCLE_S) r = c.cycle(t);  // HP normale depuis longtemps
  TEST_ASSERT_TRUE(r.surete.verrouille);
  TEST_ASSERT_TRUE(r.surete.couperCompresseur);
}

void test_rearmement_manuel_leve_le_verrouillage_si_la_condition_a_disparu() {
  SourceHpReglable s;
  ControleurDdf c(s, TableParametres(), 3.0f);
  long t = verrouiller(c, s);
  for (int i = 0; i < 31; ++i, t += CYCLE_S) c.cycle(t);
  c.reamorcerSurete();
  const ResultatCycle r = c.cycle(t);
  TEST_ASSERT_FALSE(r.surete.verrouille);
  TEST_ASSERT_FALSE(r.surete.couperCompresseur);
}

void test_rearmement_manuel_ne_reautorise_pas_si_la_hp_est_encore_excessive() {
  SourceHpReglable s;
  ControleurDdf c(s, TableParametres(), 3.0f);
  long t = verrouiller(c, s);
  s.hp = 30.0f;
  c.cycle(t);
  c.reamorcerSurete();
  const ResultatCycle r = c.cycle(t + CYCLE_S);
  TEST_ASSERT_TRUE(r.surete.couperCompresseur);  // la sûreté reste maître
}

void test_compresseur_en_marche_selon_le_courant() {
  Echantillon e{};
  e.m(CodeVoie::I_CMP) = {3.0f, Qualite::OK};
  TEST_ASSERT_TRUE(compresseurEnMarche(e));
  e.m(CodeVoie::I_CMP) = {0.1f, Qualite::OK};
  TEST_ASSERT_FALSE(compresseurEnMarche(e));
  e.m(CodeVoie::I_CMP) = mesureInvalide();
  TEST_ASSERT_FALSE(compresseurEnMarche(e));
}

void test_cycle_produit_mesures_derivees_csv_et_json() {
  SourceScenario s(GenerateurScenario(CodeDefaut::AUCUN, 1));
  ControleurDdf c(s, TableParametres(), PS.courantNominalA);
  const ResultatCycle r = c.cycle(1795788309L);
  TEST_ASSERT_TRUE(r.compresseurOn);
  TEST_ASSERT_TRUE(r.derivees.surchauffe.estValide());
  TEST_ASSERT_EQUAL_INT32(1795788309L, r.echantillon.ts);
  TEST_ASSERT_EQUAL_STRING("2026-11-27T14:05:09Z", r.ligneCsv.substr(0, 20).c_str());
  TEST_ASSERT_TRUE(r.json.find("\"reference\":\"par_defaut\"") != std::string::npos);
}

void test_source_substituable_meme_controleur() {
  SourceFixe s;
  ControleurDdf c(s, TableParametres(), 3.0f);
  const ResultatCycle r = c.cycle(100);
  TEST_ASSERT_EQUAL_INT(1, s.lectures);
  TEST_ASSERT_FALSE(r.compresseurOn);
  TEST_ASSERT_TRUE(r.diagnostic.defaut == CodeDefaut::F10);  // voies invalides
  TEST_ASSERT_FALSE(r.surete.couperCompresseur);             // mesures invalides : jamais de coupure
}

void test_reference_apprise_signalee_dans_le_json() {
  SourceScenario s(GenerateurScenario(CodeDefaut::AUCUN, 1));
  ControleurDdf c(s, TableParametres(), PS.courantNominalA);
  c.definirReference(apprendre());
  TEST_ASSERT_TRUE(c.cycle(0).json.find("\"reference\":\"apprise\"") != std::string::npos);
}

void test_defaut_confirme_declenche_le_sms_dans_le_meme_cycle() {
  SourceScenario s(GenerateurScenario(CodeDefaut::F3, 2024));
  ControleurDdf c(s, TableParametres(), PS.courantNominalA);
  c.definirReference(apprendre());
  c.definirContacts({{"Technicien", "+237600000001", 1, true}});
  bool vu = false;
  for (long t = 0; t <= PS.debutDefautS + 900 && !vu; t += CYCLE_S) {
    const ResultatCycle r = c.cycle(t);
    if (r.diagnostic.etat == EtatDiagnostic::CONFIRME) {
      TEST_ASSERT_EQUAL_UINT32(1, r.notifications.size());  // US-D1 CA1 : SMS sans délai
      TEST_ASSERT_TRUE(r.notifications[0].canal == Canal::SMS);
      TEST_ASSERT_TRUE(r.notifications[0].defaut == CodeDefaut::F3);
      vu = true;
    }
  }
  TEST_ASSERT_TRUE(vu);
}

// Fluide configurable : les grandeurs dérivées utilisent la table du fluide de l'installation.
class SourceR290 : public SourceMesures {
 public:
  Echantillon lire(long t) override {
    Echantillon e{};
    e.ts = t;
    for (Mesure& m : e.mesures) m = mesureInvalide();
    e.m(CodeVoie::P_BP) = {0.8223f, Qualite::OK};  // R290 : Tsat rosée -27,7 °C (CoolProp)
    e.m(CodeVoie::T_ASP) = {-20.7f, Qualite::OK};
    e.m(CodeVoie::I_CMP) = {3.0f, Qualite::OK};
    return e;
  }
};

void test_controleur_utilise_le_fluide_configure() {
  SourceR290 s;
  ControleurDdf c(s, TableParametres(), 3.0f, false, *tableFluide("R290"));
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 7.0f, c.cycle(0).derivees.surchauffe.valeur);
  ControleurDdf defaut(s, TableParametres(), 3.0f);  // R404A par défaut
  TEST_ASSERT_TRUE(std::fabs(defaut.cycle(0).derivees.surchauffe.valeur - 7.0f) > 2.0f);
}

// US-D1 CA4 : l'acquittement (SMS « OK » ou page web) arrête l'escalade.
void test_acquittement_arrete_les_notifications() {
  SourceScenario s(GenerateurScenario(CodeDefaut::F3, 2024));
  ControleurDdf c(s, TableParametres(), PS.courantNominalA);
  c.definirReference(apprendre());
  c.definirContacts({{"A", "+237600000001", 1, true}, {"B", "+237600000002", 2, true}});
  long t = 0;
  for (; t <= PS.debutDefautS + 900; t += CYCLE_S)
    if (c.cycle(t).diagnostic.etat == EtatDiagnostic::CONFIRME) break;
  c.acquitter();
  int notifications = 0;
  for (long fin = t + 3 * 3600; t < fin; t += CYCLE_S) notifications += static_cast<int>(c.cycle(t).notifications.size());
  TEST_ASSERT_EQUAL_INT(0, notifications);
}

// US-C1 CA1 — exhaustif sur NORMAL + F1…F10, 2 h après l'apparition du défaut.
void verifierRelais(CodeDefaut scenario) {
  SourceScenario s(GenerateurScenario(scenario, 2024));
  ControleurDdf c(s, TableParametres(), PS.courantNominalA);
  c.definirReference(apprendre());
  bool coupe = false;
  CauseSurete cause = CauseSurete::AUCUNE;
  for (long t = 0; t <= PS.debutDefautS + 7200; t += CYCLE_S) {
    const ResultatCycle r = c.cycle(t);
    if (r.surete.couperCompresseur) {
      coupe = true;
      cause = r.surete.cause;
    }
  }
  if (scenario == CodeDefaut::F9) {
    // 175 V < 180 V : c'est la condition de SÛRETÉ « sous-tension sévère » qui coupe, pas le diagnostic.
    TEST_ASSERT_TRUE(coupe);
    TEST_ASSERT_TRUE(cause == CauseSurete::U_MIN);
  } else {
    TEST_ASSERT_FALSE_MESSAGE(coupe, scenario == CodeDefaut::AUCUN ? "NORMAL" : catalogueDefaut(scenario)->codeTexte);
  }
}

void test_relais_normal() { verifierRelais(CodeDefaut::AUCUN); }
void test_relais_f1() { verifierRelais(CodeDefaut::F1); }
void test_relais_f2() { verifierRelais(CodeDefaut::F2); }
void test_relais_f3() { verifierRelais(CodeDefaut::F3); }
void test_relais_f4() { verifierRelais(CodeDefaut::F4); }
void test_relais_f5() { verifierRelais(CodeDefaut::F5); }
void test_relais_f6() { verifierRelais(CodeDefaut::F6); }
void test_relais_f7() { verifierRelais(CodeDefaut::F7); }
void test_relais_f8() { verifierRelais(CodeDefaut::F8); }
void test_relais_f9_coupe_uniquement_par_la_surete_u_min() { verifierRelais(CodeDefaut::F9); }
void test_relais_f10() { verifierRelais(CodeDefaut::F10); }

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_compresseur_en_marche_selon_le_courant);
  RUN_TEST(test_verrouillage_maintenu_sans_rearmement_manuel);
  RUN_TEST(test_rearmement_manuel_leve_le_verrouillage_si_la_condition_a_disparu);
  RUN_TEST(test_rearmement_manuel_ne_reautorise_pas_si_la_hp_est_encore_excessive);
  RUN_TEST(test_cycle_produit_mesures_derivees_csv_et_json);
  RUN_TEST(test_source_substituable_meme_controleur);
  RUN_TEST(test_reference_apprise_signalee_dans_le_json);
  RUN_TEST(test_defaut_confirme_declenche_le_sms_dans_le_meme_cycle);
  RUN_TEST(test_acquittement_arrete_les_notifications);
  RUN_TEST(test_controleur_utilise_le_fluide_configure);
  RUN_TEST(test_relais_normal);
  RUN_TEST(test_relais_f1);
  RUN_TEST(test_relais_f2);
  RUN_TEST(test_relais_f3);
  RUN_TEST(test_relais_f4);
  RUN_TEST(test_relais_f5);
  RUN_TEST(test_relais_f6);
  RUN_TEST(test_relais_f7);
  RUN_TEST(test_relais_f8);
  RUN_TEST(test_relais_f9_coupe_uniquement_par_la_surete_u_min);
  RUN_TEST(test_relais_f10);
  return UNITY_END();
}
