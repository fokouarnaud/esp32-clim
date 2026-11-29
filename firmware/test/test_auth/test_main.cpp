// US-E4 — autorisations web et mots de passe hachés.
#include <unity.h>

#include <string>

#include "ddf/web/auth.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const ActionWeb ECRITURES[] = {ActionWeb::MODIFIER_PARAMETRE, ActionWeb::ETIQUETER,
                               ActionWeb::BYPASS,             ActionWeb::APPRENTISSAGE,
                               ActionWeb::ETALONNER,          ActionWeb::ACQUITTER,
                               ActionWeb::GERER_CONTACTS};

// --- Autorisations ------------------------------------------------------------

void test_lecture_libre_sans_session() {
  TEST_ASSERT_TRUE(autoriser(Role::LECTEUR, ActionWeb::LIRE));
  TEST_ASSERT_EQUAL_INT(200, codeHttp(false, Role::LECTEUR, ActionWeb::LIRE));
}

void test_ecriture_sans_session_renvoie_401() {
  for (ActionWeb a : ECRITURES) TEST_ASSERT_EQUAL_INT(401, codeHttp(false, Role::ADMIN, a));
}

void test_lecteur_connecte_ne_peut_pas_ecrire_403() {
  for (ActionWeb a : ECRITURES) {
    TEST_ASSERT_FALSE(autoriser(Role::LECTEUR, a));
    TEST_ASSERT_EQUAL_INT(403, codeHttp(true, Role::LECTEUR, a));
  }
}

void test_admin_connecte_peut_tout_faire() {
  for (ActionWeb a : ECRITURES) TEST_ASSERT_EQUAL_INT(200, codeHttp(true, Role::ADMIN, a));
}

// --- SHA-256 : vecteurs NIST FIPS 180-2 ------------------------------------------

void test_sha256_chaine_vide() {
  TEST_ASSERT_EQUAL_STRING("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                           sha256Hex("").c_str());
}

void test_sha256_abc() {
  TEST_ASSERT_EQUAL_STRING("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
                           sha256Hex("abc").c_str());
}

void test_sha256_message_sur_deux_blocs() {
  TEST_ASSERT_EQUAL_STRING(
      "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
      sha256Hex("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq").c_str());
}

void test_sha256_message_long() {  // référence : Python hashlib
  TEST_ASSERT_EQUAL_STRING("41edece42d63e8d9bf515a9ba6932e1c20cbc9f5a5d134645adb5db1b9737ea3",
                           sha256Hex(std::string(1000, 'a')).c_str());
}

// --- Mots de passe ---------------------------------------------------------------

void test_hachage_sale_itere_conforme_a_la_reference() {  // référence : Python hashlib
  TEST_ASSERT_EQUAL_STRING("f5d7a42f6019534898ac978b7a0db5ff8ba4baf10278517e05568b229b6e0982",
                           hacherMotDePasse("motdepasse-test", "sel123").c_str());
}

void test_meme_mot_de_passe_sel_different_hash_different() {
  TEST_ASSERT_TRUE(hacherMotDePasse("motdepasse-test", "selA") !=
                   hacherMotDePasse("motdepasse-test", "selB"));
}

void test_verification_du_mot_de_passe() {
  Utilisateur u{"admin", Role::ADMIN, "sel123", hacherMotDePasse("motdepasse-test", "sel123")};
  TEST_ASSERT_TRUE(verifierMotDePasse(u, "motdepasse-test"));
  TEST_ASSERT_FALSE(verifierMotDePasse(u, "motdepasse-tesT"));
  TEST_ASSERT_FALSE(verifierMotDePasse(u, ""));
}

void test_changement_refuse_mot_de_passe_trop_court() {
  Utilisateur u{"admin", Role::ADMIN, "sel123", hacherMotDePasse("motdepasse-test", "sel123")};
  TEST_ASSERT_FALSE(changerMotDePasse(u, "court", "selNeuf"));
  TEST_ASSERT_TRUE(verifierMotDePasse(u, "motdepasse-test"));
}

void test_changement_accepte_et_ancien_mot_de_passe_invalide() {
  Utilisateur u{"admin", Role::ADMIN, "sel123", hacherMotDePasse("motdepasse-test", "sel123")};
  TEST_ASSERT_TRUE(changerMotDePasse(u, "nouveau-mdp-2026", "selNeuf"));
  TEST_ASSERT_EQUAL_STRING("selNeuf", u.sel.c_str());
  TEST_ASSERT_TRUE(verifierMotDePasse(u, "nouveau-mdp-2026"));
  TEST_ASSERT_FALSE(verifierMotDePasse(u, "motdepasse-test"));
  TEST_ASSERT_TRUE(u.hashMdp.find("nouveau") == std::string::npos);  // jamais en clair
}


// Session web : correspondance exacte du cookie (US-E4).
void test_cookie_session_exact() {
  TEST_ASSERT_TRUE(cookieSessionValide("cfddf=a1b2c3", "cfddf", "a1b2c3"));
  TEST_ASSERT_TRUE(cookieSessionValide("lang=fr; cfddf=a1b2c3; x=1", "cfddf", "a1b2c3"));
  TEST_ASSERT_FALSE(cookieSessionValide("cfddf=a1b2c3ff", "cfddf", "a1b2c3"));   // jeton plus long
  TEST_ASSERT_FALSE(cookieSessionValide("cfddf=a1b2", "cfddf", "a1b2c3"));       // tronqué
  TEST_ASSERT_FALSE(cookieSessionValide("xcfddf=a1b2c3", "cfddf", "a1b2c3"));    // autre cookie
  TEST_ASSERT_FALSE(cookieSessionValide("autre=cfddf=a1b2c3", "cfddf", "a1b2c3"));
  TEST_ASSERT_FALSE(cookieSessionValide("cfddf=", "cfddf", ""));                 // pas de session
  TEST_ASSERT_FALSE(cookieSessionValide("", "cfddf", "a1b2c3"));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_lecture_libre_sans_session);
  RUN_TEST(test_ecriture_sans_session_renvoie_401);
  RUN_TEST(test_lecteur_connecte_ne_peut_pas_ecrire_403);
  RUN_TEST(test_admin_connecte_peut_tout_faire);
  RUN_TEST(test_sha256_chaine_vide);
  RUN_TEST(test_sha256_abc);
  RUN_TEST(test_sha256_message_sur_deux_blocs);
  RUN_TEST(test_sha256_message_long);
  RUN_TEST(test_hachage_sale_itere_conforme_a_la_reference);
  RUN_TEST(test_meme_mot_de_passe_sel_different_hash_different);
  RUN_TEST(test_verification_du_mot_de_passe);
  RUN_TEST(test_changement_refuse_mot_de_passe_trop_court);
  RUN_TEST(test_changement_accepte_et_ancien_mot_de_passe_invalide);
  RUN_TEST(test_cookie_session_exact);
  return UNITY_END();
}
