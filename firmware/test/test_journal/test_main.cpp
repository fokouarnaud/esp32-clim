// US-F1 (format CSV, horodatage, fichier du jour) et US-F2 (étiquetage).
#include <unity.h>

#include <cmath>
#include <string>
#include <vector>

#include "ddf/journal/journal.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Epochs de référence calculées avec Python calendar.timegm.
void test_iso8601_utc() {
  TEST_ASSERT_EQUAL_STRING("2026-11-27T14:05:09Z", formaterIso8601(1795788309L).c_str());
  TEST_ASSERT_EQUAL_STRING("2000-02-29T23:59:59Z", formaterIso8601(951868799L).c_str());
  TEST_ASSERT_EQUAL_STRING("1970-01-01T00:00:00Z", formaterIso8601(0L).c_str());
}

void test_un_fichier_par_jour_utc() {
  TEST_ASSERT_EQUAL_STRING("/log/20251231.csv", nomFichierJour(1767225599L).c_str());
  TEST_ASSERT_EQUAL_STRING("/log/20260101.csv", nomFichierJour(1767225600L).c_str());
}

std::vector<std::string> champs(const std::string& ligne) {
  std::vector<std::string> out(1);
  for (char c : ligne) {
    if (c == '\n') break;
    if (c == ';') out.emplace_back();
    else out.back().push_back(c);
  }
  return out;
}

// CA1 : en-tête versionné + colonnes exactes du PRD-4.
void test_en_tete_versionne_et_colonnes_du_prd() {
  const std::string h = enTeteCsv();
  const std::size_t nl = h.find('\n');
  TEST_ASSERT_EQUAL_STRING("# cf-ddf csv v1", h.substr(0, nl).c_str());
  TEST_ASSERT_EQUAL_STRING(
      "ts_iso;mode;cmp_on;T_REF;T_LIQ;T_EVI;T_ASP;T_AMB;T_ACO;HR_LOC;P_HP;P_BP;I_CMP;I_VEV;"
      "U_SEC;PORTE;DEGIV;TSAT_EV;TSAT_CD;SH;SC;APP_CD;DT_REF;defaut_actif;etiquette;"
      "qualite_flags\n",
      h.substr(nl + 1).c_str());
}

Echantillon echantillon() {
  Echantillon e{};
  e.ts = 1795788309L;
  for (std::size_t i = 0; i < NB_VOIES; ++i) e.mesures[i] = {static_cast<float>(i) + 0.25f, Qualite::OK};
  e.m(CodeVoie::PORTE) = {1.0f, Qualite::OK};
  e.m(CodeVoie::DEGIV) = {0.0f, Qualite::OK};
  return e;
}

GrandeursDerivees derivees() {
  return GrandeursDerivees{{-28.5f, Qualite::OK}, {40.0f, Qualite::OK}, {7.25f, Qualite::OK},
                           {4.0f, Qualite::OK},   {11.0f, Qualite::OK}, {45.5f, Qualite::OK},
                           {1.1f, Qualite::OK}};
}

void test_ligne_a_autant_de_champs_que_l_en_tete() {
  const std::string l = ligneCsv(echantillon(), ModeEchantillon::NORMAL, true, derivees(),
                                 CodeDefaut::AUCUN, "");
  TEST_ASSERT_EQUAL_UINT32(champs(enTeteCsv().substr(enTeteCsv().find('\n') + 1)).size(),
                           champs(l).size());
  TEST_ASSERT_EQUAL_CHAR('\n', l.back());
}

void test_ligne_contenu_et_format_des_nombres() {
  const std::vector<std::string> c = champs(ligneCsv(echantillon(), ModeEchantillon::DEGIVRAGE,
                                                     true, derivees(), CodeDefaut::F3, "F3"));
  TEST_ASSERT_EQUAL_STRING("2026-11-27T14:05:09Z", c[0].c_str());
  TEST_ASSERT_EQUAL_STRING("degivrage", c[1].c_str());
  TEST_ASSERT_EQUAL_STRING("1", c[2].c_str());
  TEST_ASSERT_EQUAL_STRING("0.25", c[3].c_str());   // T_REF, décimale '.'
  TEST_ASSERT_EQUAL_STRING("1", c[15].c_str());     // PORTE entière
  TEST_ASSERT_EQUAL_STRING("0", c[16].c_str());     // DEGIV entière
  TEST_ASSERT_EQUAL_STRING("-28.50", c[17].c_str());  // TSAT_EV
  TEST_ASSERT_EQUAL_STRING("7.25", c[19].c_str());  // SH
  TEST_ASSERT_EQUAL_STRING("F3", c[23].c_str());
  TEST_ASSERT_EQUAL_STRING("F3", c[24].c_str());
  TEST_ASSERT_EQUAL_STRING("OOOOOOOOOOOOOO", c[25].c_str());
}

// Une mesure non OK s'écrit vide, jamais 0, et apparaît dans qualite_flags.
void test_mesure_invalide_donne_champ_vide_et_drapeau() {
  Echantillon e = echantillon();
  e.m(CodeVoie::T_LIQ) = mesureInvalide();
  e.m(CodeVoie::T_ACO) = {NAN, Qualite::HORS_PLAGE};
  GrandeursDerivees g = derivees();
  g.sousRefroid = mesureInvalide();
  const std::vector<std::string> c =
      champs(ligneCsv(e, ModeEchantillon::NORMAL, false, g, CodeDefaut::AUCUN, ""));
  TEST_ASSERT_EQUAL_STRING("", c[4].c_str());   // T_LIQ
  TEST_ASSERT_EQUAL_STRING("", c[8].c_str());   // T_ACO
  TEST_ASSERT_EQUAL_STRING("", c[20].c_str());  // SC
  TEST_ASSERT_EQUAL_STRING("", c[23].c_str());  // aucun défaut
  TEST_ASSERT_EQUAL_STRING("0", c[2].c_str());
  TEST_ASSERT_EQUAL_STRING("OIOOOHOOOOOOOO", c[25].c_str());
}

void test_etiquette_nettoyee_des_separateurs() {
  const std::vector<std::string> c = champs(ligneCsv(echantillon(), ModeEchantillon::NORMAL, true,
                                                     derivees(), CodeDefaut::AUCUN, "a;b\nc"));
  TEST_ASSERT_EQUAL_UINT32(26, c.size());
  TEST_ASSERT_EQUAL_STRING("a_b_c", c[24].c_str());
}

void test_modes_textes() {
  TEST_ASSERT_EQUAL_STRING("normal", modeTexte(ModeEchantillon::NORMAL));
  TEST_ASSERT_EQUAL_STRING("demarrage", modeTexte(ModeEchantillon::DEMARRAGE));
  TEST_ASSERT_EQUAL_STRING("porte", modeTexte(ModeEchantillon::PORTE));
  TEST_ASSERT_EQUAL_STRING("bypass", modeTexte(ModeEchantillon::BYPASS));
  TEST_ASSERT_EQUAL_STRING("apprentissage", modeTexte(ModeEchantillon::APPRENTISSAGE));
}

// --- US-F2 : étiquetage ------------------------------------------------------

void test_classes_d_etiquette_admises() {
  TEST_ASSERT_TRUE(GestionEtiquettes::classeValide("normal"));
  TEST_ASSERT_TRUE(GestionEtiquettes::classeValide("degivrage"));
  TEST_ASSERT_TRUE(GestionEtiquettes::classeValide("maintenance"));
  TEST_ASSERT_TRUE(GestionEtiquettes::classeValide("F1"));
  TEST_ASSERT_TRUE(GestionEtiquettes::classeValide("F10"));
  TEST_ASSERT_FALSE(GestionEtiquettes::classeValide("F11"));
  TEST_ASSERT_FALSE(GestionEtiquettes::classeValide("panne"));
  TEST_ASSERT_FALSE(GestionEtiquettes::classeValide(""));
}

void test_etiquette_active_entre_debut_et_fin() {
  GestionEtiquettes g;
  TEST_ASSERT_EQUAL_STRING("", g.etiquetteActive().c_str());
  TEST_ASSERT_TRUE(g.demarrer(100, "F5", "fokou"));
  TEST_ASSERT_EQUAL_STRING("F5", g.etiquetteActive().c_str());
  TEST_ASSERT_TRUE(g.terminer(700));
  TEST_ASSERT_EQUAL_STRING("", g.etiquetteActive().c_str());
  TEST_ASSERT_EQUAL_INT32(100, g.debut());
  TEST_ASSERT_EQUAL_INT32(700, g.fin());
}

void test_etiquette_refusee_si_classe_invalide_ou_deja_ouverte() {
  GestionEtiquettes g;
  TEST_ASSERT_FALSE(g.demarrer(100, "panne", "fokou"));
  TEST_ASSERT_TRUE(g.demarrer(100, "F3", "fokou"));
  TEST_ASSERT_FALSE(g.demarrer(200, "F5", "fokou"));
  TEST_ASSERT_EQUAL_STRING("F3", g.etiquetteActive().c_str());
}

void test_terminer_refuse_sans_etiquette_ou_avant_le_debut() {
  GestionEtiquettes g;
  TEST_ASSERT_FALSE(g.terminer(100));
  g.demarrer(500, "normal", "fokou");
  TEST_ASSERT_FALSE(g.terminer(400));
  TEST_ASSERT_EQUAL_STRING("normal", g.etiquetteActive().c_str());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_iso8601_utc);
  RUN_TEST(test_un_fichier_par_jour_utc);
  RUN_TEST(test_en_tete_versionne_et_colonnes_du_prd);
  RUN_TEST(test_ligne_a_autant_de_champs_que_l_en_tete);
  RUN_TEST(test_ligne_contenu_et_format_des_nombres);
  RUN_TEST(test_mesure_invalide_donne_champ_vide_et_drapeau);
  RUN_TEST(test_etiquette_nettoyee_des_separateurs);
  RUN_TEST(test_modes_textes);
  RUN_TEST(test_classes_d_etiquette_admises);
  RUN_TEST(test_etiquette_active_entre_debut_et_fin);
  RUN_TEST(test_etiquette_refusee_si_classe_invalide_ou_deja_ouverte);
  RUN_TEST(test_terminer_refuse_sans_etiquette_ou_avant_le_debut);
  return UNITY_END();
}
