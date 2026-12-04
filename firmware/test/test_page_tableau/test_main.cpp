// US-E2 — page du tableau de bord servie par l'ESP32 sur « / » (smartphone, sans internet).
#include <unity.h>

#include <cstring>
#include <string>

#include "ddf/modele/modele.h"
#include "ddf/web/page_tableau.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const std::string page() { return pageTableauDeBord(); }
bool contient(const char* motif) { return page().find(motif) != std::string::npos; }

void test_document_html_en_francais() {
  TEST_ASSERT_EQUAL_INT(0, page().rfind("<!doctype html>", 0));
  TEST_ASSERT_TRUE(contient("<html lang=\"fr\">"));
  TEST_ASSERT_TRUE(contient("name=\"viewport\""));  // lisible sur smartphone
}

void test_temps_reel_websocket_et_repli_http() {
  TEST_ASSERT_TRUE(contient("/ws"));         // flux WebSocket (US-E2, <= 2 s)
  TEST_ASSERT_TRUE(contient("/api/etat"));   // repli si le WebSocket tombe
  TEST_ASSERT_TRUE(contient("/api/depannage"));  // US-E5 : fiche du défaut actif
}

void test_toutes_les_voies_et_grandeurs_affichees() {
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    const std::string attendu = std::string("\"") + codeVoieTexte(static_cast<CodeVoie>(i)) + "\"";
    TEST_ASSERT_TRUE_MESSAGE(page().find(attendu) != std::string::npos, codeVoieTexte(static_cast<CodeVoie>(i)));
  }
  for (const char* g : {"\"TSAT_EV\"", "\"TSAT_CD\"", "\"SH\"", "\"SC\"", "\"APP_CD\"", "\"DT_REF\""})
    TEST_ASSERT_TRUE_MESSAGE(contient(g), g);
}

void test_mesure_invalide_jamais_affichee_zero() {
  TEST_ASSERT_TRUE(contient("invalide"));  // null du JSON -> « invalide » (US-A1 CA4)
}

void test_aucune_ressource_externe() {
  // Le smartphone est sur le point d'accès CF-DDF, sans internet : tout est embarqué.
  TEST_ASSERT_FALSE(contient("http://"));
  TEST_ASSERT_FALSE(contient("https://"));
}

// Une seule unité de température (décision du 04/12/2026) : écarts (surchauffe, sous-
// refroidissement, approche, écart refoulement) en °C comme les températures, jamais en K.
void test_une_seule_unite_de_temperature() {
  TEST_ASSERT_TRUE(contient("\"Surchauffe\",\"°C\""));
  TEST_ASSERT_FALSE(contient("\"K\""));
}

void test_taille_raisonnable_pour_l_esp32() { TEST_ASSERT_TRUE(page().size() < 14000); }

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_document_html_en_francais);
  RUN_TEST(test_temps_reel_websocket_et_repli_http);
  RUN_TEST(test_toutes_les_voies_et_grandeurs_affichees);
  RUN_TEST(test_mesure_invalide_jamais_affichee_zero);
  RUN_TEST(test_aucune_ressource_externe);
  RUN_TEST(test_une_seule_unite_de_temperature);
  RUN_TEST(test_taille_raisonnable_pour_l_esp32);
  return UNITY_END();
}
