// US-D1 — alertes SMS / appels sans internet.
#include <unity.h>

#include <cmath>
#include <string>
#include <vector>

#include "ddf/alertes/alertes.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Numéros factices (format camerounais), jamais de vrais numéros dans le dépôt.
std::vector<Contact> troisContacts() {
  return {
      {"Technicien B", "+237600000002", 2, true},
      {"Technicien A", "+237600000001", 1, true},
      {"Encadreur", "+237600000003", 3, true},
  };
}

bool asciiImprimable(const std::string& s) {
  for (unsigned char c : s)
    if (c < 0x20 || c > 0x7E) return false;
  return true;
}

// --- CA1 : contenu du SMS --------------------------------------------------

void test_sms_contient_installation_defaut_temperature_action() {
  const std::string s = formaterSms("CF-01", CodeDefaut::F5, {-12.5f, Qualite::OK});
  TEST_ASSERT_TRUE(s.find("CF-01") != std::string::npos);
  TEST_ASSERT_TRUE(s.find("F5") != std::string::npos);
  TEST_ASSERT_TRUE(s.find("-12.5") != std::string::npos);
  TEST_ASSERT_TRUE(s.find("ventil") != std::string::npos || s.find("Ventil") != std::string::npos);
}

void test_sms_tient_dans_160_caracteres_ascii_pour_tous_les_defauts() {
  for (int i = 1; i <= 10; ++i) {
    const std::string s =
        formaterSms("ARMOIRE-NEGATIVE-01", static_cast<CodeDefaut>(i), {-18.0f, Qualite::OK});
    TEST_ASSERT_TRUE(s.size() > 20);
    TEST_ASSERT_TRUE(s.size() <= SMS_LONGUEUR_MAX);
    TEST_ASSERT_TRUE(asciiImprimable(s));
  }
}

void test_sms_temperature_invalide_affiche_point_d_interrogation() {
  const std::string s = formaterSms("CF-01", CodeDefaut::F10, mesureInvalide());
  TEST_ASSERT_TRUE(s.find("T=?") != std::string::npos);
  TEST_ASSERT_TRUE(s.find("nan") == std::string::npos);
}

void test_sms_fin_de_defaut() {
  const std::string s = formaterSmsFin("CF-01", CodeDefaut::F3);
  TEST_ASSERT_TRUE(s.find("F3") != std::string::npos);
  TEST_ASSERT_TRUE(s.find("FIN") != std::string::npos);
  TEST_ASSERT_TRUE(s.size() <= SMS_LONGUEUR_MAX);
}

// --- CA4 : acquittement ----------------------------------------------------

void test_reponse_ok_acquitte_quelle_que_soit_la_casse() {
  TEST_ASSERT_TRUE(estAcquittementSms("OK"));
  TEST_ASSERT_TRUE(estAcquittementSms("  ok\r\n"));
  TEST_ASSERT_TRUE(estAcquittementSms("Ok"));
}

void test_autre_reponse_n_acquitte_pas() {
  TEST_ASSERT_FALSE(estAcquittementSms("OKAY"));
  TEST_ASSERT_FALSE(estAcquittementSms("non"));
  TEST_ASSERT_FALSE(estAcquittementSms(""));
  TEST_ASSERT_FALSE(estAcquittementSms(nullptr));
}

// --- Contacts ------------------------------------------------------------------

void test_contacts_tries_par_rang_inactifs_ignores_trois_maximum() {
  GestionNotifications g;
  std::vector<Contact> c = troisContacts();
  c.push_back({"Inactif", "+237600000009", 0, false});
  c.push_back({"Quatrieme", "+237600000004", 4, true});
  g.definirContacts(c);
  TEST_ASSERT_EQUAL_UINT32(3, g.contacts().size());
  TEST_ASSERT_EQUAL_STRING("Technicien A", g.contacts()[0].nom.c_str());
  TEST_ASSERT_EQUAL_STRING("Encadreur", g.contacts()[2].nom.c_str());
}

// --- CA1-CA3 : escalade et anti-spam -------------------------------------------

struct Attendu {
  Canal canal;
  std::size_t contact;
  TypeMessage type;
};

void assertActions(const std::vector<ActionNotification>& a, std::initializer_list<Attendu> att) {
  TEST_ASSERT_EQUAL_UINT32(att.size(), a.size());
  std::size_t k = 0;
  for (const Attendu& x : att) {
    TEST_ASSERT_TRUE(a[k].canal == x.canal);
    TEST_ASSERT_EQUAL_UINT32(x.contact, a[k].contact);
    TEST_ASSERT_TRUE(a[k].type == x.type);
    ++k;
  }
}

GestionNotifications gestion() {
  GestionNotifications g;
  g.definirContacts(troisContacts());
  return g;
}

void test_defaut_confirme_envoie_un_sms_immediat_au_premier_contact() {
  GestionNotifications g = gestion();
  const std::vector<ActionNotification> a = g.traiter(1000, CodeDefaut::F3);
  assertActions(a, {{Canal::SMS, 0, TypeMessage::DEFAUT}});
  TEST_ASSERT_TRUE(a[0].defaut == CodeDefaut::F3);
}

void test_meme_defaut_ne_renvoie_rien_avant_le_delai_d_appel() {
  GestionNotifications g = gestion();
  g.traiter(1000, CodeDefaut::F3);
  for (long t = 1010; t < 1600; t += 10) TEST_ASSERT_TRUE(g.traiter(t, CodeDefaut::F3).empty());
}

void test_escalade_appel_puis_contact_suivant() {
  GestionNotifications g = gestion();
  g.traiter(1000, CodeDefaut::F3);
  assertActions(g.traiter(1600, CodeDefaut::F3),
                {{Canal::APPEL, 0, TypeMessage::DEFAUT}, {Canal::SMS, 1, TypeMessage::DEFAUT}});
  assertActions(g.traiter(2200, CodeDefaut::F3),
                {{Canal::APPEL, 1, TypeMessage::DEFAUT}, {Canal::SMS, 2, TypeMessage::DEFAUT}});
  assertActions(g.traiter(2800, CodeDefaut::F3), {{Canal::APPEL, 2, TypeMessage::DEFAUT}});
  TEST_ASSERT_TRUE(g.traiter(3400, CodeDefaut::F3).empty());
}

void test_rappel_au_plus_toutes_les_60_minutes_apres_escalade() {
  GestionNotifications g = gestion();
  g.traiter(1000, CodeDefaut::F3);
  g.traiter(1600, CodeDefaut::F3);
  g.traiter(2200, CodeDefaut::F3);
  g.traiter(2800, CodeDefaut::F3);
  TEST_ASSERT_TRUE(g.traiter(4590, CodeDefaut::F3).empty());
  assertActions(g.traiter(4600, CodeDefaut::F3), {{Canal::SMS, 0, TypeMessage::RAPPEL}});
  TEST_ASSERT_TRUE(g.traiter(5000, CodeDefaut::F3).empty());
  assertActions(g.traiter(8200, CodeDefaut::F3), {{Canal::SMS, 0, TypeMessage::RAPPEL}});
}

void test_acquittement_arrete_escalade_et_rappels() {
  GestionNotifications g = gestion();
  g.traiter(1000, CodeDefaut::F3);
  g.acquitter();
  for (long t = 1010; t < 20000; t += 10) TEST_ASSERT_TRUE(g.traiter(t, CodeDefaut::F3).empty());
}

void test_fin_de_defaut_envoie_un_sms_de_fin_unique() {
  GestionNotifications g = gestion();
  g.traiter(1000, CodeDefaut::F3);
  assertActions(g.traiter(1200, CodeDefaut::AUCUN), {{Canal::SMS, 0, TypeMessage::FIN}});
  TEST_ASSERT_TRUE(g.traiter(1210, CodeDefaut::AUCUN).empty());
}

void test_nouveau_defaut_est_un_changement_d_etat_et_relance_l_alerte() {
  GestionNotifications g = gestion();
  g.traiter(1000, CodeDefaut::F3);
  g.acquitter();
  const std::vector<ActionNotification> a = g.traiter(1100, CodeDefaut::F9);
  assertActions(a, {{Canal::SMS, 0, TypeMessage::DEFAUT}});
  TEST_ASSERT_TRUE(a[0].defaut == CodeDefaut::F9);
}

void test_sans_contact_aucune_action() {
  GestionNotifications g;
  TEST_ASSERT_TRUE(g.traiter(1000, CodeDefaut::F3).empty());
  TEST_ASSERT_TRUE(g.traiter(5000, CodeDefaut::F3).empty());
}


// Préparation des envois GSM (ex-logique de main_real.cpp).
void test_preparer_envois_sms_appel_fin_et_index_invalide() {
  std::vector<Contact> cs = {{"A", "+000000001", 1, true}, {"B", "+000000002", 2, true}};
  std::vector<ActionNotification> a = {
      {Canal::SMS, 0, TypeMessage::DEFAUT, CodeDefaut::F3},
      {Canal::APPEL, 1, TypeMessage::DEFAUT, CodeDefaut::F3},
      {Canal::SMS, 1, TypeMessage::FIN, CodeDefaut::F3},
      {Canal::SMS, 7, TypeMessage::DEFAUT, CodeDefaut::F3},  // contact inexistant : ignoré
  };
  const Mesure t{-17.5f, Qualite::OK};
  const std::vector<EnvoiGsm> e = preparerEnvois(a, cs, "ARMOIRE", t);
  TEST_ASSERT_EQUAL_UINT32(3, e.size());
  TEST_ASSERT_EQUAL_STRING("+000000001", e[0].numero.c_str());
  TEST_ASSERT_FALSE(e[0].appel);
  TEST_ASSERT_EQUAL_STRING(formaterSms("ARMOIRE", CodeDefaut::F3, t).c_str(), e[0].texte.c_str());
  TEST_ASSERT_TRUE(e[1].appel);
  TEST_ASSERT_TRUE(e[1].texte.empty());
  TEST_ASSERT_EQUAL_STRING(formaterSmsFin("ARMOIRE", CodeDefaut::F3).c_str(), e[2].texte.c_str());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_sms_contient_installation_defaut_temperature_action);
  RUN_TEST(test_sms_tient_dans_160_caracteres_ascii_pour_tous_les_defauts);
  RUN_TEST(test_sms_temperature_invalide_affiche_point_d_interrogation);
  RUN_TEST(test_sms_fin_de_defaut);
  RUN_TEST(test_reponse_ok_acquitte_quelle_que_soit_la_casse);
  RUN_TEST(test_autre_reponse_n_acquitte_pas);
  RUN_TEST(test_contacts_tries_par_rang_inactifs_ignores_trois_maximum);
  RUN_TEST(test_defaut_confirme_envoie_un_sms_immediat_au_premier_contact);
  RUN_TEST(test_meme_defaut_ne_renvoie_rien_avant_le_delai_d_appel);
  RUN_TEST(test_escalade_appel_puis_contact_suivant);
  RUN_TEST(test_rappel_au_plus_toutes_les_60_minutes_apres_escalade);
  RUN_TEST(test_acquittement_arrete_escalade_et_rappels);
  RUN_TEST(test_fin_de_defaut_envoie_un_sms_de_fin_unique);
  RUN_TEST(test_nouveau_defaut_est_un_changement_d_etat_et_relance_l_alerte);
  RUN_TEST(test_sans_contact_aucune_action);
  RUN_TEST(test_preparer_envois_sms_appel_fin_et_index_invalide);
  return UNITY_END();
}
