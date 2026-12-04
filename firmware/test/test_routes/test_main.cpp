// US-E1/E2/E3/E4 — routes, contrôle d'accès, paramètres de requête, cadence WebSocket.
#include <unity.h>

#include <initializer_list>

#include "ddf/web/routes.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

void test_routes_de_lecture_libres() {
  for (const char* c : {"/", "/api/etat", "/api/alarmes", "/api/export", "/api/depannage"}) {
    const Route* r = trouverRoute(Methode::GET, c);
    TEST_ASSERT_NOT_NULL_MESSAGE(r, c);
    TEST_ASSERT_TRUE(r->action == ActionWeb::LIRE);
    TEST_ASSERT_EQUAL_INT(200, controlerAcces(Methode::GET, c, false, Role::LECTEUR));
  }
}

void test_connexion_accessible_sans_session() {
  TEST_ASSERT_EQUAL_INT(200, controlerAcces(Methode::POST, "/api/login", false, Role::LECTEUR));
}

void test_routes_d_ecriture_protegees() {
  struct { const char* chemin; ActionWeb action; } ecritures[] = {
      {"/api/parametres", ActionWeb::MODIFIER_PARAMETRE}, {"/api/etiquette", ActionWeb::ETIQUETER},
      {"/api/bypass", ActionWeb::BYPASS},                 {"/api/apprentissage", ActionWeb::APPRENTISSAGE},
      {"/api/etalonnage", ActionWeb::ETALONNER},          {"/api/acquitter", ActionWeb::ACQUITTER},
      {"/api/contacts", ActionWeb::GERER_CONTACTS},     {"/api/rearmer", ActionWeb::REARMER}};
  for (const auto& e : ecritures) {
    const Route* r = trouverRoute(Methode::POST, e.chemin);
    TEST_ASSERT_NOT_NULL_MESSAGE(r, e.chemin);
    TEST_ASSERT_TRUE(r->action == e.action);
    TEST_ASSERT_EQUAL_INT(401, controlerAcces(Methode::POST, e.chemin, false, Role::ADMIN));
    TEST_ASSERT_EQUAL_INT(403, controlerAcces(Methode::POST, e.chemin, true, Role::LECTEUR));
    TEST_ASSERT_EQUAL_INT(200, controlerAcces(Methode::POST, e.chemin, true, Role::ADMIN));
  }
}

void test_chemin_inconnu_404_et_mauvaise_methode_405() {
  TEST_ASSERT_EQUAL_INT(404, controlerAcces(Methode::GET, "/admin.php", true, Role::ADMIN));
  TEST_ASSERT_EQUAL_INT(405, controlerAcces(Methode::GET, "/api/bypass", true, Role::ADMIN));
  TEST_ASSERT_EQUAL_INT(405, controlerAcces(Methode::POST, "/api/etat", true, Role::ADMIN));
  bool methodeConnue = false;
  TEST_ASSERT_NULL(trouverRoute(Methode::GET, "/api/bypass", &methodeConnue));
  TEST_ASSERT_TRUE(methodeConnue);
}

void test_parametres_de_requete_pour_l_export() {
  long debut = 0, fin = 0;
  TEST_ASSERT_TRUE(lireEntierRequete("debut=1767225600&fin=1767312000", "debut", debut));
  TEST_ASSERT_TRUE(lireEntierRequete("debut=1767225600&fin=1767312000", "fin", fin));
  TEST_ASSERT_EQUAL_INT32(1767225600L, debut);
  TEST_ASSERT_EQUAL_INT32(1767312000L, fin);
  TEST_ASSERT_FALSE(lireEntierRequete("debut=abc", "debut", debut));
  TEST_ASSERT_FALSE(lireEntierRequete("xdebut=5", "debut", debut));
  TEST_ASSERT_FALSE(lireEntierRequete("", "fin", fin));
}

// US-E2 : <= 2 s ; ici au plus une diffusion par seconde, immédiate sur changement d'état.
void test_cadence_websocket() {
  DiffuseurWebSocket d(1000);
  TEST_ASSERT_TRUE(d.doitDiffuser(0, false));
  TEST_ASSERT_FALSE(d.doitDiffuser(500, false));
  TEST_ASSERT_TRUE(d.doitDiffuser(700, true));  // changement d'état : tout de suite
  TEST_ASSERT_FALSE(d.doitDiffuser(1600, false));
  TEST_ASSERT_TRUE(d.doitDiffuser(1700, false));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_routes_de_lecture_libres);
  RUN_TEST(test_connexion_accessible_sans_session);
  RUN_TEST(test_routes_d_ecriture_protegees);
  RUN_TEST(test_chemin_inconnu_404_et_mauvaise_methode_405);
  RUN_TEST(test_parametres_de_requete_pour_l_export);
  RUN_TEST(test_cadence_websocket);
  return UNITY_END();
}
