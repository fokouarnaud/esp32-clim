// US-E1 — portail captif : le téléphone qui rejoint « CF-DDF » ouvre seul le tableau de bord.
#include <unity.h>

#include <string>

#include "ddf/web/portail.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const std::string PAGE = "http://192.168.4.1/";

void test_sondes_de_connexion_des_telephones_redirigees() {
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("connectivitycheck.gstatic.com", "/generate_204").c_str());
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("clients3.google.com", "/generate_204").c_str());
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("captive.apple.com", "/hotspot-detect.html").c_str());
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("www.msftconnecttest.com", "/connecttest.txt").c_str());
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("detectportal.firefox.com", "/success.txt").c_str());
}

void test_sonde_meme_adressee_a_l_ip_redirigee() {
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("192.168.4.1", "/generate_204").c_str());
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("192.168.4.1", "/hotspot-detect.html").c_str());
}

void test_tout_autre_nom_de_domaine_redirige() {
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("www.google.com", "/").c_str());
  TEST_ASSERT_EQUAL_STRING(PAGE.c_str(), redirectionPortail("cfddf", "/api/etat").c_str());
}

void test_acces_direct_au_tableau_de_bord_jamais_redirige() {
  TEST_ASSERT_TRUE(redirectionPortail("192.168.4.1", "/").empty());
  TEST_ASSERT_TRUE(redirectionPortail("192.168.4.1", "/api/etat").empty());
  TEST_ASSERT_TRUE(redirectionPortail("192.168.4.1:80", "/ws").empty());
  TEST_ASSERT_TRUE(redirectionPortail("cf-ddf.local", "/").empty());
  TEST_ASSERT_TRUE(redirectionPortail("CF-DDF.LOCAL:80", "/api/depannage").empty());
  TEST_ASSERT_TRUE(redirectionPortail("cf-ddf", "/").empty());
}

void test_acces_par_le_wifi_du_site_jamais_redirige() {
  // Adresse STA attribuée par le routeur du site : on n'est pas sur le point d'accès.
  TEST_ASSERT_TRUE(redirectionPortail("192.168.1.50", "/").empty());
  TEST_ASSERT_TRUE(redirectionPortail("10.0.0.7:80", "/api/etat").empty());
}

void test_requete_sans_hote_non_redirigee() { TEST_ASSERT_TRUE(redirectionPortail("", "/").empty()); }

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_sondes_de_connexion_des_telephones_redirigees);
  RUN_TEST(test_sonde_meme_adressee_a_l_ip_redirigee);
  RUN_TEST(test_tout_autre_nom_de_domaine_redirige);
  RUN_TEST(test_acces_direct_au_tableau_de_bord_jamais_redirige);
  RUN_TEST(test_acces_par_le_wifi_du_site_jamais_redirige);
  RUN_TEST(test_requete_sans_hote_non_redirigee);
  return UNITY_END();
}
