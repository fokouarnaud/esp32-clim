// US-E1 — configuration réseau locale (AP toujours actif, STA optionnel, reconnexion).
#include <unity.h>

#include <string>

#include "ddf/web/reseau.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Mots de passe factices de test, aucun secret réel.
void test_identifiants_publics_figes() {
  TEST_ASSERT_EQUAL_STRING("CF-DDF", SSID_AP);
  TEST_ASSERT_EQUAL_STRING("cf-ddf", NOM_MDNS);
  TEST_ASSERT_EQUAL_STRING("192.168.4.1", IP_AP);
}

void test_config_valide() {
  TEST_ASSERT_TRUE(validerConfigReseau({"exemple-ap-1", "", ""}) == ErreurReseau::AUCUNE);
  TEST_ASSERT_TRUE(validerConfigReseau({"exemple-ap-1", "Site", "exemple-site"}) == ErreurReseau::AUCUNE);
}

void test_mdp_ap_wpa2_entre_8_et_63_caracteres() {
  TEST_ASSERT_TRUE(validerConfigReseau({"court", "", ""}) == ErreurReseau::MDP_AP_TROP_COURT);
  TEST_ASSERT_TRUE(validerConfigReseau({"", "", ""}) == ErreurReseau::MDP_AP_TROP_COURT);
  TEST_ASSERT_TRUE(validerConfigReseau({std::string(64, 'a'), "", ""}) == ErreurReseau::MDP_AP_TROP_LONG);
  TEST_ASSERT_TRUE(validerConfigReseau({std::string(63, 'a'), "", ""}) == ErreurReseau::AUCUNE);
}

void test_mdp_site_invalide_si_reseau_de_site_configure() {
  TEST_ASSERT_TRUE(validerConfigReseau({"exemple-ap-1", "Site", "court"}) == ErreurReseau::MDP_SITE_INVALIDE);
  TEST_ASSERT_TRUE(validerConfigReseau({"exemple-ap-1", "Site", ""}) == ErreurReseau::AUCUNE);  // réseau ouvert
}

void test_sta_active_seulement_si_reseau_de_site() {
  TEST_ASSERT_FALSE(staActive({"exemple-ap-1", "", ""}));
  TEST_ASSERT_TRUE(staActive({"exemple-ap-1", "Site", "exemple-site"}));
}

void test_reconnexion_avec_attente_croissante_plafonnee() {
  TEST_ASSERT_EQUAL_INT32(5, delaiReconnexionS(0));
  TEST_ASSERT_EQUAL_INT32(10, delaiReconnexionS(1));
  TEST_ASSERT_EQUAL_INT32(20, delaiReconnexionS(2));
  TEST_ASSERT_EQUAL_INT32(300, delaiReconnexionS(10));
  TEST_ASSERT_EQUAL_INT32(300, delaiReconnexionS(1000));
  TEST_ASSERT_EQUAL_INT32(5, delaiReconnexionS(-1));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_identifiants_publics_figes);
  RUN_TEST(test_config_valide);
  RUN_TEST(test_mdp_ap_wpa2_entre_8_et_63_caracteres);
  RUN_TEST(test_mdp_site_invalide_si_reseau_de_site_configure);
  RUN_TEST(test_sta_active_seulement_si_reseau_de_site);
  RUN_TEST(test_reconnexion_avec_attente_croissante_plafonnee);
  return UNITY_END();
}
