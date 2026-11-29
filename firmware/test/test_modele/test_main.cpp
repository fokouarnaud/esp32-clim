// Modèle de données (PRD-4) — US-A1 CA4, US-A3, US-B4, catalogue F1-F10.
#include <unity.h>

#include <cmath>
#include <cstring>

#include "ddf/modele/modele.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// --- Voie -----------------------------------------------------------------

void test_codes_voies_figes_dans_l_ordre_du_prd() {
  TEST_ASSERT_EQUAL_STRING("T_REF", codeVoieTexte(CodeVoie::T_REF));
  TEST_ASSERT_EQUAL_STRING("T_ACO", codeVoieTexte(CodeVoie::T_ACO));
  TEST_ASSERT_EQUAL_STRING("P_BP", codeVoieTexte(CodeVoie::P_BP));
  TEST_ASSERT_EQUAL_STRING("DEGIV", codeVoieTexte(CodeVoie::DEGIV));
  TEST_ASSERT_EQUAL(14, NB_VOIES);
}

void test_voie_par_defaut_porte_son_code_et_une_plage_coherente() {
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    const CodeVoie c = static_cast<CodeVoie>(i);
    const Voie& v = voieParDefaut(c);
    TEST_ASSERT_TRUE(v.code == c);
    TEST_ASSERT_TRUE(v.plageMax > v.plageMin);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, v.gain);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, v.offset);
  }
}

void test_plage_dht11_limitee_a_0_50_degres() {
  const Voie& v = voieParDefaut(CodeVoie::T_ACO);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, v.plageMin);
  TEST_ASSERT_EQUAL_FLOAT(50.0f, v.plageMax);
}

// --- Mesure (US-A1 CA4) ----------------------------------------------------

void test_mesure_dans_la_plage_est_ok_et_etalonnee() {
  Voie v = voieParDefaut(CodeVoie::T_AMB);
  v.gain = 1.01f;
  v.offset = -0.5f;
  const Mesure m = appliquerVoie(v, -18.0f, false);
  TEST_ASSERT_TRUE(m.estValide());
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, -18.0f * 1.01f - 0.5f, m.valeur);
}

void test_defaut_capteur_donne_invalide_et_jamais_zero() {
  const Mesure m = appliquerVoie(voieParDefaut(CodeVoie::T_ASP), -25.0f, true);
  TEST_ASSERT_TRUE(m.qualite == Qualite::INVALIDE);
  TEST_ASSERT_FALSE(m.estValide());
  TEST_ASSERT_TRUE(std::isnan(m.valeur));
}

void test_valeur_hors_plage_donne_hors_plage_et_nan() {
  const Mesure m = appliquerVoie(voieParDefaut(CodeVoie::T_ACO), 60.0f, false);
  TEST_ASSERT_TRUE(m.qualite == Qualite::HORS_PLAGE);
  TEST_ASSERT_TRUE(std::isnan(m.valeur));
}

void test_valeur_brute_nan_donne_invalide() {
  const Mesure m = appliquerVoie(voieParDefaut(CodeVoie::P_HP), NAN, false);
  TEST_ASSERT_TRUE(m.qualite == Qualite::INVALIDE);
}

void test_mesure_invalide_vaut_nan() {
  const Mesure m = mesureInvalide();
  TEST_ASSERT_FALSE(m.estValide());
  TEST_ASSERT_TRUE(std::isnan(m.valeur));
}

// --- Étalonnage deux points (US-A3) -----------------------------------------

void test_etalonnage_deux_points_calcule_gain_et_offset() {
  Voie v = voieParDefaut(CodeVoie::T_LIQ);
  // Sonde qui lit 0,4 dans la glace fondante (0 °C) et 49,6 dans un bain à 50 °C.
  TEST_ASSERT_TRUE(etalonnerDeuxPoints(v, 0.4f, 0.0f, 49.6f, 50.0f));
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.0f, appliquerVoie(v, 0.4f, false).valeur);
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 50.0f, appliquerVoie(v, 49.6f, false).valeur);
}

void test_etalonnage_refuse_deux_points_bruts_identiques() {
  Voie v = voieParDefaut(CodeVoie::T_LIQ);
  TEST_ASSERT_FALSE(etalonnerDeuxPoints(v, 5.0f, 0.0f, 5.0f, 100.0f));
  TEST_ASSERT_EQUAL_FLOAT(1.0f, v.gain);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, v.offset);
}

// --- Catalogue des défauts -------------------------------------------------

void test_catalogue_contient_f1_a_f10_complets() {
  for (int i = 1; i <= 10; ++i) {
    const CodeDefaut c = static_cast<CodeDefaut>(i);
    const Defaut* d = catalogueDefaut(c);
    TEST_ASSERT_NOT_NULL(d);
    TEST_ASSERT_TRUE(d->code == c);
    TEST_ASSERT_TRUE(std::strlen(d->libelle) > 0);
    TEST_ASSERT_TRUE(std::strlen(d->causes) > 0);
    TEST_ASSERT_TRUE(std::strlen(d->consequences) > 0);
    TEST_ASSERT_TRUE(std::strlen(d->actionDepannage) > 0);
  }
  TEST_ASSERT_EQUAL_STRING("F1", catalogueDefaut(CodeDefaut::F1)->codeTexte);
  TEST_ASSERT_EQUAL_STRING("F10", catalogueDefaut(CodeDefaut::F10)->codeTexte);
}

void test_catalogue_aucun_defaut_n_autorise_la_coupure() {
  for (int i = 1; i <= 10; ++i) {
    TEST_ASSERT_FALSE(catalogueDefaut(static_cast<CodeDefaut>(i))->coupureAutorisee);
  }
}

void test_catalogue_aucun_retourne_null() {
  TEST_ASSERT_NULL(catalogueDefaut(CodeDefaut::AUCUN));
  TEST_ASSERT_NULL(catalogueDefaut(CodeDefaut::NB));
}

// --- Paramètres (US-B4) ----------------------------------------------------

void test_parametre_accepte_valeur_dans_les_bornes() {
  Parametre p{"k_sigma", 3.0f, 1.0f, 6.0f, 3.0f};
  TEST_ASSERT_TRUE(modifierParametre(p, 4.5f));
  TEST_ASSERT_EQUAL_FLOAT(4.5f, p.valeur);
}

void test_parametre_refuse_hors_bornes_sans_modifier() {
  Parametre p{"k_sigma", 3.0f, 1.0f, 6.0f, 3.0f};
  TEST_ASSERT_FALSE(modifierParametre(p, 7.0f));
  TEST_ASSERT_FALSE(modifierParametre(p, NAN));
  TEST_ASSERT_EQUAL_FLOAT(3.0f, p.valeur);
}

// --- Echantillon ------------------------------------------------------------

void test_echantillon_accede_aux_voies_par_code() {
  Echantillon e{};
  for (Mesure& m : e.mesures) m = mesureInvalide();
  e.m(CodeVoie::U_SEC) = {221.0f, Qualite::OK};
  const Echantillon& c = e;
  TEST_ASSERT_EQUAL_FLOAT(221.0f, c.m(CodeVoie::U_SEC).valeur);
  TEST_ASSERT_EQUAL_FLOAT(221.0f, e.mesures[static_cast<int>(CodeVoie::U_SEC)].valeur);
  TEST_ASSERT_FALSE(c.m(CodeVoie::T_REF).estValide());
}

// --- Installation -----------------------------------------------------------

void test_installation_par_defaut_est_l_armoire_du_projet() {
  const Installation i = installationParDefaut();
  TEST_ASSERT_EQUAL_STRING("R404A", i.fluide);
  TEST_ASSERT_TRUE(i.regime == Regime::NEGATIF);
  TEST_ASSERT_EQUAL_FLOAT(-18.0f, i.consigneC);
  TEST_ASSERT_TRUE(i.detente == TypeDetente::CAPILLAIRE);
  TEST_ASSERT_TRUE(i.degivrage == TypeDegivrage::ELECTRIQUE);
  TEST_ASSERT_EQUAL_STRING("mono 230 V", i.alimentation);
  TEST_ASSERT_TRUE(std::strlen(i.id) > 0);
  TEST_ASSERT_TRUE(validerInstallation(i) == ErreurInstallation::AUCUNE);
}

// Fluide sans table de saturation embarquée (R448A absent de CoolProp) : refusé.
void test_installation_refuse_un_autre_fluide() {
  Installation i = installationParDefaut();
  i.fluide = "R448A";
  TEST_ASSERT_TRUE(validerInstallation(i) == ErreurInstallation::FLUIDE_NON_SUPPORTE);
}

void test_installation_refuse_une_consigne_incoherente_avec_le_regime() {
  Installation i = installationParDefaut();
  i.consigneC = 4.0f;  // positive alors que le régime est négatif
  TEST_ASSERT_TRUE(validerInstallation(i) == ErreurInstallation::CONSIGNE_INCOHERENTE);
}

void test_installation_refuse_un_detendeur_thermostatique() {
  Installation i = installationParDefaut();
  i.detente = TypeDetente::THERMOSTATIQUE;  // hors périmètre v1 (matrice pour capillaire)
  TEST_ASSERT_TRUE(validerInstallation(i) == ErreurInstallation::DETENTE_NON_SUPPORTEE);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_codes_voies_figes_dans_l_ordre_du_prd);
  RUN_TEST(test_voie_par_defaut_porte_son_code_et_une_plage_coherente);
  RUN_TEST(test_plage_dht11_limitee_a_0_50_degres);
  RUN_TEST(test_mesure_dans_la_plage_est_ok_et_etalonnee);
  RUN_TEST(test_defaut_capteur_donne_invalide_et_jamais_zero);
  RUN_TEST(test_valeur_hors_plage_donne_hors_plage_et_nan);
  RUN_TEST(test_valeur_brute_nan_donne_invalide);
  RUN_TEST(test_mesure_invalide_vaut_nan);
  RUN_TEST(test_etalonnage_deux_points_calcule_gain_et_offset);
  RUN_TEST(test_etalonnage_refuse_deux_points_bruts_identiques);
  RUN_TEST(test_catalogue_contient_f1_a_f10_complets);
  RUN_TEST(test_catalogue_aucun_defaut_n_autorise_la_coupure);
  RUN_TEST(test_catalogue_aucun_retourne_null);
  RUN_TEST(test_parametre_accepte_valeur_dans_les_bornes);
  RUN_TEST(test_parametre_refuse_hors_bornes_sans_modifier);
  RUN_TEST(test_echantillon_accede_aux_voies_par_code);
  RUN_TEST(test_installation_par_defaut_est_l_armoire_du_projet);
  RUN_TEST(test_installation_refuse_un_autre_fluide);
  RUN_TEST(test_installation_refuse_une_consigne_incoherente_avec_le_regime);
  RUN_TEST(test_installation_refuse_un_detendeur_thermostatique);
  return UNITY_END();
}
