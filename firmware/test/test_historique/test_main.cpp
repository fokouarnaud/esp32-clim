// US-E3 — historique des alarmes et export CSV filtré par date.
#include <unity.h>

#include <string>
#include <vector>

#include "ddf/journal/historique.h"
#include "ddf/journal/journal.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

SortieDiagnostic diag(EtatDiagnostic etat, CodeDefaut d) {
  return SortieDiagnostic{etat, d, 1.0f, CodeVoie::T_REF};
}
const SortieDiagnostic AUCUN = diag(EtatDiagnostic::AUCUN, CodeDefaut::AUCUN);

// --- Historique ---------------------------------------------------------------------

void test_confirmation_ouvre_une_entree_et_disparition_la_ferme() {
  HistoriqueAlarmes h;
  h.traiter(100, diag(EtatDiagnostic::SUSPECT, CodeDefaut::F3));
  TEST_ASSERT_EQUAL_UINT32(0, h.entrees().size());
  h.traiter(400, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3));
  h.traiter(410, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3));
  TEST_ASSERT_EQUAL_UINT32(1, h.entrees().size());
  TEST_ASSERT_EQUAL_INT32(0, h.entrees()[0].fin);
  h.traiter(900, AUCUN);
  const EntreeAlarme e = h.entrees()[0];
  TEST_ASSERT_EQUAL_INT32(400, e.debut);
  TEST_ASSERT_EQUAL_INT32(900, e.fin);
  TEST_ASSERT_TRUE(e.defaut == CodeDefaut::F3);
}

void test_inhibition_ne_ferme_pas_l_alarme_en_cours() {
  HistoriqueAlarmes h;
  h.traiter(400, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3));
  h.traiter(500, diag(EtatDiagnostic::INHIBE, CodeDefaut::F3));
  TEST_ASSERT_EQUAL_INT32(0, h.entrees()[0].fin);
}

void test_changement_de_defaut_ferme_et_ouvre() {
  HistoriqueAlarmes h;
  h.traiter(400, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3));
  h.traiter(800, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F9));
  const std::vector<EntreeAlarme> e = h.entrees();
  TEST_ASSERT_EQUAL_UINT32(2, e.size());
  TEST_ASSERT_EQUAL_INT32(800, e[0].fin);
  TEST_ASSERT_TRUE(e[1].defaut == CodeDefaut::F9);
}

void test_acquittement_horodate() {
  HistoriqueAlarmes h;
  h.traiter(400, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F5));
  h.acquitter(450);
  TEST_ASSERT_TRUE(h.entrees()[0].acquittee);
  TEST_ASSERT_EQUAL_INT32(450, h.entrees()[0].acquitteeLe);
}

void test_tampon_circulaire_garde_les_plus_recentes() {
  HistoriqueAlarmes h(3);
  for (int i = 0; i < 5; ++i) {
    h.traiter(1000L * i, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3));
    h.traiter(1000L * i + 500, AUCUN);
  }
  const std::vector<EntreeAlarme> e = h.entrees();
  TEST_ASSERT_EQUAL_UINT32(3, e.size());
  TEST_ASSERT_EQUAL_INT32(2000, e[0].debut);
  TEST_ASSERT_EQUAL_INT32(4000, e[2].debut);
}

void test_csv_des_alarmes() {
  HistoriqueAlarmes h;
  h.traiter(1795788309L, diag(EtatDiagnostic::CONFIRME, CodeDefaut::F3));
  const std::string c = h.versCsv();
  TEST_ASSERT_EQUAL_STRING(
      "debut;fin;defaut;libelle;acquittee\n2026-11-27T14:05:09Z;;F3;Mauvaise condensation;0\n",
      c.c_str());
}

// --- Export filtré ----------------------------------------------------------------

void test_lire_iso8601_aller_retour() {
  for (long t : {0L, 951868799L, 1795788309L})
    TEST_ASSERT_EQUAL_INT32(t, lireIso8601(formaterIso8601(t)));
}

void test_lire_iso8601_refuse_un_texte_invalide() {
  TEST_ASSERT_EQUAL_INT32(-1, lireIso8601("ts_iso"));
  TEST_ASSERT_EQUAL_INT32(-1, lireIso8601("2026-13-01T00:00:00Z"));
  TEST_ASSERT_EQUAL_INT32(-1, lireIso8601(""));
}

void test_fichiers_entre_deux_dates() {
  // 2025-12-31T23:59:59Z -> 2026-01-02T00:00:00Z
  const std::vector<std::string> f = fichiersEntre(1767225599L, 1767225599L + 86401L);
  TEST_ASSERT_EQUAL_UINT32(3, f.size());
  TEST_ASSERT_EQUAL_STRING("/log/20251231.csv", f[0].c_str());
  TEST_ASSERT_EQUAL_STRING("/log/20260102.csv", f[2].c_str());
  TEST_ASSERT_EQUAL_UINT32(0, fichiersEntre(10, 5).size());
}

void test_ligne_dans_intervalle() {
  const std::string l = "2026-11-27T14:05:09Z;normal;1;...\n";
  TEST_ASSERT_TRUE(ligneDansIntervalle(l, 1795788309L, 1795788309L));
  TEST_ASSERT_FALSE(ligneDansIntervalle(l, 1795788310L, 1795790000L));
  TEST_ASSERT_FALSE(ligneDansIntervalle("# cf-ddf csv v1\n", 0, 2000000000L));
  TEST_ASSERT_FALSE(ligneDansIntervalle("ts_iso;mode;cmp_on\n", 0, 2000000000L));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_confirmation_ouvre_une_entree_et_disparition_la_ferme);
  RUN_TEST(test_inhibition_ne_ferme_pas_l_alarme_en_cours);
  RUN_TEST(test_changement_de_defaut_ferme_et_ouvre);
  RUN_TEST(test_acquittement_horodate);
  RUN_TEST(test_tampon_circulaire_garde_les_plus_recentes);
  RUN_TEST(test_csv_des_alarmes);
  RUN_TEST(test_lire_iso8601_aller_retour);
  RUN_TEST(test_lire_iso8601_refuse_un_texte_invalide);
  RUN_TEST(test_fichiers_entre_deux_dates);
  RUN_TEST(test_ligne_dans_intervalle);
  return UNITY_END();
}
