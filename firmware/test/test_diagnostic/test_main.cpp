// US-B2 CA3/CA4 (persistance, inhibitions) et US-B3 (F10 prioritaire).
#include <unity.h>

#include "ddf/diagnostic/diagnostic.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const int N = 3;  // persistance réduite pour les tests
const long CYCLE = 10;

ParametresDiagnostic params() {
  ParametresDiagnostic p;
  p.persistanceCycles = N;
  return p;
}

// Vecteur de grandeurs construit autour de la référence par défaut.
// Ordre : BP HP SH SC APP DT I_CMP I_VEV T_AMB U ; '+' / '-' = écart franc, '=' = moyenne.
VecteurGrandeurs vecteur(const char* sig, const ReferenceSaine& ref = referenceParDefaut()) {
  VecteurGrandeurs x;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    const float ecart = 5.0f * ref.g[i].ecartType + 2.0f * plancherGrandeur(static_cast<Grandeur>(i));
    float v = ref.g[i].moyenne;
    if (sig[i] == '+') v += ecart;
    if (sig[i] == '-') v -= ecart;
    x.v[i] = {v, Qualite::OK};
  }
  return x;
}

const char* const NORMAL = "==========";
const char* const SIG_F1 = "--+--+-=+=";
const char* const SIG_F3 = "++==+++=+=";

Echantillon echantillon(bool porte = false, bool degivrage = false) {
  Echantillon e{};
  for (Mesure& m : e.mesures) m = {1.0f, Qualite::OK};
  e.m(CodeVoie::PORTE) = {porte ? 1.0f : 0.0f, Qualite::OK};
  e.m(CodeVoie::DEGIV) = {degivrage ? 1.0f : 0.0f, Qualite::OK};
  return e;
}

// Fait tourner le compresseur depuis t=0 et passe la temporisation de démarrage.
long demarrer(MoteurDiagnostic& m) {
  long t = 0;
  for (; t <= 300; t += CYCLE) {
    Echantillon e = echantillon();
    e.ts = t;
    m.evaluer(e, vecteur(NORMAL), true);
  }
  return t;
}

SortieDiagnostic cycle(MoteurDiagnostic& m, long& t, const char* sig, bool porte = false,
                       bool degivrage = false, bool compresseurOn = true) {
  Echantillon e = echantillon(porte, degivrage);
  e.ts = t;
  t += CYCLE;
  return m.evaluer(e, vecteur(sig), compresseurOn);
}

void assertEtat(EtatDiagnostic etat, CodeDefaut defaut, const SortieDiagnostic& s) {
  TEST_ASSERT_EQUAL_INT(static_cast<int>(etat), static_cast<int>(s.etat));
  TEST_ASSERT_EQUAL_INT(static_cast<int>(defaut), static_cast<int>(s.defaut));
}

// --- CA4 : inhibitions --------------------------------------------------------

void test_inhibe_pendant_les_5_premieres_minutes_de_marche() {
  MoteurDiagnostic m(params());
  long t = 0;
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3));
  t = 290;
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3));
  t = 310;
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F3, cycle(m, t, SIG_F3));
}

void test_inhibe_compresseur_arrete() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3, false, false, false));
}

void test_redemarrage_relance_la_temporisation() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  cycle(m, t, NORMAL, false, false, false);  // arrêt
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3));  // redémarrage
}

void test_inhibe_pendant_degivrage_et_egouttage() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3, false, true));
  const long finDegivrage = t;
  cycle(m, t, SIG_F3);  // résistance coupée : égouttage commence
  t = finDegivrage + 590;
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3));
  t = finDegivrage + 620;
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F3, cycle(m, t, SIG_F3));
}

void test_porte_ouverte_courte_inhibe_puis_longue_donne_f8() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  const long ouverture = t;
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::AUCUN, cycle(m, t, SIG_F3, true));
  t = ouverture + 310;
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F8, cycle(m, t, SIG_F3, true));
}

// --- CA3 : persistance -------------------------------------------------------------

void test_confirme_apres_n_cycles_consecutifs() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F3, cycle(m, t, SIG_F3));
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F3, cycle(m, t, SIG_F3));
  assertEtat(EtatDiagnostic::CONFIRME, CodeDefaut::F3, cycle(m, t, SIG_F3));
}

void test_changement_de_candidat_remet_la_persistance_a_zero() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  cycle(m, t, SIG_F3);
  cycle(m, t, SIG_F3);
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F1, cycle(m, t, SIG_F1));
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F1, cycle(m, t, SIG_F1));
  assertEtat(EtatDiagnostic::CONFIRME, CodeDefaut::F1, cycle(m, t, SIG_F1));
}

void test_acquittement_auto_apres_n_cycles_sans_symptome() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  for (int i = 0; i < N; ++i) cycle(m, t, SIG_F3);
  assertEtat(EtatDiagnostic::CONFIRME, CodeDefaut::F3, cycle(m, t, NORMAL));
  assertEtat(EtatDiagnostic::CONFIRME, CodeDefaut::F3, cycle(m, t, NORMAL));
  assertEtat(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, cycle(m, t, NORMAL));
}

void test_defaut_confirme_conserve_pendant_une_inhibition() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  for (int i = 0; i < N; ++i) cycle(m, t, SIG_F3);
  assertEtat(EtatDiagnostic::INHIBE, CodeDefaut::F3, cycle(m, t, NORMAL, false, true));
}

void test_fonctionnement_sain_ne_donne_aucun_defaut() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  for (int i = 0; i < 100; ++i) assertEtat(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, cycle(m, t, NORMAL));
}

// --- US-B3 : F10 prioritaire ------------------------------------------------

void test_voie_invalide_leve_f10_avant_la_matrice() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  Echantillon e = echantillon();
  e.ts = t;
  e.m(CodeVoie::P_BP) = mesureInvalide();
  const SortieDiagnostic s = m.evaluer(e, vecteur(SIG_F1), true);
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F10, s);
  TEST_ASSERT_TRUE(s.voieEnDefaut == CodeVoie::P_BP);
}

// Porte et dégivrage pilotent F8 et les inhibitions : capteur absent -> F10 (US-B3), jamais
// « porte fermée » ou « pas de dégivrage » supposés.
void test_porte_ou_degivrage_invalide_leve_f10() {
  const CodeVoie voies[] = {CodeVoie::PORTE, CodeVoie::DEGIV};
  for (CodeVoie v : voies) {
    MoteurDiagnostic m(params());
    long t = demarrer(m);
    Echantillon e = echantillon();
    e.ts = t;
    e.m(v) = mesureInvalide();
    const SortieDiagnostic s = m.evaluer(e, vecteur(NORMAL), true);
    assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F10, s);
    TEST_ASSERT_TRUE(s.voieEnDefaut == v);
  }
}

void test_f10_confirme_meme_pendant_le_degivrage() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  SortieDiagnostic s{};
  for (int i = 0; i < N; ++i) {
    Echantillon e = echantillon(false, true);
    e.ts = t;
    t += CYCLE;
    e.m(CodeVoie::T_AMB) = {NAN, Qualite::HORS_PLAGE};
    s = m.evaluer(e, vecteur(NORMAL), true);
  }
  assertEtat(EtatDiagnostic::CONFIRME, CodeDefaut::F10, s);
  TEST_ASSERT_TRUE(s.voieEnDefaut == CodeVoie::T_AMB);
}

void test_humidite_invalide_ne_leve_pas_f10() {
  MoteurDiagnostic m(params());
  long t = demarrer(m);
  Echantillon e = echantillon();
  e.ts = t;
  e.m(CodeVoie::HR_LOC) = mesureInvalide();  // information, pas une voie de diagnostic
  assertEtat(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, m.evaluer(e, vecteur(NORMAL), true));
}

// --- US-B1 : la référence apprise remplace la référence par défaut --------------

void test_reference_apprise_remplace_les_seuils_par_defaut() {
  MoteurDiagnostic m(params());
  // Une armoire dont le fonctionnement sain ressemble à « F3 » vu des seuils de littérature.
  const VecteurGrandeurs sainLocal = vecteur(SIG_F3);
  ReferenceSaine ref = referenceParDefaut();
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) ref.g[i].moyenne = sainLocal.v[i].valeur;
  ref.estParDefaut = false;
  m.definirReference(ref);
  long t = demarrer(m);
  Echantillon e = echantillon();
  e.ts = t;
  assertEtat(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, m.evaluer(e, sainLocal, true));

  // Témoin : sans référence apprise, le même vecteur est vu comme F3.
  MoteurDiagnostic temoin(params());
  demarrer(temoin);
  assertEtat(EtatDiagnostic::SUSPECT, CodeDefaut::F3, temoin.evaluer(e, sainLocal, true));
}


void test_texte_etat_diagnostic() {
  TEST_ASSERT_EQUAL_STRING("AUCUN", texteEtatDiagnostic(EtatDiagnostic::AUCUN));
  TEST_ASSERT_EQUAL_STRING("INHIBE", texteEtatDiagnostic(EtatDiagnostic::INHIBE));
  TEST_ASSERT_EQUAL_STRING("SUSPECT", texteEtatDiagnostic(EtatDiagnostic::SUSPECT));
  TEST_ASSERT_EQUAL_STRING("CONFIRME", texteEtatDiagnostic(EtatDiagnostic::CONFIRME));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_inhibe_pendant_les_5_premieres_minutes_de_marche);
  RUN_TEST(test_inhibe_compresseur_arrete);
  RUN_TEST(test_redemarrage_relance_la_temporisation);
  RUN_TEST(test_inhibe_pendant_degivrage_et_egouttage);
  RUN_TEST(test_porte_ouverte_courte_inhibe_puis_longue_donne_f8);
  RUN_TEST(test_confirme_apres_n_cycles_consecutifs);
  RUN_TEST(test_changement_de_candidat_remet_la_persistance_a_zero);
  RUN_TEST(test_acquittement_auto_apres_n_cycles_sans_symptome);
  RUN_TEST(test_defaut_confirme_conserve_pendant_une_inhibition);
  RUN_TEST(test_fonctionnement_sain_ne_donne_aucun_defaut);
  RUN_TEST(test_voie_invalide_leve_f10_avant_la_matrice);
  RUN_TEST(test_porte_ou_degivrage_invalide_leve_f10);
  RUN_TEST(test_f10_confirme_meme_pendant_le_degivrage);
  RUN_TEST(test_humidite_invalide_ne_leve_pas_f10);
  RUN_TEST(test_reference_apprise_remplace_les_seuils_par_defaut);
  RUN_TEST(test_texte_etat_diagnostic);
  return UNITY_END();
}
