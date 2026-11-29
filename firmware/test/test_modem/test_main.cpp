// Pilote SIM800L non bloquant, testé contre un faux modem (numéros factices).
#include <unity.h>

#include <deque>
#include <string>
#include <vector>

#include "ddf/alertes/modem.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// Faux SIM800L : enregistre ce qui est écrit, répond selon des règles simples.
class FauxModem : public LiaisonSerie {
 public:
  std::vector<std::string> ecrits;
  std::deque<char> aLire;
  bool muet = false;
  void ecrire(const std::string& t) override {
    ecrits.push_back(t);
    if (muet) return;
    if (t.rfind("AT+CMGS=", 0) == 0) repondre("\r\n> ");
    else if (!t.empty() && t.back() == '\x1A') repondre("\r\n+CMGS: 12\r\n\r\nOK\r\n");
    else repondre("\r\nOK\r\n");
  }
  int lireOctet() override {
    if (aLire.empty()) return -1;
    const char c = aLire.front();
    aLire.pop_front();
    return static_cast<unsigned char>(c);
  }
  void repondre(const std::string& s) { for (char c : s) aLire.push_back(c); }
};

void faireTourner(ModemGsm& m, long& t, long dureeMs, long pasMs = 10) {
  for (long fin = t + dureeMs; t < fin; t += pasMs) m.traiter(t);
}

void test_initialisation_envoie_les_4_commandes_dans_l_ordre() {
  FauxModem u;
  ModemGsm m(u);
  const int id = m.initialiser();
  long t = 0;
  faireTourner(m, t, 1000);
  TEST_ASSERT_EQUAL_UINT32(4, u.ecrits.size());
  TEST_ASSERT_EQUAL_STRING("AT\r", u.ecrits[0].c_str());
  TEST_ASSERT_EQUAL_STRING("AT+CNMI=2,2,0,0,0\r", u.ecrits[3].c_str());
  const std::vector<ResultatTache> r = m.resultats();
  TEST_ASSERT_EQUAL_UINT32(1, r.size());
  TEST_ASSERT_EQUAL_INT(id, r[0].id);
  TEST_ASSERT_TRUE(r[0].succes);
  TEST_ASSERT_FALSE(m.occupe());
}

void test_envoi_sms_attend_l_invite_puis_le_corps() {
  FauxModem u;
  ModemGsm m(u);
  const int id = m.envoyerSms("+237600000001", "CF-01 ALERTE F3");
  long t = 0;
  faireTourner(m, t, 1000);
  TEST_ASSERT_EQUAL_UINT32(2, u.ecrits.size());
  TEST_ASSERT_EQUAL_STRING("AT+CMGS=\"+237600000001\"\r", u.ecrits[0].c_str());
  TEST_ASSERT_EQUAL_STRING("CF-01 ALERTE F3\x1A", u.ecrits[1].c_str());
  const std::vector<ResultatTache> r = m.resultats();
  TEST_ASSERT_EQUAL_INT(id, r[0].id);
  TEST_ASSERT_TRUE(r[0].type == TypeTache::SMS);
  TEST_ASSERT_TRUE(r[0].succes);
}

void test_numero_invalide_refuse_sans_rien_envoyer() {
  FauxModem u;
  ModemGsm m(u);
  TEST_ASSERT_EQUAL_INT(-1, m.envoyerSms("+2376\";ATH", "x"));
  long t = 0;
  faireTourner(m, t, 500);
  TEST_ASSERT_EQUAL_UINT32(0, u.ecrits.size());
}

void test_modem_muet_echec_apres_le_delai_puis_tache_suivante() {
  FauxModem u;
  u.muet = true;
  ModemGsm m(u);
  m.envoyerSms("+237600000001", "A");
  m.initialiser();
  long t = 0;
  faireTourner(m, t, 4000);
  std::vector<ResultatTache> r = m.resultats();
  TEST_ASSERT_EQUAL_UINT32(1, r.size());
  TEST_ASSERT_FALSE(r[0].succes);           // invite « > » jamais reçue : échec après 3 s
  TEST_ASSERT_TRUE(m.occupe());             // l'initialisation a démarré
}

void test_appel_puis_raccrochage_apres_la_sonnerie() {
  FauxModem u;
  ModemGsm m(u);
  m.appeler("+237600000001", 2000);
  long t = 0;
  faireTourner(m, t, 1000);
  TEST_ASSERT_EQUAL_UINT32(1, u.ecrits.size());
  TEST_ASSERT_EQUAL_STRING("ATD+237600000001;\r", u.ecrits[0].c_str());
  faireTourner(m, t, 2000);
  TEST_ASSERT_EQUAL_STRING("ATH\r", u.ecrits.back().c_str());
  TEST_ASSERT_TRUE(m.resultats()[0].succes);
}

void test_sms_recu_decode_hors_tache() {
  FauxModem u;
  ModemGsm m(u);
  u.repondre("\r\n+CMT: \"+237600000001\",\"\",\"26/11/28,08:01:02+04\"\r\nOK\r\n");
  long t = 0;
  faireTourner(m, t, 100);
  const std::vector<SmsRecu> s = m.smsRecus();
  TEST_ASSERT_EQUAL_UINT32(1, s.size());
  TEST_ASSERT_EQUAL_STRING("+237600000001", s[0].numero.c_str());
  TEST_ASSERT_EQUAL_STRING("OK", s[0].texte.c_str());
  TEST_ASSERT_EQUAL_UINT32(0, m.smsRecus().size());  // vidé
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_initialisation_envoie_les_4_commandes_dans_l_ordre);
  RUN_TEST(test_envoi_sms_attend_l_invite_puis_le_corps);
  RUN_TEST(test_numero_invalide_refuse_sans_rien_envoyer);
  RUN_TEST(test_modem_muet_echec_apres_le_delai_puis_tache_suivante);
  RUN_TEST(test_appel_puis_raccrochage_apres_la_sonnerie);
  RUN_TEST(test_sms_recu_decode_hors_tache);
  return UNITY_END();
}
